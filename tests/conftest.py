"""Expensive artefacts, built once per test run and shared by every xdist worker.

The site is built into a folder next to the workers' base temp folders, guarded by a
file lock: the first worker that needs it builds it, the others wait for the lock and
then reuse it. Without xdist the same code just builds once. Each worker also keeps one
Chromium for all of its browser tests.
"""

import os
from typing import TYPE_CHECKING, NoReturn

import pytest
from filelock import FileLock

from twistedthoughts.site.build_site import build

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from playwright.sync_api import Browser

# playwright is imported inside the fixture on purpose: pytest reads every attribute of
# a conftest, which would load it (slow) in every worker at start-up.

NO_CHROMIUM = "Chromium not available: uv run playwright install chromium"


def chromium_missing(error: Exception) -> NoReturn:
    """Skip, or fail when the pre-push hook requires Chromium (SITE_REQUIRE=1)."""
    msg = f"{NO_CHROMIUM} ({error})"
    if os.environ.get("SITE_REQUIRE") == "1":
        pytest.fail(msg, pytrace=False)
    pytest.skip(msg)


def shared_root(factory: pytest.TempPathFactory, worker_id: str) -> Path:
    """A folder every worker of this run sees (the base temp of the run itself)."""
    base = factory.getbasetemp()
    return base if worker_id == "master" else base.parent


@pytest.fixture(scope="session")
def site_dir(tmp_path_factory: pytest.TempPathFactory, worker_id: str) -> Path:
    """The built site (public/ layout), built once for the whole run."""
    root = shared_root(tmp_path_factory, worker_id)
    out, state = root / "site", root / "site.state"
    with FileLock(root / "site.lock"):
        if not state.exists():
            try:
                code = build(out)
            except BaseException as e:
                state.write_text(f"fail:{e!r}", encoding="utf-8")
                raise
            state.write_text("ok" if code == 0 else f"fail:{code}", encoding="utf-8")
    status = state.read_text(encoding="utf-8")
    if status != "ok":
        pytest.fail(f"the shared site build failed ({status})", pytrace=False)
    return out


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    """One headless Chromium per worker."""
    from playwright.sync_api import sync_playwright  # noqa: PLC0415 - see above

    with sync_playwright() as p:
        try:
            chromium = p.chromium.launch()
        except Exception as e:
            chromium_missing(e)
        yield chromium
        chromium.close()
