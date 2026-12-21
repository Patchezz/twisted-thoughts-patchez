"""Game tier (local only, `-m game`): the Walkthrough Mod in the real game.

Boots a sandbox of your game copy (see twistedthoughts.gameboot) headless with only
this mod and a test probe, then compares what the probe saw with the facts file.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from twistedthoughts.gameboot import lint, probe

pytestmark = [pytest.mark.game, pytest.mark.xdist_group("game-wtmod")]
DATA = Path(__file__).resolve().parents[1] / "game" / "walkthrough_data.json"


@pytest.fixture(scope="module")
def seen(game_dir: Path) -> dict[str, Any]:
    return probe(game_dir, "wtmod", "walkthrough")


def test_data_is_for_this_game(seen: dict[str, Any], facts: dict[str, Any]) -> None:
    assert seen["errors"] == []
    assert seen["has_wtmod"] is True
    assert seen["has_cheat"] is False
    assert seen["load"] == "ok"
    assert seen["data_version"] == facts["game_version"]
    assert seen["menus_total"] == facts["menus_total"]


def test_every_menu_has_data_by_line(seen: dict[str, Any]) -> None:
    assert seen["keys_not_menus"] == []
    assert seen["menus_without_data"] == 0
    assert seen["data_menus"] == seen["menus_total"]
    assert seen["menus_found_by_line"] == seen["data_menus"]


def test_captions_match_the_game(seen: dict[str, Any], facts: dict[str, Any]) -> None:
    assert seen["caption_mismatch"] == []
    data = json.loads(DATA.read_text(encoding="utf-8"))["menus"]
    assert sum(len(m["c"]) for m in data.values()) == facts["choices"]


def test_every_hint_renders_without_error(seen: dict[str, Any]) -> None:
    assert seen["wt_errors"] == []
    assert "choice" in seen["screens"]


def test_both_mods_pass_lint(game_dir: Path) -> None:
    code, out = lint(game_dir, "lint-both", "walkthrough", "cheat")
    assert code == 0, out[-3000:]
    for name in ("walkthrough_mod.rpy", "patchez_cheat_mod.rpy"):
        assert name not in out, out[-3000:]
