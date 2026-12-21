"""Game tier (local only, `-m game`): the Cheat Mod alone in the real game."""

from typing import Any
lazy from pathlib import Path

import pytest

from twistedthoughts.gameboot import probe

pytestmark = [pytest.mark.game, pytest.mark.xdist_group("game-cheat")]


@pytest.fixture(scope="module")
def seen(game_dir: Path) -> dict[str, Any]:
    return probe(game_dir, "cheat", "cheat")


def test_loads_alone(seen: dict[str, Any]) -> None:
    assert seen["errors"] == []
    assert seen["has_cheat"] is True
    assert seen["has_wtmod"] is False
    assert {"ptc_menu", "ptc_button", "ptc_row"} <= set(seen["screens"])


def test_every_variable_is_there(seen: dict[str, Any], facts: dict[str, Any]) -> None:
    assert seen["cheat_stats"] == facts["cheat_stats"]
    assert seen["cheat_rels"] == facts["cheat_rels"]
    assert seen["cheat_errors"] == []


def test_values_are_clamped(seen: dict[str, Any]) -> None:
    assert seen["clamp_high"] == 100
    assert seen["clamp_low"] == 0


def test_power_recharge_switch(seen: dict[str, Any]) -> None:
    assert seen["power_recharged"] is True
    assert seen["power_normal_stays_used"] is True
