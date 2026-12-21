"""Build the Walkthrough Mod's data (`walkthrough_data.json`) from the game's scripts.

    uv run tt-gen --scripts <folder with script.rpy and tl/>   # already extracted
    uv run tt-gen --game <game folder>                         # reads game/scripts.rpa

For every menu of the story: per choice its condition, the stats and relationships it
changes (directly or only under a condition), whether it uses the mind-control power,
the gallery scene it leads to, the story flags it sets or rules out (with where the game
checks them later) and the relationship thresholds checked later. Reading only: the
scripts are parsed as text, never run.
"""

import argparse
import json
import re
import sys
import tempfile
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
lazy from collections.abc import Iterator

from twistedthoughts.gen.rpyscan import STRING, Node, parse, translations
from twistedthoughts.rpa import extract_all

REPO = Path(__file__).resolve().parents[3]
DEFAULT_OUT = REPO / "mods" / "walkthrough" / "game" / "walkthrough_data.json"
DEFAULT_NOTES = REPO / "mods" / "walkthrough" / "notes.toml"

# stats that `+=`/`-=` change and the mod shows; relationships come from the *rel()
# helper functions, read from the script itself
STATS = ("per", "dom", "hard_love", "max_love", "richard_argent", "nb_choix")
POWER = "richard_power"
# arousal meters and tallies, set to a number now and then but not story flags
COUNTER_NAME = re.compile(r"(love|cumshot|_time|_count)$")
MAX_DEPTH = 12
CMP = re.compile(r"\b(\w+_rel)\s*(<=|>=|==|!=|<|>)\s*(\d+|\w+_rel)\b")
CHOICE = re.compile(rf"^(?:_\()?({STRING})\)?\s*(?:if\b\s*(.+?))?\s*:$")
ASSIGN = re.compile(r"^\$\s*(\w+)\s*=\s*(True|False|None|-?\d+|" + STRING + r")\s*$")
AUG = re.compile(r"^\$\s*(\w+)\s*([+-])=\s*(\d+)\s*$")
CALL = re.compile(r"^\$\s*(\w+)\(\s*(-?\d+)\s*\)\s*$")
JUMP = re.compile(r"^(jump|call)\s+(\w+)\s*$")
LABEL = re.compile(r"^label\s+(\w+)\s*(?:\(.*\))?\s*:$")
MENU = re.compile(r"^menu(?:\s+(\w+))?\s*(?:\(.*\))?\s*:$")
DEFAULT = re.compile(r"^default\s+(\w+)\s*=\s*(.+)$")
RELFN = re.compile(r"def\s+(\w+)\(a\):\s*global\s+(\w+_rel)\b")


def lit(value: str) -> str:
    """A literal as the data spells it: true/false/none, numbers, unquoted strings."""
    if value in ("True", "False", "None"):
        return value.lower()
    return value[1:-1] if value.startswith('"') else value


@dataclass
class Script:
    """Everything the analysis needs from the parsed scripts."""

    tops: list[Node]
    labels: dict[str, int] = field(default_factory=dict)  # name -> index in tops
    refs: dict[str, int] = field(default_factory=dict)  # name -> jump/call count
    relfns: dict[str, str] = field(default_factory=dict)  # helper -> *_rel var
    defaults: dict[str, str] = field(default_factory=dict)
    day_starts: list[tuple[int, int]] = field(default_factory=list)  # (line, day)
    gallery: dict[str, str] = field(default_factory=dict)  # label -> French name
    english: dict[str, str] = field(default_factory=dict)
    flow: list[Node] = field(default_factory=list)  # every story-flow node
    counters: set[str] = field(default_factory=set)  # vars changed with +=/-=
    succ: list[set[int]] = field(default_factory=list)  # top -> tops it leads to
    assigns: list[set[tuple[str, str]]] = field(default_factory=list)
    top_index: dict[int, int] = field(default_factory=dict)  # id(top) -> index
    _reach: dict[int, frozenset[int]] = field(default_factory=dict)

    def day(self, line: int) -> int | None:
        found = None
        for start, d in self.day_starts:
            if line >= start:
                found = d
        return found

    def label_of(self, node: Node) -> str:
        """Name of the label the node is in (a top-level menu: the label before it)."""
        idx = self.top_index[id(node.top())]
        for n in reversed(self.tops[: idx + 1]):
            m = LABEL.match(n.text)
            if m:
                return m.group(1)
        return ""

    def body_from(self, name: str) -> list[Node]:
        """What runs when the game jumps to `name`: its block, then fall-through."""
        idx = self.labels.get(name)
        if idx is None:
            return []
        first = self.tops[idx]
        if MENU.match(first.text):
            return [first]
        return [*first.children, *self.tops[idx + 1 : idx + 4]]

    def reach(self, start: int) -> frozenset[int]:
        """Every top-level statement the story can get to from `start` (included)."""
        if start not in self._reach:
            seen = {start}
            todo = [start]
            while todo:
                for nxt in self.succ[todo.pop()]:
                    if nxt not in seen:
                        seen.add(nxt)
                        todo.append(nxt)
            self._reach[start] = frozenset(seen)
        return self._reach[start]


