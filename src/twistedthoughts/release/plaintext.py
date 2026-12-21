"""A small Markdown to plain-text converter for the README.txt inside each zip.

It handles what the mod READMEs use: headings, emphasis, code, links, lists and tables.
Anything it does not know stays as written, which is still readable.
"""

import re

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
TAG = re.compile(r"</?(?:br|p|details|summary|div|span|b|i|kbd)\b[^>]*>", re.IGNORECASE)
BOLD = re.compile(r"(\*\*|__)(.+?)\1")
ITALIC = re.compile(r"(?<![\w*])([*_])(?!\s)(.+?)(?<!\s)\1(?![\w*])")
CODE = re.compile(r"`([^`]+)`")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
LEVEL_RULE = {1: "=", 2: "-"}


def inline(text: str) -> str:
    """One line of Markdown as plain text."""
    text = IMAGE.sub("", text)
    text = LINK.sub(
        lambda m: m[1] if not re.match(r"[a-z]+://", m[2]) else f"{m[1]} ({m[2]})",
        text,
    )
    text = TAG.sub("", text)
    text = BOLD.sub(lambda m: m[2], text)
    text = ITALIC.sub(lambda m: m[2], text)
    return CODE.sub(lambda m: m[1], text)


def to_text(markdown: str) -> str:
    """The Markdown document as plain text with LF line ends."""
    out: list[str] = []
    in_code = False
    for raw in COMMENT.sub("", markdown.replace("\r\n", "\n")).split("\n"):
        line = raw.rstrip()
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
            continue
        if in_code:
            out.append("    " + line)
            continue
        if TABLE_RULE.match(line) and "|" in line:
            continue
        m = HEADING.match(line)
        if m:
            title = inline(m[2])
            rule = LEVEL_RULE.get(len(m[1]))
            out += ["", title] + ([rule * len(title)] if rule else [])
            continue
        if line.lstrip().startswith("|"):
            cells = [inline(c.strip()) for c in line.strip().strip("|").split("|")]
            line = "  |  ".join(cells)
        else:
            line = inline(line)
        out.append(line)
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip("\n")
    return text + "\n"
