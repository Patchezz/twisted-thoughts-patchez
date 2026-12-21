"""Health check of a Twisted Thoughts game folder, run before updating the mods.

    uv run tt-gamecheck --game <game folder>                # compare with last profile
    uv run tt-gamecheck --game <game folder> --version 0.4  # ...and save its profile

A registry of small independent checks. Each one reads the scan and returns findings:
`info`, `warn` or `bad`. A `bad` finding means: stop and find out why before touching
the mods. Reading only: nothing in the game is run, removed or bypassed.
"""

import argparse
import json
import os
import re
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from twistedthoughts.rpa import extract_all, read_index

REPO = Path(__file__).resolve().parents[2]
PROFILES = REPO / "data" / "versions"

# what the mods read or write; gone or renamed means a mod needs work
MOD_VARS = (
    "per",
    "dom",
    "hard_love",
    "max_love",
    "richard_argent",
    "nb_choix",
    "richard_power",
)
REL_HELPERS = re.compile(r"def\s+(\w+rel)\(a\):\s*global\s+(\w+_rel)\b")
LABEL = re.compile(r"^\s*label\s+(\w+)", re.MULTILINE)
MENU = re.compile(r"^\s*menu\b[^:\n]*:\s*$", re.MULTILINE)
DEFAULT = re.compile(r"^\s*default\s+(\w+)\s*=", re.MULTILINE)
DYNAMIC = re.compile(r"\b(exec|eval|compile|marshal\.loads|base64\.b64decode)\s*\(")
ODD_NAME = re.compile(r"^_*[a-z0-9]{20,}$|^_*(?:[0-9a-f]{2}){8,}$", re.IGNORECASE)
LIMITS = {"dynamic_growth": 3, "labels_lost": 0}


@dataclass
class Finding:
    level: str  # info, warn, bad
    check: str
    text: str


@dataclass
class Scan:
    game: Path
    archive_names: list[str]
    sources: dict[str, str]  # .rpy name -> text
    loose: list[str]  # .rpy/.rpyc files lying in game/ (other mods?)
    previous: dict[str, object] | None
    profile: dict[str, object] = field(default_factory=dict)


type Check = Callable[[Scan], list[Finding]]
CHECKS: dict[str, Check] = {}


def check(fn: Check) -> Check:
    CHECKS[fn.__name__] = fn
    return fn


def _script(scan: Scan) -> str:
    return scan.sources.get("script.rpy", "")


@check
def sources(scan: Scan) -> list[Finding]:
    """The story script ships as readable source; the generator needs it."""
    if "script.rpy" not in scan.sources:
        return [Finding("bad", "sources", "no script.rpy (compiled-only or renamed)")]
    compiled = {n[:-1] for n in scan.archive_names if n.endswith(".rpyc")}
    missing = sorted(n for n in compiled if n not in scan.sources and "/" not in n)
    if missing:
        return [Finding("warn", "sources", f"compiled only: {', '.join(missing)}")]
    return [Finding("info", "sources", f"{len(scan.sources)} .rpy files")]


@check
def mod_vars(scan: Scan) -> list[Finding]:
    """Every variable and relationship helper the mods use still exists."""
    text = _script(scan)
    defaults = set(DEFAULT.findall(text))
    gone = [v for v in MOD_VARS if v not in defaults]
    helpers = dict(REL_HELPERS.findall(text))
    scan.profile["rel_helpers"] = helpers
    out = [Finding("bad", "mod_vars", f"missing default: {v}") for v in gone]
    before = scan.previous.get("rel_helpers") if scan.previous else None
    if isinstance(before, dict):
        lost = sorted(set(before) - set(helpers))
        if lost:
            out.append(Finding("bad", "mod_vars", f"rel helpers gone: {lost}"))
    if not helpers:
        out.append(Finding("bad", "mod_vars", "no relationship helpers found"))
    return out or [Finding("info", "mod_vars", f"{len(helpers)} relationships")]


@check
def choice_screen(scan: Scan) -> list[Finding]:
    """The Walkthrough Mod replaces `screen choice`; warn when the game's one grew."""
    text = scan.sources.get("screens.rpy", "")
    m = re.search(r"^screen choice\(items\):\n((?:[ \t]+.*\n|\n)+)", text, re.MULTILINE)
    if m is None:
        return [Finding("warn", "choice_screen", "no `screen choice(items)` found")]
    body = [ln.strip() for ln in m.group(1).splitlines() if ln.strip()]
    scan.profile["choice_screen_lines"] = len(body)
    if len(body) > 6:
        return [
            Finding(
                "warn",
                "choice_screen",
                f"the game's choice screen has {len(body)} lines (was 4): it may "
                "do more than list buttons; compare with walkthrough_mod.rpy",
            )
        ]
    return []