def ends(seq: list[Node]) -> bool:
    """True when running `seq` never falls off its end (jump/return on every path)."""
    if not seq:
        return False
    last = seq[-1]
    if JUMP.match(last.text) and last.text.startswith("jump"):
        return True
    if last.keyword == "return":
        return True
    if MENU.match(last.text):
        return all(ends(c.children) for c in choices(last))
    if last.keyword == "else":
        chain = [last]
        for n in reversed(seq[:-1]):
            if n.keyword in ("if", "elif"):
                chain.append(n)
                if n.keyword == "if":
                    break
            else:
                break
        return all(ends(n.children) for n in chain)
    return False


def build_graph(s: Script) -> None:
    for i, top in enumerate(s.tops):
        s.top_index[id(top)] = i
        succ: set[int] = set()
        assigns: set[tuple[str, str]] = set()
        if top.in_flow():
            for n in top.walk():
                if (m := JUMP.match(n.text)) and m.group(2) in s.labels:
                    succ.add(s.labels[m.group(2)])
                elif (m := ASSIGN.match(n.text)) and flag_var(s, m.group(1)):
                    assigns.add((m.group(1), lit(m.group(2))))
            body = [top] if MENU.match(top.text) else top.children
            if i + 1 < len(s.tops) and not ends(body):
                succ.add(i + 1)
        s.succ.append(succ)
        s.assigns.append(assigns)


def load(scripts: Path) -> Script:
    root = parse(scripts / "script.rpy")
    s = Script(tops=root.children)
    for i, n in enumerate(s.tops):
        m = LABEL.match(n.text) or MENU.match(n.text)
        if m and m.group(1):
            s.labels[m.group(1)] = i
    for n in root.walk()[1:]:
        if m := DEFAULT.match(n.text):
            s.defaults[m.group(1)] = m.group(2).strip()
        if n.in_flow():
            s.flow.append(n)
            if m := JUMP.match(n.text):
                s.refs[m.group(2)] = s.refs.get(m.group(2), 0) + 1
        if m := AUG.match(n.text):
            s.counters.add(m.group(1))
    text = (scripts / "script.rpy").read_text(encoding="utf-8-sig")
    s.relfns = dict(RELFN.findall(text))
    gal = s.defaults.get("gallery_scenes", "")
    for day, start in re.findall(r'"day(\d+)":\s*\{\s*"jour_label":\s*"(\w+)"', gal):
        if start in s.labels:
            s.day_starts.append((s.tops[s.labels[start]].line, int(day)))
    s.day_starts.sort()
    for nom, label in re.findall(
        rf'"nom":\s*_\(({STRING})\),\s*"label":\s*"(\w+)"', gal
    ):
        s.gallery[label] = nom[1:-1]
    tl = scripts / "tl" / "english"
    if tl.is_dir():
        s.english = translations(tl)
    build_graph(s)
    return s


@dataclass
class Walk:
    """What one choice does: collected while following its flow."""

    eff: dict[str, int] = field(default_factory=dict)
    ceff: dict[str, int] = field(default_factory=dict)
    power: bool = False
    sets: dict[str, str] = field(default_factory=dict)  # var -> value
    scene: str | None = None

    def add(self, var: str, delta: int, *, conditional: bool) -> None:
        if delta == 0:
            return
        target = self.ceff if conditional else self.eff
        target[var] = target.get(var, 0) + delta


