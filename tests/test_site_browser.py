"""The page in a real browser, opened from file:// (the way any host serves it)."""

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from playwright.sync_api import Browser, Page

pytestmark = pytest.mark.site


@pytest.fixture
def page(browser: Browser) -> Iterator[Page]:
    context = browser.new_context(viewport={"width": 1366, "height": 768})
    pg = context.new_page()
    yield pg
    context.close()


def test_page_opens_with_font_and_sections(page: Page, site_dir: Path) -> None:
    errors: list[str] = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((site_dir / "index.html").as_uri(), wait_until="load")
    page.evaluate("document.fonts.ready")
    assert page.title().endswith("mods")
    for anchor in ("walkthrough-mod", "cheat-mod", "downloads", "credits"):
        assert page.locator(f"#{anchor}").count() == 1
    assert page.evaluate("document.fonts.check('16px Carlito')")
    assert errors == []


def test_header_links_land_below_the_sticky_header(page: Page, site_dir: Path) -> None:
    page.goto((site_dir / "index.html").as_uri(), wait_until="load")
    # where a section lands is the point here, not the scroll animation
    page.add_style_tag(content="html { scroll-behavior: auto !important; }")
    for anchor in ("cheat-mod", "downloads", "credits"):
        page.click(f"header.top nav a[href='#{anchor}']")
        page.wait_for_function("window.scrollY > 0")
        page.wait_for_timeout(50)
        header = page.evaluate(
            "document.querySelector('header.top').getBoundingClientRect().bottom"
        )
        top = page.evaluate(
            f"document.getElementById('{anchor}').getBoundingClientRect().top"
        )
        at_bottom = page.evaluate(
            "window.scrollY + window.innerHeight >= document.body.scrollHeight - 2"
        )
        # the last section cannot reach the top of a short page: then it is at the end
        assert header - 1 <= top
        assert top <= header + 40 or at_bottom
