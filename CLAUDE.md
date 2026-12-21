<!-- public contributor guide: safe to publish -->
# Twisted Thoughts mods: guide for contributors and AI agents

Two small mods for the Ren'Py game *Twisted Thoughts* (by SpecialMind), documented only
by the README (there is no website): the **Walkthrough Mod** (shows each choice's
effects under it) and the **Cheat Mod** (an in-game stat editor). Read this first instead of exploring the repo.
Personal notes go in `CLAUDE.local.md` (gitignored).

Credits are part of the project: the game is by **SpecialMind**, the original Walkthrough
Mod (game version 0.3) by **md1993**, the original MindControl cheat mod by **Sether0**.
They live in ONE place, the `[credits]` table of `project.toml`; `uv run tt-credits`
rewrites `CREDITS.md` and the README credits block from it (and the README download
links, which carry the versions), and the zips' README.txt and every release note read it. Never type a credited name by hand elsewhere.

## Setup
- Python 3.15 via [uv](https://docs.astral.sh/uv/): `uv sync`.
- Optional: `prek install` (or pre-commit) runs ruff on each commit.
- The game is never in this repo. For extraction and game tests point at your own copy:
  env `TT_GAME_DIR`, or `mods/<mod>/tests/local.toml` (gitignored) with `game_dir = "..."`.

## Commands
- `uv run tt-verify --quick`: ruff, format, mypy, pyrefly, default tests and the
  credits check (a few seconds).
- `uv run tt-verify`: everything, incl. the game tier. Run it once
  before you call a change done, and report its summary block as printed.
- `uv run tt-package wtmod|cheat|combined`: a release zip into `dist/` (`combined` is
  the main download with both mods).
- Targeted tests: `uv run pytest -q -m game -k <name>`. Plain `pytest` skips the
  `game` marker.
- `uv run tt-gamecheck`: health check of a game folder (hidden or machine-built code,
  vanished labels). `uv run tt-gen --game <dir> --version <v>`: re-read the game's choices
  into the Walkthrough Mod's data.

## Where things are
| Change | Edit |
|---|---|
| Walkthrough Mod | `mods/walkthrough/game/` (patch files + generated data), `README.md`, `mod.toml`, `notes.toml` (hand-written notes), `tests/` |
| Cheat Mod | `mods/cheat/game/`, `README.md`, `mod.toml`, `tests/` |
| Data generator (Walkthrough Mod) | `src/twistedthoughts/gen/` (`tt-gen`) |
| Game health check | `src/twistedthoughts/gamecheck.py` (`tt-gamecheck`) |
| Game tests (boot the real game headless, never a window) | `src/twistedthoughts/gameboot.py`, probe `tests/game/zz_test_probe.rpy`, `mods/<mod>/tests/`, facts `mods/walkthrough/tests/fixtures/` |
| Version profiles (names and counts only) | `data/versions/<version>/` |
| User documentation | root `README.md` (hand-written, except its two generated blocks: credits and download links, refreshed by `tt-credits`) |
| Zips, notes, releases | `src/twistedthoughts/release/` (`package.py`, `notes.py`, `release.py`, `fingerprint.py`) |
| Credits, hosts, components | `project.toml` |
| Tests | `tests/` (no game needed; pure unit tests) and `mods/<mod>/tests/` (game tier) |
| CI | `.github/workflows/tests.yml` (gate), `publish.yml` (releases, all-or-nothing) |

## Rules
- **Mods are patch files** (late `init` blocks / overrides), never copies of game
  scripts. The repo holds no game scripts or archives.
- **Mods fail soft** and can be turned off in game; see `docs/agents/game-developer.md`.
- **README:** the user-facing documentation. Links are https or relative, never to a
  website of this project (there is none); keep it short and update it with the mods.
- **Python:** 3.15, ruff (line length 88, broad rules), mypy `--strict` and pyrefly
  (strict) both clean with no ignore comments, tests parallel with pytest-xdist.
- **Report honestly:** only quote test results from runs you actually did.

## Task guides (read only the one you need)
| You are... | Read |
|---|---|
| updating for a new game version | `docs/agents/new-game-version.md` (and the next row, first) |
| touching a mod, a game update, or anything that reads game scripts | `docs/agents/game-developer.md` |
| bumping a version, tagging, releasing | `docs/agents/releases.md` |

The game is in active development: treat every new version as untrusted until
`tt-gamecheck` is clean.
