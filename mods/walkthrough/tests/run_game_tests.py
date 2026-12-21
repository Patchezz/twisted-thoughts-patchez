#!/usr/bin/env python3
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
"""pre-push hook entry: run both mods' game tests; FAIL (not skip) without a game.

Runs `uv run pytest mods -m game` with TT_REQUIRE_GAME=1.
"""

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def main() -> int:
    env = dict(os.environ, TT_REQUIRE_GAME="1")
    env.pop("VIRTUAL_ENV", None)
    cmd = ["uv", "run", "pytest", "mods", "-m", "game", "-q"]
    return subprocess.call(cmd, cwd=REPO, env=env)


if __name__ == "__main__":
    sys.exit(main())