def flag_var(s: Script, var: str) -> bool:
    return (
        var in s.defaults
        and var != POWER
        and var not in STATS
        and var not in s.counters
        and not COUNTER_NAME.search(var)
    )


def statement(s: Script, w: Walk, n: Node, *, conditional: bool, shared: bool) -> None:
    """Record one `$` line. In a shared label (`shared`) only story flags count:
    its stat changes happen whatever was chosen."""
    if shared:
        if (m := ASSIGN.match(n.text)) and flag_var(s, m.group(1)):
            w.sets[m.group(1)] = lit(m.group(2))
    elif m := AUG.match(n.text):
        var, sign, num = m.groups()
        if var in STATS or var.endswith("_rel"):
            w.add(var, int(num) * (1 if sign == "+" else -1), conditional=conditional)
    elif m := CALL.match(n.text):
        if m.group(1) in s.relfns:
            w.add(s.relfns[m.group(1)], int(m.group(2)), conditional=conditional)
    elif m := ASSIGN.match(n.text):
        var, val = m.groups()
        if var == POWER and val == "False":
            w.power = True
        elif flag_var(s, var):
            w.sets[var] = lit(val)


def follow(
    s: Script,
    w: Walk,
    seq: list[Node],
    seen: set[str],
    *,
    conditional: bool = False,
    shared: bool = False,
    depth: int = 0,
) -> None:
    """Collect what happens along `seq` up to the next menu, following jumps. Stats,
    power and scene count only until the flow enters a label other flows use too."""
    for n in seq:
        kw = n.keyword
        if n.text.startswith("$"):
            statement(s, w, n, conditional=conditional, shared=shared)
        elif kw in ("if", "elif", "else", "while"):
            follow(s, w, n.children, seen, conditional=True, shared=shared, depth=depth)
        elif MENU.match(n.text):
            if n.indent == 0:
                return
        elif m := JUMP.match(n.text):
            target = m.group(2)
            if not shared and w.scene is None and target in s.gallery:
                nom = s.gallery[target]
                w.scene = s.english.get(nom, nom)
            if m.group(1) == "call":
                continue
            if target in seen or depth >= MAX_DEPTH:
                return
            body = s.body_from(target)
            is_menu = bool(body) and MENU.match(body[0].text) is not None
            if not is_menu:
                follow(
                    s,
                    w,
                    body,
                    seen | {target},
                    conditional=conditional,
                    shared=shared or s.refs.get(target, 0) != 1,
                    depth=depth + 1,
                )
            return
        elif kw == "return":
            return


def choices(menu: Node) -> list[Node]:
    return [c for c in menu.children if CHOICE.match(c.text)]


def caption(c: Node) -> tuple[str, str | None]:
    m = CHOICE.match(c.text)
    assert m is not None
    return m.group(1)[1:-1], (m.group(2).strip() if m.group(2) else None)


@dataclass
class Use:
    node: Node
    cond: str
    choice: str | None  # caption when the use is a menu choice's condition


def uses(s: Script) -> list[Use]:
    out: list[Use] = []
    for n in s.flow:
        kw = n.keyword
        if kw in ("if", "elif", "while"):
            out.append(Use(n, n.text[len(kw) :].rstrip(":").strip(), None))
        elif n.parent is not None and MENU.match(n.parent.text):
            m = CHOICE.match(n.text)
            if m and m.group(2):
                out.append(Use(n, m.group(2), m.group(1)[1:-1]))
    return out


def jumps_below(n: Node) -> bool:
    return any(JUMP.match(x.text) for x in n.walk()[1:])


@dataclass
class FlagInfo:
    days: list[int]
    scenes: int
    route: int
    choices: list[str]


