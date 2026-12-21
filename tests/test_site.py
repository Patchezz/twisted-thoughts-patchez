"""The built page: stable ids, credits, downloads, portable (relative) links."""

import re
lazy from pathlib import Path

import pytest

from twistedthoughts.release import common
from twistedthoughts.site import build_site


@pytest.fixture(scope="module")
def html(site_dir: Path) -> str:
    return (site_dir / "index.html").read_text(encoding="utf-8")


def test_page_has_the_stable_anchors(html: str) -> None:
    for anchor in ("walkthrough-mod", "cheat-mod", "downloads", "credits", "top"):
        assert f'id="{anchor}"' in html


def test_component_anchors_come_from_project_toml() -> None:
    anchors = {c["anchor"] for c in common.project()["components"].values()}
    assert anchors == {"walkthrough-mod", "cheat-mod"}


def test_credits_are_on_the_page_and_in_the_footer(html: str) -> None:
    footer = html.split("<footer>")[1]
    cfg = common.project()["credits"]
    for name in (cfg["game_author"], cfg["cheat_original_author"]):
        assert name in html
        assert name in footer


def test_downloads_link_to_the_latest_release(html: str) -> None:
    for cid in common.component_ids():
        assert f'href="{common.release_url(cid)}"' in html
        assert common.zip_name(cid) in html


def test_links_are_relative_or_https(html: str) -> None:
    assert build_site.problems(html) == []
    assert 'href="static/style.css"' in html
    assert not re.search(r'(?:href|src)="/', html)  # no root-relative link


def test_problems_catches_a_missing_id_and_a_bad_link() -> None:
    found = build_site.problems('<a href="/abs">x</a><a href="C:\\x">y</a>')
    assert any("missing id" in f for f in found)
    assert any("/abs" in f for f in found)


def test_static_files_are_copied(site_dir: Path) -> None:
    assert (site_dir / "static" / "style.css").is_file()
    assert (site_dir / "static" / "fonts" / "Carlito-Regular.woff2").is_file()


def test_readme_headings_are_demoted_and_prefixed() -> None:
    html = build_site.render_markdown("# Title\n\n## Features\n\ntext\n", "cheat-mod")
    assert "<h1" not in html
    assert '<h3 id="cheat-mod-features">Features</h3>' in html


def test_repo_relative_links_become_absolute() -> None:
    html = build_site.absolute_links(
        '<a href="../../CREDITS.md">c</a><a href="#x">i</a>', "mods/cheat"
    )
    assert "/blob/main/CREDITS.md" in html
    assert 'href="#x"' in html


def test_combined_download_comes_first(html: str) -> None:
    first = html.index(common.combined_zip_name())
    for cid in common.component_ids():
        assert first < html.index(common.zip_name(cid))
    assert "Or download them separately" in html
