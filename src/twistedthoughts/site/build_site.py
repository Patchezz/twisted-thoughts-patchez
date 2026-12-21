"""Build the one-page site into public/ (host-portable: every link is relative).

    uv run tt-build              # build into public/
    uv run tt-build --check      # render and validate only, write nothing

The page: a short intro, one section per mod rendered from `mods/<dir>/README.md`
(stable ids `#walkthrough-mod` and `#cheat-mod`), the downloads and the credits.
"""

import argparse
import posixpath
import re
import shutil
import sys
from pathlib import Path

import jinja2
import markdown
from markdown.extensions.toc import slugify
from markupsafe import Markup

from twistedthoughts.paths import ROOT, SITE
from twistedthoughts.release import common

REQUIRED_IDS = ("top", "downloads", "credits")
HREF = re.compile(r'(href|src)="([^"]*)"')
HEADING = re.compile(r"<(/?)h([1-5])(\s[^>]*)?>")
FIRST_H1 = re.compile(r"<h1[^>]*>.*?</h1>\s*", re.DOTALL)
OK_LINK = re.compile(r"^(#|https?://|static/|mailto:)")


def repo_url() -> str:
    """The repository page, derived from the release URL (`.../releases/tag`)."""
    return common.releases_url().rsplit("/releases", 1)[0]


def render_markdown(text: str, prefix: str) -> str:
    """A mod README as HTML for the page: no own title, headings one level deeper,
    heading ids prefixed with the section id, repo-relative links made absolute."""

    def prefixed(value: str, sep: str) -> str:
        return f"{prefix}{sep}{slugify(value, sep)}"

    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "toc"],
        extension_configs={"toc": {"slugify": prefixed}},
    )
    html = FIRST_H1.sub("", md.convert(text), count=1)
    # deepest first, so h2 -> h3 is not shifted again to h4
    for level in range(4, 1, -1):
        html = re.sub(rf"<(/?)h{level}\b", rf"<\1h{level + 1}", html)
    return html


def absolute_links(html: str, folder: str) -> str:
    """Links relative to the README (`../../CREDITS.md`) point into the repository."""
    base = repo_url() + "/blob/main/"

    def fix(m: re.Match[str]) -> str:
        attr, url = m[1], m[2]
        if attr == "href" and url and not OK_LINK.match(url):
            url = base + posixpath.normpath(posixpath.join(folder, url))
        return f'{attr}="{url}"'

    return HREF.sub(fix, html)


def inline_md(line: str) -> Markup:
    """One credit line (bold, links) as inline HTML."""
    html = markdown.markdown(line)
    return Markup(re.sub(r"^<p>(.*)</p>$", r"\1", html, flags=re.DOTALL))  # noqa: S704


def context() -> dict[str, object]:
    cfg = common.project()
    sections: list[dict[str, str]] = []
    downloads: list[dict[str, str]] = []
    for cid, comp in cfg["components"].items():
        readme = common.mod_dir(cid) / "README.md"
        folder = f"mods/{comp['dir']}"
        html = absolute_links(
            render_markdown(readme.read_text(encoding="utf-8"), comp["anchor"]), folder
        )
        sections.append(
            {
                "anchor": comp["anchor"],
                "title": comp["title"],
                "version": common.version_string(cid),
                "html": html,
            }
        )
        zipname = common.zip_name(cid)
        downloads.append(
            {
                "title": comp["title"],
                "version": common.version_string(cid),
                "description": comp.get("description", ""),
                "file": zipname,
                "file_url": common.asset_url(cid, zipname),
                "tag": common.tag_name(cid),
                "url": common.release_url(cid),
            }
        )
    versions = {common.read_version(c)["game_version"] for c in cfg["components"]}
    return {
        "game": cfg["project"]["game"],
        "game_author": cfg["credits"]["game_author"],
        "thread_url": cfg["credits"]["game_thread_url"],
        "game_version": " / ".join(sorted(versions)),
        "maintainer": cfg["project"]["maintainer"],
        "sections": [{**s, "html": Markup(s["html"])} for s in sections],  # noqa: S704
        "downloads": downloads,
        "combined": {
            "file": common.combined_zip_name(),
            "url": common.combined_url(),
            "contents": " + ".join(f"{c['title']} {c['version']}" for c in downloads),
        },
        "releases_url": common.releases_url(),
        "issues_url": repo_url() + "/issues",
        "credits": [inline_md(line) for line in common.credit_lines()],
    }


def render() -> str:
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(SITE / "templates"),
        autoescape=True,
        undefined=jinja2.StrictUndefined,
    )
    return env.get_template("index.html").render(context())


def problems(html: str) -> list[str]:
    """What is wrong with the page: missing ids, or a link that is not portable."""
    found = [f"missing id {i}" for i in REQUIRED_IDS if f'id="{i}"' not in html]
    found += [
        f"missing id {c['anchor']}"
        for c in common.project()["components"].values()
        if f'id="{c["anchor"]}"' not in html
    ]
    for _attr, url in HREF.findall(html):
        if url and not OK_LINK.match(url):
            found.append(f"link is neither relative to the page nor https: {url}")
    if re.search(r"[A-Za-z]:\\|file:///", html):
        found.append("the page contains a local path")
    return found


def build(out: Path, *, check: bool = False) -> int:
    """Render the page; unless `check`, write it and its static files into `out`."""
    html = render()
    found = problems(html)
    for line in found:
        print("ERROR:", line)
    if found:
        return 1
    if common.placeholder_left():
        print(f"note: credits still hold the placeholder {common.PLACEHOLDER}")
    if check:
        print("site OK (not written)")
        return 0
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE / "static", out / "static")
    (out / "index.html").write_text(html, encoding="utf-8", newline="\n")
    print(
        "wrote",
        (out / "index.html").relative_to(ROOT) if out.is_relative_to(ROOT) else out,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="validate only, write nothing")
    ap.add_argument("--out", type=Path, default=ROOT / "public")
    a = ap.parse_args(argv)
    return build(a.out, check=a.check)


if __name__ == "__main__":
    sys.exit(main())
