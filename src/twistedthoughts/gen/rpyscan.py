"""Read Ren'Py script files into an indentation tree.

Text only: nothing in the scripts is executed or imported. Comments are dropped and
lines inside open brackets are joined, so a multi-line `default x = {...}` is one node.
"""

import re
from dataclasses import dataclass, field
lazy from pathlib import Path

# blocks whose content is Python or screen language, not story flow
NON_FLOW = re.compile(
    r"^(init\b|python\b|screen\b|transform\b|style\b|image\b|define\b)"
)


@dataclass(eq=False)
class Node:
    file: str
    line: int
    indent: int
    text: str
    children: list[Node] = field(default_factory=list)
    parent: Node | None = field(default=None, repr=False)

    @property
    def keyword(self) -> str:
        return self.text.split(None, 1)[0].rstrip(":") if self.text else ""

    def walk(self) -> list[Node]:
        """This node and every node below it, in file order."""
        out: list[Node] = [self]
        for c in self.children:
            out.extend(c.walk())
        return out

    def in_flow(self) -> bool:
        """False inside python, screen, init and similar blocks."""
        n: Node | None = self
        while n is not None:
            if NON_FLOW.match(n.text):
                return False
            n = n.parent
        return True

    def top(self) -> Node:
        """The top-level statement (indent 0) that contains this node."""
        n = self
        while n.parent is not None and n.parent.indent >= 0:
            n = n.parent
        return n


def _scan(line: str, depth: int, quote: str) -> tuple[str, int, str]:
    """`line` without its comment, the bracket depth after it and the open
    triple quote (if a triple-quoted string goes on to the next line)."""
    out: list[str] = []
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\" and i + 1 < len(line):
                out.append(line[i : i + 2])
                i += 2
                continue
            if line.startswith(quote, i):
                out.append(quote)
                i += len(quote)
                quote = ""
                continue
            out.append(ch)
        elif line.startswith(('"""', "'''"), i):
            quote = line[i : i + 3]
            out.append(quote)
            i += 3
            continue
        elif ch in "\"'`":
            quote = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth = max(0, depth - 1)
            out.append(ch)
        i += 1
    if len(quote) == 1:
        quote = ""  # a plain string never runs past the end of its line
    return "".join(out).rstrip(), depth, quote


def parse(path: Path, name: str | None = None) -> Node:
    """The whole file as a tree under a root node (indent -1)."""
    fname = name or path.name
    root = Node(fname, 0, -1, "")
    stack = [root]
    pending: Node | None = None
    depth = 0
    quote = ""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    for no, raw in enumerate(lines, start=1):
        text, depth_after, quote = _scan(raw, depth, quote)
        if pending is not None:
            pending.text += " " + text.strip()
            depth = depth_after
            if depth == 0 and not quote:
                pending = None
            continue
        depth = depth_after
        if not text.strip():
            depth = 0
            continue
        indent = len(text) - len(text.lstrip(" \t"))
        node = Node(fname, no, indent, text.strip())
        while stack[-1].indent >= indent:
            stack.pop()
        node.parent = stack[-1]
        stack[-1].children.append(node)
        stack.append(node)
        if depth > 0 or quote:
            pending = node
    return root


STRING = r'"(?:[^"\\]|\\.)*"'


def translations(tl_dir: Path) -> dict[str, str]:
    """`old` -> `new` string pairs of one language folder (e.g. tl/english)."""
    out: dict[str, str] = {}
    pair = re.compile(rf"^\s*old ({STRING})\s*\n\s*new ({STRING})", re.MULTILINE)
    for f in sorted(tl_dir.glob("*.rpy")):
        for m in pair.finditer(f.read_text(encoding="utf-8-sig")):
            out[m.group(1)[1:-1]] = m.group(2)[1:-1]
    return out
