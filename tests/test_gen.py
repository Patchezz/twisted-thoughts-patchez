"""The Walkthrough Mod's data generator on small made-up scripts (no game needed)."""

from typing import Any
lazy from pathlib import Path

from twistedthoughts.gen.build_data import build
from twistedthoughts.gen.rpyscan import parse

SCRIPT = '''\
init python:
    def rosierel(a):
        global rosie_rel
        rosie_rel = rosie_rel + a

default per = 0
default rosie_rel = 0
default richard_power = True
default kissed = False
default gallery_scenes = {
    "day1": {
        "jour_label": "scene_001",
        "scenes": [
            {
                "img": "x",
                "nom": _("Avec [Rosie]"),
                "label": "scene_room",
            }
        ]
    }
}

label scene_001:
    show text _("""Line one
    # not a comment, still the same string
    line three""")
menu menu_001:
    "Kiss her":
        $ per += 2
        $ rosierel(10)
        jump scene_kiss
    "Use your power" if(richard_power):
        $ richard_power = False
        if per > 5:
            $ rosierel(-5)
        jump scene_room
    "Leave":
        jump scene_end

label scene_kiss:
    $ kissed = True
    jump scene_end

label scene_room:
    "..."
    jump scene_end

label scene_end:
    if kissed:
        "She smiles."
    if rosie_rel > 50:
        jump scene_room
    return
'''

TL = """\
translate english strings:
    old "Avec [Rosie]"
    new "With [Rosie]"
"""


def data(tmp_path: Path) -> dict[str, Any]:
    (tmp_path / "script.rpy").write_text(SCRIPT, encoding="utf-8")
    tl = tmp_path / "tl" / "english"
    tl.mkdir(parents=True, exist_ok=True)
    (tl / "strings.rpy").write_text(TL, encoding="utf-8")
    out = build(tmp_path, tmp_path / "no-notes.toml", "9.9")
    menus = out["menus"]
    assert isinstance(menus, dict)
    return menus


def choice(tmp_path: Path, cap: str) -> dict[str, Any]:
    (m,) = data(tmp_path).values()
    found: dict[str, Any] = next(c for c in m["c"] if c["cap"] == cap)
    return found


def test_triple_quoted_text_is_one_node(tmp_path: Path) -> None:
    (tmp_path / "s.rpy").write_text(SCRIPT, encoding="utf-8")
    root = parse(tmp_path / "s.rpy")
    labels = [n.text for n in root.children if n.text.startswith("label")]
    assert "label scene_end:" in labels
    show = next(n for n in root.walk() if n.text.startswith("show text"))
    assert "line three" in show.text


def test_menu_key_day_and_label(tmp_path: Path) -> None:
    menus = data(tmp_path)
    ((key, m),) = menus.items()
    assert key == f"script.rpy:{SCRIPT.splitlines().index('menu menu_001:') + 1}"
    assert m["day"] == 1
    assert m["label"] == "scene_001"
    assert [c["cap"] for c in m["c"]] == ["Kiss her", "Use your power", "Leave"]


def test_effects_and_relationship_helpers(tmp_path: Path) -> None:
    kiss = choice(tmp_path, "Kiss her")
    assert kiss["eff"] == [["per", 2], ["rosie_rel", 10]]
    assert kiss["rels"]["rosie_rel"][0]["op"] == ">"


def test_condition_without_space_power_and_maybe_effects(tmp_path: Path) -> None:
    power = choice(tmp_path, "Use your power")
    assert power["cond"] == "(richard_power)"
    assert power["power"] is True
    assert power["ceff"] == [["rosie_rel", -5]]
    assert power["scene"] == "With [Rosie]"


def test_flag_set_and_closed_off(tmp_path: Path) -> None:
    kiss = choice(tmp_path, "Kiss her")
    assert [(c["mode"], c["var"], c["val"]) for c in kiss["cons"]] == [
        ("set", "kissed", "true")
    ]
    leave = choice(tmp_path, "Leave")
    assert [(c["mode"], c["var"]) for c in leave["cons"]] == [("lock", "kissed")]
