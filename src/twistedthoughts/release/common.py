"""Shared helpers for the site build, the release tooling and the packager."""

import re
import tomllib
from typing import NotRequired, TypedDict
lazy from pathlib import Path

from twistedthoughts.paths import MODS, ROOT

PLACEHOLDER = "ORIGINAL_AUTHOR"


class Component(TypedDict):
    """One releasable part, from `[components.<id>]` in project.toml."""

    title: str
    package_name: str
    dir: str
    anchor: str
    version_file: str
    description: NotRequired[str]


class ProjectInfo(TypedDict):
    name: str
    game: str
    release_base_url: str
    site_url: str
    maintainer: str


class Credits(TypedDict):
    game_author: str
    game_url: str
    game_thread_title: str
    game_thread_url: str
    walkthrough_original_author: str
    walkthrough_original_url: str
    cheat_original_author: str
    cheat_original_url: str


class ProjectConfig(TypedDict):
    project: ProjectInfo
    credits: Credits
    components: dict[str, Component]


class VersionFile(TypedDict):
    game_version: str
    revision: int


def project() -> ProjectConfig:
    data = tomllib.loads((ROOT / "project.toml").read_text(encoding="utf-8"))
    return ProjectConfig(
        project=data["project"], credits=data["credits"], components=data["components"]
    )


def component_ids() -> list[str]:
    return list(project()["components"])


def mod_dir(component: str) -> Path:
    return MODS / project()["components"][component]["dir"]


def version_path(component: str) -> Path:
    return ROOT / project()["components"][component]["version_file"]


def read_version(component: str) -> VersionFile:
    data = tomllib.loads(version_path(component).read_text(encoding="utf-8"))
    return VersionFile(game_version=data["game_version"], revision=data["revision"])


def version_string(component: str) -> str:
    v = read_version(component)
    return f"{v['game_version']}-r{v['revision']}"


def tag_name(component: str) -> str:
    return f"{component}/v{version_string(component)}"


def release_url(component: str) -> str:
    base = project()["project"]["release_base_url"].rstrip("/")
    return f"{base}/{tag_name(component)}"


def releases_url() -> str:
    """The releases page of the repository (all versions)."""
    return project()["project"]["release_base_url"].rstrip("/").rsplit("/tag", 1)[0]


def zip_name(component: str) -> str:
    """File name of the component's release zip."""
    comp = project()["components"][component]
    return f"TwistedThoughts-{comp['package_name']}-v{version_string(component)}.zip"


def combined_game_version() -> str:
    """The game version both mods are for (joined with `+` if they ever differ)."""
    versions = dict.fromkeys(read_version(c)["game_version"] for c in component_ids())
    return "+".join(versions)


def combined_zip_name() -> str:
    """File name of the zip with every mod, e.g.
    `TwistedThoughts-Mods-0.35-wtmod-r1-cheat-r1.zip`.

    It holds the current versions of all components, whichever of them is released.
    """
    parts = "-".join(f"{c}-r{read_version(c)['revision']}" for c in component_ids())
    return f"TwistedThoughts-Mods-{combined_game_version()}-{parts}.zip"


def combined_url() -> str:
    """Download link of the combined zip: the latest release carries it."""
    return f"{releases_url()}/latest/download/{combined_zip_name()}"


def asset_url(component: str, filename: str) -> str:
    """Direct download URL of a file attached to the component's release."""
    return f"{releases_url()}/download/{tag_name(component)}/{filename}"


# --- credits (one place: the [credits] table of project.toml) ----------------------


def _linked(name: str, url: str) -> str:
    return f"[{name}]({url})" if url else name


def placeholder_left() -> bool:
    """True while an original author is still the placeholder."""
    c = project()["credits"]
    return PLACEHOLDER in (
        c["walkthrough_original_author"],
        c["cheat_original_author"],
    )


def credit_lines(component: str | None = None) -> list[str]:
    """Credit lines in Markdown: all of them, or those of one component's release."""
    cfg = project()
    c, who = cfg["credits"], cfg["project"]["maintainer"]
    game = _linked(f"**{c['game_author']}**", c["game_url"])
    thread = _linked("f95zone thread", c["game_thread_url"])
    lines = [f"Game: **Twisted Thoughts** by {game} ({thread})."]
    if component in (None, "wtmod"):
        orig = _linked(
            f"**{c['walkthrough_original_author']}**", c["walkthrough_original_url"]
        )
        gv = read_version("wtmod")["game_version"]
        lines.append(
            f"Walkthrough Mod: continues the Twisted Thoughts walkthrough mod "
            f"for game version 0.3 by {orig}. Rebuilt for {gv} by {who}."
        )
    if component in (None, "cheat"):
        orig = _linked(f"**{c['cheat_original_author']}**", c["cheat_original_url"])
        gv = read_version("cheat")["game_version"]
        lines.append(
            f"Cheat Mod: the feature set follows the MindControl cheat mod "
            f"(the game's earlier name) by {orig}. Rewritten for {gv} by {who}."
        )
    return lines


def markdown_to_bbcode(text: str) -> str:
    """Bold and links of a credit line as BBCode (the f95 post)."""
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"[URL=\2]\1[/URL]", text)
    return re.sub(r"\*\*(.+?)\*\*", r"[B]\1[/B]", text)


def rewrite_version_file(text: str, game_version: str, revision: int) -> str:
    """`text` of a component's version file with the new game version and revision."""
    text = re.sub(r"(?m)^game_version\s*=.*$", f'game_version = "{game_version}"', text)
    return re.sub(r"(?m)^revision\s*=.*$", f"revision = {revision}", text)


def rewrite_pyproject_version(text: str, game_version: str) -> str:
    """`text` of pyproject.toml with `[project] version` set to the game version.

    PEP 440 cannot hold the per-component revisions, so only the game version goes here.
    """
    new, n = re.subn(
        r'(?m)^version\s*=\s*"[^"]*"', f'version = "{game_version}"', text, count=1
    )
    if n != 1:
        raise ValueError("no version in pyproject.toml")
    return new
