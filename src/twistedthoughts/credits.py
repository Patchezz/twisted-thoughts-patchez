"""Write CREDITS.md and the generated README blocks from project.toml.

    uv run tt-credits           # rewrite the files
    uv run tt-credits --check   # fail if they are out of date (part of tt-verify)

The names live in ONE place (project.toml, `[credits]`). The README holds two generated
blocks: its credits between `<!-- credits:start -->` and `<!-- credits:end -->`, and
its download links (they carry the version in the file name) between
`<!-- downloads:start -->` and `<!-- downloads:end -->`. `tt-release` refreshes them
when it bumps a version.
"""

import argparse
import re
import sys
lazy from pathlib import Path

from twistedthoughts.paths import ROOT
from twistedthoughts.release import common


def credits_md() -> str:
    cfg = common.project()
    c, who = cfg["credits"], cfg["project"]["maintainer"]
    thread_title = c["game_thread_title"]
    rows = [
        (
            f'**Twisted Thoughts** (the game; f95zone thread "{thread_title}")',
            c["game_author"],
            f"{c['game_url']} , {c['game_thread_url']}",
        ),
        (
            "**Walkthrough Mod** (original post, for game version 0.3)",
            c["walkthrough_original_author"],
            c["walkthrough_original_url"],
        ),
        (
            "**Cheat Mod** (original post: MindControl cheat mod)",
            c["cheat_original_author"],
            c["cheat_original_url"],
        ),
    ]
    table = "\n".join(f"| {w} | **{a}** | {u or 'n/a'} |" for w, a, u in rows)
    return (
        "# Credits\n\n"
        "This repository continues the work of other people. "
        "Please credit them first.\n\n"
        f"| Work | Original author | Link |\n| --- | --- | --- |\n{table}\n\n"
        "Names are taken from the game's own pages and the original mod posts.\n\n"
        f"## What {who} changed\n\n"
        "- **Walkthrough Mod:** rebuilt for Twisted Thoughts 0.35 as patch files that "
        "do not copy the game's scripts, with hints generated from the game's own "
        "script.\n"
        "- **Cheat Mod:** rewritten for 0.35 as a patch file with the same feature "
        "set as the original.\n"
        "- Release tooling, tests and this repository layout.\n\n"
        "All credit for the game and the original mods belongs to the authors above. "
        "If you are one of them and want something changed or removed, open an "
        "issue.\n"
    )


def credits_block() -> str:
    return "\n".join(f"- {line}" for line in common.credit_lines())


def downloads_block() -> str:
    """The download links of the current versions (the combined zip first)."""
    both = f"[{common.combined_zip_name()}]({common.combined_url()})"
    rows = [f"- **Both mods in one zip (recommended):** {both}"]
    cfg = common.project()["components"]
    rows += [
        f"- {cfg[c]['title']} alone ({common.version_string(c)}): "
        f"[{common.zip_name(c)}]({common.asset_url(c, common.zip_name(c))})"
        for c in common.component_ids()
    ]
    rows.append(f"- Older versions: [all releases]({common.releases_url()})")
    return "\n".join(rows)


def replace_block(text: str, name: str, body: str) -> str:
    """`text` with what sits between `<!-- name:start -->` and `<!-- name:end -->`
    replaced by `body`."""
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    block = re.compile(f"{re.escape(start)}.*?{re.escape(end)}", re.DOTALL)
    if not block.search(text):
        raise SystemExit(f"README.md has no {start} ... {end} block")
    return block.sub(lambda _m: f"{start}\n{body}\n{end}", text, count=1)


def readme_text(current: str) -> str:
    """`current` README text with its generated blocks refreshed."""
    current = replace_block(current, "credits", credits_block())
    return replace_block(current, "downloads", downloads_block())


def targets() -> dict[Path, str]:
    """Each generated file and the text it should hold now."""
    readme = ROOT / "README.md"
    return {
        ROOT / "CREDITS.md": credits_md(),
        readme: readme_text(readme.read_text(encoding="utf-8")),
    }


def write_all() -> None:
    for p, text in targets().items():
        p.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", p.name)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if not a.check:
        write_all()
        return 0
    stale = [
        p
        for p, text in targets().items()
        if not p.is_file()
        or p.read_text(encoding="utf-8").replace("\r\n", "\n") != text
    ]
    names = ", ".join(p.name for p in stale)
    print(f"out of date: {names}. Run `uv run tt-credits`." if stale else "credits OK")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
