# New game version (read when the game updates)
Read [game-developer.md](game-developer.md) first: updates can break or hide things, so
the health check is read before anything else.

1. Get the new game into a folder outside this repo. Never commit game files.
2. `uv run tt-gamecheck --game <game dir>`: compares it with the last profile in
   `data/versions/`. A `BAD` line means stop and find out why. When it is clean, save the
   new profile with `--version <new>` (names and counts only, no script text).
3. `uv run tt-gen --game <game dir> --version <new>`: regenerates
   `mods/walkthrough/game/walkthrough_data.json` from that version's own scripts and
   prints what changed for players (menus new or gone, choices whose condition, effects
   or power use changed). Review `mods/walkthrough/notes.toml` (hand-written notes, keyed
   by flag and value) for notes that now point at nothing or need new wording.
4. Update the facts the game tests expect: `mods/walkthrough/tests/fixtures/`
   (copy to `game-<new>-facts.json`: menu and choice counts, the Cheat Mod's variables)
   and point the conftests at it.
5. Point the game tests at the new copy (`TT_GAME_DIR` or `mods/<mod>/tests/local.toml`)
   and run `uv run tt-verify` (full, includes the `game` tier: each mod booted alone,
   both together through Ren'Py's lint). Fix the Cheat Mod for every variable that moved
   (`PTC_STATS`, `PTC_RELS` in `patchez_cheat_mod.rpy`).
6. `uv run tt-release wtmod cheat --game-version <new>`: bumps both mods to
   `<new>-r1`, verifies, writes the release commit on `main` and tags it. It never
   pushes (see [releases.md](releases.md)).

## How the generator reads the script
`src/twistedthoughts/gen/`: `rpyscan.py` turns `script.rpy` into an indentation tree
(text only, nothing runs); `build_data.py` reads, per menu choice, its condition, its
stat and relationship changes (the `*rel()` helpers are found in the script), power use,
the gallery scene it leads to, and story flags: `set` (on the choice's own way to the
next menu), `path` (only reachable through this choice's branch) and `lock` (another
choice's branch sets it and this one can never get it). Days come from the gallery's
`jour_label` table. Keys are `script.rpy:<line of the menu statement>`; the mod also
finds a menu by its captions when lines moved.