@check
def dynamic_code(scan: Scan) -> list[Finding]:
    """Code built or decoded at run time (a way to hide what a script does)."""
    counts = {
        name: len(DYNAMIC.findall(text))
        for name, text in scan.sources.items()
        if DYNAMIC.search(text)
    }
    total = sum(counts.values())
    scan.profile["dynamic"] = total
    before = scan.previous.get("dynamic") if scan.previous else None
    if isinstance(before, int) and total > before + LIMITS["dynamic_growth"]:
        return [Finding("bad", "dynamic_code", f"{before} -> {total}: {counts}")]
    level = "warn" if total else "info"
    return [Finding(level, "dynamic_code", f"{total} uses {counts}")]


@check
def odd_names(scan: Scan) -> list[Finding]:
    """Machine-made label names (obfuscation)."""
    odd = [n for n in LABEL.findall(_script(scan)) if ODD_NAME.match(n)]
    if odd:
        return [Finding("bad", "odd_names", f"{len(odd)} labels like {odd[:3]}")]
    return []


@check
def labels_kept(scan: Scan) -> list[Finding]:
    """Labels of the last profiled version that vanished (saves and mods use them)."""
    labels = sorted(set(LABEL.findall(_script(scan))))
    scan.profile["labels"] = labels
    scan.profile["menus"] = len(MENU.findall(_script(scan)))
    before = scan.previous.get("labels") if scan.previous else None
    if not isinstance(before, list):
        return [Finding("info", "labels_kept", "no earlier profile to compare with")]
    lost = sorted(set(before) - set(labels))
    if len(lost) > LIMITS["labels_lost"]:
        return [Finding("warn", "labels_kept", f"{len(lost)} gone: {lost[:10]}")]
    new = len(set(labels) - set(before))
    return [Finding("info", "labels_kept", f"all kept, {new} new")]


@check
def game_folder(scan: Scan) -> list[Finding]:
    """Loose script files in game/ (other mods): the check wants a clean copy."""
    if scan.loose:
        return [Finding("warn", "game_folder", f"loose files: {scan.loose}")]
    return []


def load_scan(game: Path, tmp: Path) -> Scan:
    gdir = game / "game"
    archive = gdir / "scripts.rpa"
    names = list(read_index(archive)) if archive.is_file() else []
    if archive.is_file():
        extract_all(archive, tmp, exts=(".rpy",))
    texts = {
        p.relative_to(tmp).as_posix(): p.read_text(
            encoding="utf-8-sig", errors="replace"
        )
        for p in tmp.rglob("*.rpy")
        if not p.relative_to(tmp).as_posix().startswith("tl/")
    }
    loose = sorted(p.name for p in gdir.glob("*.rpy*"))
    for p in gdir.glob("*.rpy"):
        texts.setdefault(p.name, p.read_text(encoding="utf-8-sig", errors="replace"))
    return Scan(game, names, texts, loose, latest_profile())


def latest_profile() -> dict[str, object] | None:
    found = sorted(PROFILES.glob("*/gamecheck.json"))
    if not found:
        return None
    loaded: dict[str, object] = json.loads(found[-1].read_text(encoding="utf-8"))
    return loaded


def run(scan: Scan, only: list[str] | None = None) -> list[Finding]:
    out: list[Finding] = []
    for name, fn in CHECKS.items():
        if not only or name in only:
            out.extend(fn(scan))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--game", type=Path, default=os.environ.get("TT_GAME_DIR"))
    ap.add_argument("--version", help="save this version's profile")
    ap.add_argument("--only", action="append", choices=sorted(CHECKS))
    args = ap.parse_args(argv)
    if args.game is None or not (Path(args.game) / "game").is_dir():
        print("give --game <folder with game/> or set TT_GAME_DIR", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        scan = load_scan(Path(args.game), Path(tmp))
        findings = run(scan, args.only)
    for f in findings:
        print(f"{f.level.upper():4} {f.check}: {f.text}")
    bad = [f for f in findings if f.level == "bad"]
    print(f"gamecheck: {len(bad)} bad, {len(findings)} findings")
    if args.version and not args.only:
        out = PROFILES / args.version / "gamecheck.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        scan.profile["version"] = args.version
        text = json.dumps(scan.profile, indent=1, sort_keys=True)
        out.write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"profile -> {out.relative_to(REPO)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
