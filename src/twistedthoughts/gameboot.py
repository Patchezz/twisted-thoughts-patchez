"""Boot the real game headless with the mods, for the local `game` test tier.

The game folder comes from env TT_GAME_DIR or `mods/<mod>/tests/local.toml`
(`game_dir = "..."`, gitignored). It is never modified: a sandbox under `work/` gets
hard links to its files (no 2 GB copy) plus the mod files, and Ren'Py's saves and
persistent data are redirected into the sandbox so a test never touches real saves.
"""

import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODS = REPO / "mods"
WORK = REPO / "work" / "game-sandbox"
EXE_STEM = "Twisted-Thoughts"

NO_GAME_HELP = (
    "Twisted Thoughts game folder not found. Set the environment variable TT_GAME_DIR "
    f"to the folder that contains {EXE_STEM}.exe, or create "
    "mods/<mod>/tests/local.toml (gitignored) with:\n"
    '    game_dir = "<path to the game folder>"'
)


def find_game_dir() -> Path | None:
    cand = os.environ.get("TT_GAME_DIR")
    if not cand:
        for local in sorted(MODS.glob("*/tests/local.toml")):
            cand = tomllib.loads(local.read_text(encoding="utf-8")).get("game_dir")
            if cand:
                break
    if not cand:
        return None
    p = Path(cand)
    if not p.is_absolute():
        p = REPO / p  # local.toml paths are relative to the repo
    ok = (p / "game").is_dir() and (p / "renpy").is_dir()
    return p if ok else None


def _link_tree(src: Path, dst: Path) -> None:
    for path in src.rglob("*"):
        target = dst / path.relative_to(src)
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            target.hardlink_to(path)
        except OSError:
            shutil.copy2(path, target)


def sandbox(game: Path, name: str, files: list[Path]) -> Path:
    """A fresh game folder `work/game-sandbox/<name>/game` holding `files` in game/."""
    root = WORK / name
    if root.exists():
        shutil.rmtree(root)
    gdir = root / "game"
    gdir.mkdir(parents=True)
    for top in game.iterdir():
        if top.name == "game":
            continue
        if top.is_dir():
            _link_tree(top, gdir / top.name)
        else:
            (gdir / top.name).hardlink_to(top)
    (gdir / "game").mkdir()
    for sub in (game / "game").iterdir():
        if sub.name in ("saves", "cache") or sub.suffix in (".rpy", ".rpyc"):
            continue  # a clean copy: no saves, no other mods
        target = gdir / "game" / sub.name
        if sub.is_dir():
            _link_tree(sub, target)
        else:
            target.hardlink_to(sub)
    for f in files:
        shutil.copy2(f, gdir / "game" / f.name)
    return gdir


def launcher(root: Path) -> list[str]:
    win = root / "lib" / "py3-windows-x86_64" / "python.exe"
    if sys.platform == "win32" and win.exists():
        return [str(win), "-O", f"{EXE_STEM}.py", "."]
    return ["bash", f"{EXE_STEM}.sh"]


def run(root: Path, extra: list[str], timeout: int) -> tuple[int, str]:
    """Run the game in `root` headless; (exit code, output). Kills it on timeout."""
    profile = root.parent / "profile"
    profile.mkdir(exist_ok=True)
    env = dict(
        os.environ,
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
        RENPY_RENDERER="sw",
        RENPY_PERFORMANCE_TEST="0",
        APPDATA=str(profile),
        HOME=str(profile),
        XDG_DATA_HOME=str(profile),
    )
    p = subprocess.Popen(
        launcher(root) + extra,
        cwd=root,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(p.pid)],
                capture_output=True,
                check=False,
            )
        else:
            p.kill()
        out, _ = p.communicate()
        return -1, out
    return p.returncode, out


def mod_files(*mods: str) -> list[Path]:
    """The shipped game/ files of the named mod folders."""
    return [
        f for m in mods for f in sorted((MODS / m / "game").iterdir()) if f.is_file()
    ]


PROBE = REPO / "tests" / "game" / "zz_test_probe.rpy"


def probe(game: Path, name: str, *mods: str) -> dict[str, object]:
    """Boot a sandbox with `mods` and the test probe; the probe's findings."""
    root = sandbox(game, name, [*mod_files(*mods), PROBE])
    code, out = run(root, [], timeout=300)
    result = root / "zz_test_result.json"
    if code != 0 or not result.is_file():
        msg = f"game exited with {code}, no probe result:\n{out[-3000:]}"
        raise RuntimeError(msg)
    loaded: dict[str, object] = json.loads(result.read_text(encoding="utf-8"))
    return loaded


def lint(game: Path, name: str, *mods: str) -> tuple[int, str]:
    """Ren'Py's lint on a sandbox with `mods` (checks every script and screen)."""
    root = sandbox(game, name, mod_files(*mods))
    return run(root, ["lint"], timeout=600)
