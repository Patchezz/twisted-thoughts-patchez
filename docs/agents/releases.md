# Releases (read when releasing or versioning)

- Version format `<game version>-r<N>` per component (`mods/<dir>/mod.toml`); tags
  `wtmod/v0.35-r1`, `cheat/v0.35-r1`. A broken release is fixed by bumping N.
  `pyproject.toml`'s version follows the game version (PEP 440 cannot hold revisions).
- A component whose release would be identical to its last one (same zip files apart
  from the revision number; `release/fingerprint.py`, stored in the tag) is not released
  and not bumped; `--force` overrides, a new `--game-version` is always released.
- Work happens on a local `dev` branch. `main` gets exactly one commit per release,
  written by `uv run tt-release <components> [--bump | --game-version X]` (a snapshot of
  dev); it first runs `tt-verify` on the tree unless that tree already passed
  (`--skip-verify` to skip). Push `main` and the new tags together:
  `git push --atomic origin main <tags>`. `publish.yml` then tests, packages every
  tagged component, and creates their releases only if all of them succeeded.
- The main download is ONE zip with both mods,
  `TwistedThoughts-Mods-<game version>-wtmod-r<N>-cheat-r<M>.zip` (`tt-package combined`);
  `publish.yml` attaches it, built from the current versions of both mods, to every
  release whichever components are tagged. The README links it through
  `releases/latest/download/` (`tt-release` refreshes the link when it bumps). The two mods must never ship a file with the same path
  (`combined_files` raises, and a test checks it). The split per-mod zips stay.
- Release notes need no hand-written changelog: `tt-notes [component] [--bbcode]`
  generates them (and the f95 post) from `project.toml`, with the credits.
- `tt-release` refuses while a credited author in `project.toml` is still the placeholder
  `ORIGINAL_AUTHOR`.

| Maintainer says | Run (from a clean `dev`) |
|---|---|
| "bump walkthrough mod" | `uv run tt-release wtmod --bump` |
| "bump cheat mod" | `uv run tt-release cheat --bump` |
| "bump both" | `uv run tt-release wtmod cheat --bump` |
| "release the new game version X" | `uv run tt-release wtmod cheat --game-version X` |

If verification fails after a bump, the bump commit is undone automatically. Make no
commit on `main` after `tt-release`: `publish.yml` only releases tags that point at the
head of `main`. To review first: `git push origin main:review/<name>`, open a PR, and
after the review push `main` and the tags.
