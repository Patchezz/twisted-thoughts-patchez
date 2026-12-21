# Twisted Thoughts mods: Walkthrough Mod and Cheat Mod

[![Walkthrough Mod release](https://img.shields.io/github/v/release/Patchezz/twisted-thoughts-patchez?filter=wtmod/*&label=Walkthrough%20Mod)](https://github.com/Patchezz/twisted-thoughts-patchez/releases)
[![Cheat Mod release](https://img.shields.io/github/v/release/Patchezz/twisted-thoughts-patchez?filter=cheat/*&label=Cheat%20Mod)](https://github.com/Patchezz/twisted-thoughts-patchez/releases)

Two small mods for the game **Twisted Thoughts** (by SpecialMind; f95zone thread:
[Mind Control \[Twisted Thoughts\]](https://f95zone.to/threads/mind-control-twisted-thoughts-v0-35-specialmind.188539/)),
made for game version **0.35**. Each is a patch file you drop into the game's `game` folder: no game file is
replaced, and you remove a mod by deleting its files.

| I want to... | Go here |
| --- | --- |
| **See what each mod does** | [Mods page](https://patchezz.github.io/twisted-thoughts-patchez/) |
| **Download both mods** (recommended) | [Releases](https://github.com/Patchezz/twisted-thoughts-patchez/releases): `TwistedThoughts-Mods-...zip` (the latest release carries it) |
| **Or download one mod** | [Releases](https://github.com/Patchezz/twisted-thoughts-patchez/releases): `TwistedThoughts-WalkthroughMod-v...zip` / `TwistedThoughts-CheatMod-v...zip` |
| **Report a mistake or a bug** | [Open an issue](https://github.com/Patchezz/twisted-thoughts-patchez/issues/new) |

Versions look like `0.35-r2`: the game version, then a revision number that goes up
whenever a release is fixed. Install: extract the zip into the game's main folder (where
the game's program is). Details of each mod: [Walkthrough Mod](mods/walkthrough/README.md),
[Cheat Mod](mods/cheat/README.md).

## Credits

<!-- credits:start -->
- Game: **Twisted Thoughts** by [**SpecialMind**](https://specialmind.itch.io/twisted-thoughts) ([f95zone thread](https://f95zone.to/threads/mind-control-twisted-thoughts-v0-35-specialmind.188539/)).
- Walkthrough Mod: continues the Twisted Thoughts walkthrough mod for game version 0.3 by [**md1993**](https://f95zone.to/threads/mind-control-twisted-thoughts-v0-35-specialmind.188539/post-22059033). Rebuilt for 0.35 by Patchez.
- Cheat Mod: the feature set follows the MindControl cheat mod (the game's earlier name) by [**Sether0**](https://f95zone.to/threads/mind-control-twisted-thoughts-v0-35-specialmind.188539/post-16427680). Rewritten for 0.35 by Patchez.
<!-- credits:end -->

Details in [CREDITS.md](CREDITS.md). If you are one of the original authors and want
something changed or removed, open an issue.

## For contributors and maintainers

<details>
<summary>Build, test and release</summary>

Needs [uv](https://docs.astral.sh/uv/) (Python 3.15). Contributor guide and repo map:
[CLAUDE.md](CLAUDE.md).

```
uv run tt-build                  # the page into public/
uv run tt-package wtmod          # a release zip into dist/ (also: cheat, combined)
uv run pytest                    # quick tests (no game, no browser)
uv run tt-verify --quick         # lint, types, quick tests, page check
uv run tt-verify                 # everything, incl. browser and game tests
```

The game is never in this repo. The game tests boot your own copy of the game: set
`TT_GAME_DIR` to the folder that holds the game's program, or put `game_dir = "..."` in
`mods/<mod>/tests/local.toml` (gitignored).

</details>
