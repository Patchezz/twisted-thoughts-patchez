"""The release zip: layout, README.txt and reproducible bytes."""

import zipfile
lazy from pathlib import Path

import pytest

from twistedthoughts.release import common, package, plaintext


@pytest.fixture
def fake_mod(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository with one mod ("cheat") in a temp folder."""
    mod = tmp_path / "mods" / "cheat"
    (mod / "game" / "sub").mkdir(parents=True)
    (mod / "game" / "zz_cheat.rpy").write_text("init 999:\n    pass\n")
    (mod / "game" / "sub" / "data.json").write_text("{}\n")
    (mod / "game" / "zz_cheat.rpyc").write_bytes(b"compiled")
    (mod / "game" / "__pycache__").mkdir()
    (mod / "game" / "__pycache__" / "x.pyc").write_bytes(b"x")
    (mod / "README.md").write_text("# Cheat Mod\n\n## Features\n\n- **Money** edit\n")
    monkeypatch.setattr(common, "MODS", tmp_path / "mods")
    return tmp_path


def test_zip_holds_game_files_and_readme_txt(fake_mod: Path) -> None:
    out = package.package("cheat", fake_mod / "dist")
    assert out.name == f"TwistedThoughts-CheatMod-v{common.version_string('cheat')}.zip"
    with zipfile.ZipFile(out) as z:
        assert set(z.namelist()) == {
            "game/zz_cheat.rpy",
            "game/sub/data.json",
            "README.txt",
        }
        readme = z.read("README.txt").decode("utf-8")
    assert "Money edit" in readme
    assert "**" not in readme
    assert "Sether0" in readme  # the credits are in the zip


def test_zip_is_byte_identical_for_identical_input(fake_mod: Path) -> None:
    first = package.package("cheat", fake_mod / "a").read_bytes()
    second = package.package("cheat", fake_mod / "b").read_bytes()
    assert first == second


def test_every_component_has_a_readme_and_a_zip_name() -> None:
    for cid in common.component_ids():
        assert (common.mod_dir(cid) / "README.md").is_file()
        name = common.zip_name(cid)
        assert name.startswith("TwistedThoughts-") and name.endswith(".zip")


def test_expect_tag_must_match_the_version_file() -> None:
    cid = common.component_ids()[0]
    assert package.main([cid, "--expect-tag", common.tag_name(cid)]) == 0
    assert package.main([cid, "--expect-tag", "x/v0.0.1-r9"]) == 1


def test_plain_text_conversion() -> None:
    text = plaintext.to_text(
        "# Title\n\nSome **bold**, `code` and a [link](https://x.org/a).\n\n"
        "| a | b |\n| --- | --- |\n| 1 | 2 |\n\n```\nraw\n```\n"
    )
    assert text.startswith("Title\n=====\n")
    assert "Some bold, code and a link (https://x.org/a)." in text
    assert "---" not in text.split("raw")[0].split("a  |  b")[1]
    assert "1  |  2" in text
    assert "    raw" in text


def test_combined_zip_has_both_mods_and_no_duplicate_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mods = tmp_path / "mods"
    for d, name in (("walkthrough", "walkthrough_mod.rpy"), ("cheat", "cheat_mod.rpy")):
        (mods / d / "game").mkdir(parents=True)
        (mods / d / "game" / name).write_text("init 999:\n    pass\n")
        (mods / d / "README.md").write_text(f"# {d}\n\n- feature of {d}\n")
    monkeypatch.setattr(common, "MODS", mods)
    out = package.package_combined(tmp_path / "dist")
    assert out.name == common.combined_zip_name()
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        assert len(names) == len(set(names))
        assert set(names) == {
            "game/walkthrough_mod.rpy",
            "game/cheat_mod.rpy",
            "README.txt",
        }
        readme = z.read("README.txt").decode("utf-8")
    assert "feature of walkthrough" in readme
    assert "feature of cheat" in readme
    assert "Sether0" in readme


def test_combined_zip_refuses_a_file_both_mods_ship(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mods = tmp_path / "mods"
    for d in ("walkthrough", "cheat"):
        (mods / d / "game").mkdir(parents=True)
        (mods / d / "game" / "same.rpy").write_text("x\n")
        (mods / d / "README.md").write_text("# x\n")
    monkeypatch.setattr(common, "MODS", mods)
    with pytest.raises(ValueError, match=r"game/same\.rpy"):
        package.combined_files()


def test_the_real_mods_do_not_collide() -> None:
    files = package.combined_files()  # raises on a duplicate path
    assert "README.txt" in files


def test_combined_name_holds_both_versions() -> None:
    name = common.combined_zip_name()
    assert name.startswith("TwistedThoughts-Mods-")
    for cid in common.component_ids():
        assert f"-{cid}-r{common.read_version(cid)['revision']}" in name