class Index:
    """Where the game reads flags and relationships (built once)."""

    def __init__(self, s: Script) -> None:
        self.s = s
        self.uses = uses(s)
        self._flags: dict[tuple[str, int], FlagInfo | None] = {}

    def flag(self, var: str, after: int) -> FlagInfo | None:
        """Where the game checks `var` later than line `after`; None if never."""
        key = (var, after)
        if key not in self._flags:
            word = re.compile(rf"\b{re.escape(var)}\b")
            hits = [u for u in self.uses if u.node.line > after and word.search(u.cond)]
            if not hits:
                self._flags[key] = None
            else:
                days = sorted({d for u in hits if (d := self.s.day(u.node.line))})
                caps = list(dict.fromkeys(u.choice for u in hits if u.choice))
                self._flags[key] = FlagInfo(
                    days=days,
                    scenes=len({self.s.label_of(u.node) for u in hits}),
                    route=sum(1 for u in hits if u.choice or jumps_below(u.node)),
                    choices=caps,
                )
        return self._flags[key]

    def rel_checks(self, var: str, after: int) -> list[dict[str, object]]:
        out: list[dict[str, object]] = []
        seen: set[tuple[object, ...]] = set()
        for u in self.uses:
            if u.node.line <= after:
                continue
            for lhs, op, rhs in CMP.findall(u.cond):
                if lhs != var:
                    continue
                kind = "route" if u.choice or jumps_below(u.node) else "text"
                v: object = int(rhs) if rhs.isdigit() else rhs
                item = {
                    "op": op if rhs.isdigit() else "vs",
                    "v": v,
                    "day": self.s.day(u.node.line),
                    "kind": kind,
                    "cap": u.choice,
                }
                key = tuple(item.values())
                if key not in seen:
                    seen.add(key)
                    out.append(item)
        return out


def load_notes(path: Path) -> dict[tuple[str, str], str]:
    if not path.is_file():
        return {}
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {(n["var"], n["val"]): n["text"] for n in data.get("note", [])}


type Flag = tuple[str, str]  # (variable, value as the data spells it)


@dataclass
class Ctx:
    """What every menu needs: the script, the read index and the notes."""

    s: Script
    idx: Index
    notes: dict[Flag, str]

    def cons(self, after: int, mode: str, flag: Flag) -> dict[str, object] | None:
        var, val = flag
        info = self.idx.flag(var, after)
        if info is None:
            return None
        return {
            "mode": mode,
            "var": var,
            "val": val,
            "txt": var.replace("_", " "),
            "note": self.notes.get(flag),
            "days": info.days,
            "scenes": info.scenes,
            "route": info.route,
            "choices": info.choices[:5],
        }


@dataclass
class Branches:
    """Per choice of one menu: flags set in its own block (`direct`), flags only its
    branch of the story sets (`own`) and flags it can still get later (`can_get`)."""

    direct: list[set[Flag]]
    own: list[set[Flag]]
    can_get: list[set[Flag]]


def branches(s: Script, nodes: list[Node]) -> Branches:
    reaches: list[set[int]] = []
    for c in nodes:
        r: set[int] = set()
        for n in c.walk():
            if (m := JUMP.match(n.text)) and m.group(2) in s.labels:
                r |= s.reach(s.labels[m.group(2)])
        reaches.append(r)
    direct = [
        {
            (m.group(1), lit(m.group(2)))
            for n in c.walk()
            if (m := ASSIGN.match(n.text)) and flag_var(s, m.group(1))
        }
        for c in nodes
    ]
    own: list[set[Flag]] = []
    can_get: list[set[Flag]] = []
    for i, r in enumerate(reaches):
        others: set[int] = set().union(*(x for j, x in enumerate(reaches) if j != i))
        own.append(direct[i] | {a for t in r - others for a in s.assigns[t]})
        can_get.append(direct[i] | {a for t in r for a in s.assigns[t]})
    return Branches(direct, own, can_get)


def choice_cons(
    ctx: Ctx, after: int, w: Walk, br: Branches, i: int
) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    picks: list[tuple[str, Flag]] = [("set", f) for f in w.sets.items()]
    picks += [
        ("set" if f in br.direct[i] else "path", f)
        for f in sorted(br.own[i])
        if f[0] not in w.sets
    ]
    set_vars = set(w.sets) | {v for v, _ in br.direct[i]}
    sibling_own: set[Flag] = set().union(*(x for j, x in enumerate(br.own) if j != i))
    picks += [
        ("lock", f) for f in sorted(sibling_own - br.can_get[i]) if f[0] not in set_vars
    ]
    for mode, flag in picks:
        if e := ctx.cons(after, mode, flag):
            out.append(e)
    return out


