# Twisted Thoughts mods: Walkthrough Mod and Cheat Mod

[![Walkthrough Mod release](https://img.shields.io/github/v/release/Patchezz/twisted-thoughts-patchez?filter=wtmod/*&label=Walkthrough%20Mod)](https://github.com/Patchezz/twisted-thoughts-patchez/releases)
[![Cheat Mod release](https://img.shields.io/github/v/release/Patchezz/twisted-thoughts-patchez?filter=cheat/*&label=Cheat%20Mod)](https://github.com/Patchezz/twisted-thoughts-patchez/releases)

Two small mods for the game **Twisted Thoughts** by SpecialMind (f95zone thread:
[Mind Control \[Twisted Thoughts\]](https://f95zone.to/threads/mind-control-twisted-thoughts-v0-35-specialmind.188539/)),
made for game version **0.35**. Original authors: md1993 (Walkthrough Mod) and Sether0
(Cheat Mod); see [Credits](#credits).

## Download

<!-- downloads:start -->
- **Both mods in one zip (recommended):** [TwistedThoughts-Mods-0.35-wtmod-r2-cheat-r2.zip](https://github.com/Patchezz/twisted-thoughts-patchez/releases/latest/download/TwistedThoughts-Mods-0.35-wtmod-r2-cheat-r2.zip)
- Walkthrough Mod alone (0.35-r2): [TwistedThoughts-WalkthroughMod-v0.35-r2.zip](https://github.com/Patchezz/twisted-thoughts-patchez/releases/download/wtmod/v0.35-r2/TwistedThoughts-WalkthroughMod-v0.35-r2.zip)
- Cheat Mod alone (0.35-r2): [TwistedThoughts-CheatMod-v0.35-r2.zip](https://github.com/Patchezz/twisted-thoughts-patchez/releases/download/cheat/v0.35-r2/TwistedThoughts-CheatMod-v0.35-r2.zip)
- Older versions: [all releases](https://github.com/Patchezz/twisted-thoughts-patchez/releases)
<!-- downloads:end -->

Versions look like `0.35-r2`: the game version, then a revision number that goes up
whenever a release is fixed.

## Install and uninstall

1. Extract the zip into the game's main folder (where `Twisted-Thoughts.exe` is). The
   files end up in the `game` folder; nothing of the game is replaced.
2. Start the game.

To uninstall, delete the mod's files from the `game` folder (listed in each mod's
section below).

## Walkthrough Mod

Shows, right under every choice, what it does. Continues md1993's mod for game version
0.3, rebuilt for 0.35 from the game's own script, so every hint is exact for 0.35.

- Effects under each choice: Perversity, Authority, relationship changes (green =
  gain, red = loss), and when a choice uses your mind-control power.
- Warnings about long-term consequences: **BIG BRANCH** (route-defining choices),
  **changes later story (Days X-Y)**, **closes off N things**.
- Details panel on hover: plain-English notes on the major branches and the
  relationship levels the game checks later, with your current value.
- Locked (grey) choices say what they need, e.g. `LOCKED - needs: Perversity > 60
  (you: Perversity 42)`.
- ON/OFF buttons for the hints and the panel (bottom left of the choice screen).

Files: `walkthrough_mod.rpy`, `walkthrough_data.json` (delete them, and
`walkthrough_mod.rpyc`, to uninstall). Details: [mods/walkthrough](mods/walkthrough/README.md).

## Cheat Mod

An in-game stat editor, following Sether0's MindControl cheat mod, rewritten for 0.35.
Open it with the **Cheats** button (bottom right) or **Shift+C**.

- Edit Money and Modifiers to assign.
- Edit Perversity, Virility, Stamina and Authority, and every relationship.
- Mind-control power: Normal / Instant recharge.
- Click a value to type it, or use the -10/-1/+1/+10 buttons.

Files: `patchez_cheat_mod.rpy` (delete it, and `patchez_cheat_mod.rpyc`, to uninstall).
Details: [mods/cheat](mods/cheat/README.md).

## Compatibility

- Both mods work with existing saves, and saves made with them load without them.
- They work together (the combined zip holds both) and next to the original 0.3 and
  MindControl mods, though you only need one version of each.
- They only read or edit what the game already has. On a newer game version, a menu or
  value that was renamed is simply not shown; the mods never stop the game.
- Designed and tested for Twisted Thoughts **0.35** on a clean game.

## Credits

<!-- credits:start -->
- Game: **Twisted Thoughts** by [**SpecialMind**](https://specialmind.itch.io/twisted-thoughts) ([f95zone thread](https://f95zone.to/threads/mind-control-twisted-thoughts-v0-35-specialmind.188539/)).
- Walkthrough Mod: continues the Twisted Thoughts walkthrough mod for game version 0.3 by [**md1993**](https://f95zone.to/threads/mind-control-twisted-thoughts-v0-35-specialmind.188539/post-22059033). Rebuilt for 0.35 by Patchez.
- Cheat Mod: the feature set follows the MindControl cheat mod (the game's earlier name) by [**Sether0**](https://f95zone.to/threads/mind-control-twisted-thoughts-v0-35-specialmind.188539/post-16427680). Rewritten for 0.35 by Patchez.
<!-- credits:end -->

Details in [CREDITS.md](CREDITS.md). If you are one of the original authors and want
something changed or removed, [open an issue](https://github.com/Patchezz/twisted-thoughts-patchez/issues/new).
Found a wrong or missing hint? Open an issue with the choice text and the day.

## For contributors and maintainers

<details>
<summary>Build, test and release</summary>

Needs [uv](https://docs.astral.sh/uv/) (Python 3.15). Contributor guide and repo map:
[CLAUDE.md](CLAUDE.md).

```
uv run tt-package wtmod          # a release zip into dist/ (also: cheat, combined)
uv run pytest                    # quick tests (no game needed)
uv run tt-verify --quick         # lint, types, quick tests, credits check
uv run tt-verify                 # everything, incl. the game tests
```

The game is never in this repo. The game tests boot your own copy of the game: set
`TT_GAME_DIR` to the folder that holds the game's program, or put `game_dir = "..."` in
`mods/<mod>/tests/local.toml` (gitignored).

</details>
