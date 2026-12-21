"""Build the release zip of a component into dist/, deterministically.

    uv run tt-package wtmod
    uv run tt-package cheat
    uv run tt-package cheat --notes        # print the release notes
    uv run tt-package combined             # the zip with both mods

dist/TwistedThoughts-<package_name>-v<version>.zip holds every file of
mods/<dir>/game/ under `game/` and a README.txt (the mod's README.md as plain text,
with the credits). The player extracts it into the game's main folder.

dist/TwistedThoughts-Mods-<game version>-wtmod-r<N>-cheat-r<M>.zip is the main download:
the game/ files of every mod (their names must not collide) and one README.txt. It is
attached to every release, whichever components are tagged.

Zips are byte-identical for identical input: sorted entries, fixed 1980-01-01
timestamps, no absolute paths.
"""

import argparse
import sys
import zipfile
lazy from pathlib import Path

from twistedthoughts.paths import ROOT
from twistedthoughts.release import common, plaintext
from twistedthoughts.release import notes as notes_mod

COMBINED = "combined"
STAMP = (1980, 1, 1, 0, 0, 0)
SKIP_SUFFIXES = (".rpyc", ".rpymc", ".bak", ".pyc")

HEADER = """Twisted Thoughts - {title} {version}
(made for game version {game_version})

INSTALL: extract this zip into the game's main folder (where the game's program
is). The files go into its game folder. Delete them there to uninstall.

Downloads, details and issues: {repo}
"""


def write_zip(out: Path, files: dict[str, Path | bytes]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arc in sorted(files):
            info = zipfile.ZipInfo(arc, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 3
            src = files[arc]
            z.writestr(info, src if isinstance(src, bytes) else src.read_bytes())


def tree(base: Path, prefix: str = "") -> dict[str, Path]:
    """Every shipped file under `base`, keyed by its path in the zip."""
    return {
        prefix + p.relative_to(base).as_posix(): p
        for p in sorted(base.rglob("*"))
        if p.is_file()
        and "__pycache__" not in p.parts
        and not p.name.endswith(SKIP_SUFFIXES)
    }


def readme_txt(component: str) -> str:
    """README.txt of the zip: install note, the mod's README as text, the credits."""
    comp = common.project()["components"][component]
    version = common.read_version(component)
    body = plaintext.to_text(
        (common.mod_dir(component) / "README.md").read_text(encoding="utf-8")
    )
    credits_txt = "\n".join(
        f"- {plaintext.inline(line)}" for line in common.credit_lines(component)
    )
    head = HEADER.format(
        title=comp["title"],
        version=common.version_string(component),
        game_version=version["game_version"],
        repo=common.project()["project"]["repo_url"],
    )
    return f"{head}\n{body}\nCREDITS\n-------\n{credits_txt}\n"


def mod_files(component: str) -> dict[str, Path | bytes]:
    """What the zip holds: the mod's game/ files and README.txt."""
    files: dict[str, Path | bytes] = dict(
        tree(common.mod_dir(component) / "game", "game/")
    )
    files["README.txt"] = readme_txt(component).encode("utf-8")
    return files


def combined_readme() -> str:
    """README.txt of the combined zip: every mod's README, then the credits."""
    cfg = common.project()
    parts = [
        HEADER.format(
            title="Mods (all in one)",
            version=" + ".join(
                f"{cfg['components'][c]['title']} {common.version_string(c)}"
                for c in common.component_ids()
            ),
            game_version=common.combined_game_version(),
            repo=cfg["project"]["repo_url"],
        )
    ]
    for cid in common.component_ids():
        title = cfg["components"][cid]["title"]
        body = plaintext.to_text(
            (common.mod_dir(cid) / "README.md").read_text(encoding="utf-8")
        )
        parts.append(
            f"\n{'#' * 70}\n{title.upper()} {common.version_string(cid)}\n\n{body}"
        )
    credits_txt = "\n".join(
        f"- {plaintext.inline(line)}" for line in common.credit_lines()
    )
    return "".join(parts) + f"\nCREDITS\n-------\n{credits_txt}\n"


def combined_files() -> dict[str, Path | bytes]:
    """The game/ files of every mod plus one README.txt.

    Raises ValueError if two mods ship a file with the same path: the mods must stay
    side by side in one game folder.
    """
    files: dict[str, Path | bytes] = {}
    owner: dict[str, str] = {}
    for cid in common.component_ids():
        for arc, src in tree(common.mod_dir(cid) / "game", "game/").items():
            if arc in owner:
                msg = f"{arc} is shipped by both {owner[arc]} and {cid}"
                raise ValueError(msg)
            owner[arc], files[arc] = cid, src
    files["README.txt"] = combined_readme().encode("utf-8")
    return files


def package_combined(out_dir: Path | None = None) -> Path:
    """Write the combined zip into `out_dir` (default dist/); return its path."""
    out = (out_dir or ROOT / "dist") / common.combined_zip_name()
    write_zip(out, combined_files())
    return out


def package(component: str, out_dir: Path | None = None) -> Path:
    """Write the component's zip into `out_dir` (default dist/); return its path."""
    out = (out_dir or ROOT / "dist") / common.zip_name(component)
    write_zip(out, mod_files(component))  # creates dist/ in a fresh CI checkout
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("component", choices=[*common.component_ids(), COMBINED])
    ap.add_argument("--notes", action="store_true", help="print the release notes")
    ap.add_argument("--expect-tag", help="fail unless this is the component's tag")
    a = ap.parse_args(argv)
    if a.component == COMBINED:
        if a.expect_tag is not None or a.notes:
            ap.error("--expect-tag and --notes are for one component")
        print(package_combined().relative_to(ROOT).as_posix())
        return 0
    if a.expect_tag is not None:
        want = common.tag_name(a.component)
        if a.expect_tag != want:
            print(f"tag {a.expect_tag} does not match the version file ({want})")
            return 1
        print(f"tag {a.expect_tag} matches the version file")
        return 0
    if a.notes:
        print(notes_mod.markdown(a.component))
        return 0
    print(package(a.component).relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