def menu_entry(ctx: Ctx, menu: Node) -> dict[str, object] | None:
    s = ctx.s
    nodes = choices(menu)
    if not nodes:
        return None
    walks: list[Walk] = []
    for c in nodes:
        w = Walk()
        follow(s, w, c.children, set())
        walks.append(w)
    br = branches(s, nodes)
    # a flag every choice sets the same way does not depend on the choice
    common = set.intersection(*(set(w.sets.items()) for w in walks))
    for w in walks:
        for v, _x in common:
            w.sets.pop(v, None)
    out_choices: list[dict[str, object]] = []
    for i, (c, w) in enumerate(zip(nodes, walks, strict=True)):
        cap, cond = caption(c)
        rels: dict[str, list[dict[str, object]]] = {}
        for var in dict.fromkeys([*w.eff, *w.ceff]):
            if var.endswith("_rel") and (checks := ctx.idx.rel_checks(var, menu.line)):
                rels[var] = checks
        out_choices.append(
            {
                "cap": cap,
                "cond": cond,
                "eff": [[k, v] for k, v in w.eff.items()],
                "ceff": [[k, v] for k, v in w.ceff.items()],
                "power": w.power,
                "cons": choice_cons(ctx, menu.line, w, br, i),
                "rels": rels,
                "scene": w.scene,
            }
        )
    return {"day": s.day(menu.line), "label": s.label_of(menu), "c": out_choices}


def menus(s: Script) -> Iterator[Node]:
    for n in s.flow:
        if MENU.match(n.text):
            yield n


def build(scripts: Path, notes_path: Path, version: str) -> dict[str, object]:
    s = load(scripts)
    ctx = Ctx(s, Index(s), load_notes(notes_path))
    out: dict[str, object] = {}
    for m in menus(s):
        entry = menu_entry(ctx, m)
        if entry is not None:
            out[f"{m.file}:{m.line}"] = entry
    return {"version": version, "menus": out}


def extract_scripts(game: Path, dest: Path) -> Path:
    archive = game / "game" / "scripts.rpa"
    if archive.is_file():
        extract_all(archive, dest, exts=(".rpy",))
    loose = game / "game" / "script.rpy"
    if loose.is_file():
        dest.joinpath("script.rpy").write_bytes(loose.read_bytes())
    return dest


def _menu_ids(menus: dict[str, object]) -> dict[tuple[str, ...], dict[str, object]]:
    """Menus by (label, captions): line numbers move between versions, these less."""
    out: dict[tuple[str, ...], dict[str, object]] = {}
    for m in menus.values():
        assert isinstance(m, dict)
        out[(m["label"], *(c["cap"] for c in m["c"]))] = m
    return out


def report(old: dict[str, object], new: dict[str, object]) -> list[str]:
    """What changed for players between two data files (for the new-version review)."""
    before, after = _menu_ids(old), _menu_ids(new)
    lines = [
        (
            f"menus: {len(set(after) - set(before))} new, "
            f"{len(set(before) - set(after))} gone or reworded"
        )
    ]
    for key in sorted(set(before) & set(after)):
        a, b = before[key]["c"], after[key]["c"]
        assert isinstance(a, list)
        assert isinstance(b, list)
        for x, y in zip(a, b, strict=True):
            fields = [f for f in ("cond", "eff", "ceff", "power") if x[f] != y[f]]
            if fields:
                lines.append(f"  changed {key[0]} / {x['cap']}: {', '.join(fields)}")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--scripts", type=Path, help="folder with script.rpy and tl/")
    src.add_argument("--game", type=Path, help="game folder (reads scripts.rpa)")
    ap.add_argument("--version", required=True, help="game version, e.g. 0.35")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--notes", type=Path, default=DEFAULT_NOTES)
    args = ap.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        scripts = args.scripts or extract_scripts(args.game, Path(tmp))
        if not (scripts / "script.rpy").is_file():
            print(f"no script.rpy in {scripts}", file=sys.stderr)
            return 1
        data = build(scripts, args.notes, args.version)
    menus_out = data["menus"]
    assert isinstance(menus_out, dict)
    if args.out.is_file():
        old = json.loads(args.out.read_text(encoding="utf-8")).get("menus", {})
        print("\n".join(report(old, menus_out)))
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text + "\n", encoding="utf-8", newline="\n")
    n_choices = sum(len(m["c"]) for m in menus_out.values())
    print(f"{len(menus_out)} menus, {n_choices} choices -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
