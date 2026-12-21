# Walkthrough Mod

Shows, right under every choice, what it does: Perversity, Authority, relationship
changes (green = gain, red = loss) and when a choice uses your mind-control power.
Continues md1993's walkthrough mod for game version 0.3 (see the credits), rebuilt for
0.35 from the game's own script, so every hint is exact for 0.35.

## What it shows

- **Under each choice:** its immediate effects, colour-coded, plus "maybe" effects that
  only happen when your stats allow it.
- **Long-term consequences:**
  - ⚠ **BIG BRANCH**: route-defining choices (the Elise date, Rosie's mind control,
    Emilie, Jay and Kate, ...).
  - ★ **changes later story (Days X-Y)**: sets something the game checks later.
  - ✗ **closes off N things**: rules something out for good in this playthrough.
- **Details panel** (hover a choice): plain-English notes on the major branches, which
  days and scenes are affected, and the relationship levels the game checks later, with
  your current value.
- **Locked (grey) choices** say what they need, e.g.
  `LOCKED - needs: Perversity > 60 (you: Perversity 42)`.
- **ON/OFF buttons** (bottom left of the choice screen) for the hints and the panel.

## Install

Extract the zip into the game's main folder (where `Twisted-Thoughts.exe` is). The two
files `walkthrough_mod.rpy` and `walkthrough_data.json` end up in the `game` folder.
Start the game. Updating from the 0.3 mod: overwrite the old files.

## Compatibility

- Works with existing saves, and saves made with it load without it.
- Works alongside the Cheat Mod (both are in the combined download) and alongside
  Sether0's cheat mod.
- Hints are in English, whatever language you play in.
- On a newer game version some menus may show no hints until the mod is updated; the
  mod never stops the game: a menu it cannot read just shows no hints.

## Uninstall

Delete `walkthrough_mod.rpy`, `walkthrough_mod.rpyc` and `walkthrough_data.json` from
the `game` folder.

## Found a wrong or missing hint?

Open an issue (or post in the f95zone thread) with the choice text and the day.
