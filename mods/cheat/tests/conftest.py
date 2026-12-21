import json
import os
from pathlib import Path
from typing import Any

import pytest

from twistedthoughts.gameboot import NO_GAME_HELP, find_game_dir

FACTS = (
    Path(__file__).resolve().parents[2]
    / "walkthrough"
    / "tests"
    / "fixtures"
    / "game-0.35-facts.json"
)


@pytest.fixture(scope="session")
def game_dir() -> Path:
    p = find_game_dir()
    if p is None:
        if os.environ.get("TT_REQUIRE_GAME") == "1":
            pytest.fail(NO_GAME_HELP, pytrace=False)
        pytest.skip(NO_GAME_HELP)
    return p


@pytest.fixture(scope="session")
def facts() -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads(FACTS.read_text(encoding="utf-8"))
    return loaded
