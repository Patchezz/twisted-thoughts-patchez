"""Release text: GitHub release notes (Markdown) and the f95 post (BBCode).

    uv run tt-notes                    # Markdown for every component
    uv run tt-notes cheat --bbcode     # BBCode post for the f95 thread of one mod

Generated from project.toml (titles, descriptions, versions, credits): a mod release
needs no hand-written changelog.
"""

import argparse
import sys

from twistedthoughts.release import common


def markdown(component: str) -> str:
    """Release notes of one component, with its credits."""
    comp = common.project()["components"][component]
    version = common.read_version(component)
    credits_md = "\n".join(f"- {line}" for line in common.credit_lines(component))
    return (
        f"## {comp['title']} {common.version_string(component)}\n\n"
        f"{comp.get('description', '')}\n\n"
        f"For **Twisted Thoughts {version['game_version']}**. Extract "
        f"`{common.zip_name(component)}` into the game's main folder; the files go "
        f"into its `game` folder.\n\n"
        f"Both mods in one zip: `{common.combined_zip_name()}` (attached to every "
        f"release).\n\n"
        f"## Credits\n\n{credits_md}\n"
    )


def bbcode(component: str) -> str:
    """The f95 post of one component."""
    comp = common.project()["components"][component]
    version = common.read_version(component)
    site = common.project()["project"]["site_url"]
    credits_bb = "\n".join(
        f"[*]{common.markdown_to_bbcode(line)}"
        for line in common.credit_lines(component)
    )
    return (
        f"[CENTER][SIZE=6][B]Twisted Thoughts: {comp['title']} "
        f"{common.version_string(component)}[/B][/SIZE][/CENTER]\n\n"
        f"{comp.get('description', '')}\n\n"
        f"[B]Game version[/B]: {version['game_version']}\n\n"
        f"[B]Get it[/B]\n[LIST]\n"
        f"[*]Download: [URL={common.release_url(component)}]this release[/URL]\n"
        f"[*]Details: [URL]{site}#{comp['anchor']}[/URL]\n[/LIST]\n\n"
        f"Both mods in one zip: {common.combined_zip_name()} (on the release page).\n\n"
        f"[B]Credits[/B]\n[LIST]\n{credits_bb}\n[/LIST]\n"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("components", nargs="*", help="default: all")
    ap.add_argument("--bbcode", action="store_true")
    a = ap.parse_args(argv)
    wanted: list[str] = a.components or common.component_ids()
    unknown = [c for c in wanted if c not in common.component_ids()]
    if unknown:
        ap.error(f"unknown component {unknown[0]} (known: {common.component_ids()})")
    render = bbcode if a.bbcode else markdown
    print("\n\n".join(render(c) for c in wanted))
    return 0


if __name__ == "__main__":
    sys.exit(main())
