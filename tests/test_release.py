"""Versions, tags, credits and the release flow's pure parts."""

import re
import subprocess
lazy from pathlib import Path

import pytest

from twistedthoughts import credits as credits_mod
from twistedthoughts.paths import ROOT
from twistedthoughts.release import common, fingerprint, notes, package, release


def test_versions_are_game_version_dash_revision() -> None:
    for cid in common.component_ids():
        v = common.read_version(cid)
        assert common.version_string(cid) == f"{v['game_version']}-r{v['revision']}"
        assert common.tag_name(cid) == f"{cid}/v{common.version_string(cid)}"
        assert common.release_url(cid).endswith(common.tag_name(cid))


def test_tag_prefixes_are_the_component_ids() -> None:
    assert common.component_ids() == ["wtmod", "cheat"]


def test_rewrite_version_file() -> None:
    text = 'game_version = "0.35"\nrevision = 1\n'
    assert common.rewrite_version_file(text, "0.36", 1) == (
        'game_version = "0.36"\nrevision = 1\n'
    )
    assert "revision = 4" in common.rewrite_version_file(text, "0.35", 4)


def test_rewrite_pyproject_version() -> None:
    text = '[project]\nname = "x"\nversion = "0.35"\n'
    assert 'version = "0.36"' in common.rewrite_pyproject_version(text, "0.36")
    with pytest.raises(ValueError, match="no version"):
        common.rewrite_pyproject_version("[project]\n", "0.36")


def test_credits_name_every_author_and_the_game() -> None:
    cfg = common.project()["credits"]
    everything = "\n".join(common.credit_lines())
    for name in (
        cfg["game_author"],
        cfg["walkthrough_original_author"],
        cfg["cheat_original_author"],
    ):
        assert name in everything
    assert "Sether0" in "\n".join(common.credit_lines("cheat"))
    assert "Sether0" not in "\n".join(common.credit_lines("wtmod"))


def test_credits_files_follow_project_toml() -> None:
    """CREDITS.md and the README block are generated: `uv run tt-credits`."""
    assert credits_mod.main(["--check"]) == 0


def test_release_notes_hold_the_credits_and_the_zip_name() -> None:
    for cid in common.component_ids():
        md = notes.markdown(cid)
        assert common.zip_name(cid) in md
        assert "## Credits" in md
        assert "SpecialMind" in md
        assert "[B]" in notes.bbcode(cid)


def test_fingerprint_ignores_revision_numbers_only() -> None:
    a = {"README.txt": b"Cheat Mod 0.35-r1\n", "game/x.rpy": b"init:\n"}
    b = {"README.txt": b"Cheat Mod 0.35-r9\r\n", "game/x.rpy": b"init:\n"}
    c = {"README.txt": b"Cheat Mod 0.35-r1\n", "game/x.rpy": b"init 1:\n"}
    assert fingerprint.fingerprint(a) == fingerprint.fingerprint(b)
    assert fingerprint.fingerprint(a) != fingerprint.fingerprint(c)


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


def init_repo(repo: Path) -> None:
    git(repo, "init", "-q", "-b", "dev")
    git(repo, "config", "user.name", "t")
    git(repo, "config", "user.email", "t@example.org")
    (repo / "f.txt").write_text("one\n")
    git(repo, "add", "f.txt")
    git(repo, "commit", "-q", "-m", "first")


def test_snapshot_release_writes_one_commit_on_main_and_tags_it(
    tmp_path: Path,
) -> None:
    init_repo(tmp_path)
    tags = [("cheat/v0.35-r1", "Cheat Mod 0.35-r1")]
    sha, created = release.snapshot_release("Game: Cheat Mod", tags, cwd=tmp_path)
    assert created
    assert git(tmp_path, "rev-parse", "main") == sha
    assert git(tmp_path, "rev-parse", "dev^{tree}") == git(
        tmp_path, "rev-parse", "main^{tree}"
    )
    assert git(tmp_path, "tag", "--points-at", sha) == "cheat/v0.35-r1"
    # the same tree again: no new commit, and an existing tag is refused
    with pytest.raises(release.GitError, match="already exists"):
        release.snapshot_release("again", tags, cwd=tmp_path)
    again, made = release.snapshot_release(
        "again", [("wtmod/v0.35-r1", "Walkthrough Mod")], cwd=tmp_path
    )
    assert (again, made) == (sha, False)


def test_previous_reads_the_fingerprint_from_the_tag(tmp_path: Path) -> None:
    init_repo(tmp_path)
    assert fingerprint.previous("cheat", cwd=tmp_path) is None
    msg = fingerprint.tag_message("Cheat Mod", "0.35-r1", "abc123")
    git(tmp_path, "tag", "-a", "cheat/v0.35-r1", "-m", msg)
    assert fingerprint.previous("cheat", cwd=tmp_path) == ("cheat/v0.35-r1", "abc123")
    git(tmp_path, "tag", "-a", "cheat/v0.35-r2", "-m", "no payload")
    assert fingerprint.previous("cheat", cwd=tmp_path) == ("cheat/v0.35-r2", None)


def test_bbcode_links_with_bold_text() -> None:
    out = common.markdown_to_bbcode("by [**Sether0**](https://x.org/p) here")
    assert out == "by [URL=https://x.org/p][B]Sether0[/B][/URL] here"


def test_readme_links_are_https_or_relative_and_nothing_points_at_a_site() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "github.io" not in text
    for url in re.findall(r"\]\(([^)\s]+)\)", text):
        assert url.startswith(("https://", "#")) or (ROOT / url).exists(), url


def test_readme_has_the_download_links_and_the_install_section() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert text.index("## Download") < text.index("## Install")
    block = text.split("<!-- downloads:start -->")[1].split("<!-- downloads:end -->")[0]
    assert common.combined_url() in block
    assert block.index(common.combined_zip_name()) < block.index(
        common.zip_name("wtmod")
    )
    for cid in common.component_ids():
        assert common.asset_url(cid, common.zip_name(cid)) in block
    for title in ("Walkthrough Mod", "Cheat Mod"):
        assert f"## {title}" in text


def test_nothing_in_the_repo_text_mentions_a_github_pages_site() -> None:
    for path in (
        "project.toml",
        "CLAUDE.md",
        "CREDITS.md",
        "docs/agents/releases.md",
        ".github/workflows/publish.yml",
    ):
        assert "github.io" not in (ROOT / path).read_text(encoding="utf-8"), path
    assert "github.io" not in "\n".join(
        notes.markdown(c) for c in common.component_ids()
    )
    for cid in common.component_ids():
        assert "github.io" not in package.readme_txt(cid)
    assert "github.io" not in package.combined_readme()
