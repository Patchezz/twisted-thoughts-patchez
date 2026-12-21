"""Would a release ship exactly what the previous one shipped?

A component gets a *fingerprint*: a SHA-256 over everything its zip holds (the
`game/` files and README.txt), with the revision numbers (`0.35-r7`) blanked out.
`tt-release` stores it in the annotated tag; before releasing again it compares: if
nothing but the revision would change there is no new release (a revision that changes
nothing only makes people download the same files again).

A tag without a recorded fingerprint counts as unknown: the next release goes out.
"""

import hashlib
import re
import subprocess
lazy from pathlib import Path

from twistedthoughts.paths import ROOT
from twistedthoughts.release import package

PAYLOAD_LINE = "payload-sha256: "
# "0.35-r7", also inside URLs ("v0.35-r7") and file names
VERSION_RX = re.compile(r"\d+(?:\.\d+)+-r\d+")
TEXT_SUFFIXES = (".md", ".txt", ".rpy", ".json", ".toml")


def normalize(name: str, data: bytes) -> bytes:
    """`data` as it counts for the comparison: text with LF line ends, no revisions."""
    if name.lower().endswith(TEXT_SUFFIXES):
        text = data.decode("utf-8", errors="replace").replace("\r\n", "\n")
        return VERSION_RX.sub("@VERSION@", text).encode("utf-8")
    return data


def fingerprint(files: dict[str, bytes]) -> str:
    """SHA-256 over the file names and normalised contents (order-independent)."""
    h = hashlib.sha256()
    for name in sorted(files):
        body = normalize(name, files[name])
        h.update(len(name.encode()).to_bytes(4, "big") + name.encode())
        h.update(len(body).to_bytes(8, "big") + body)
    return h.hexdigest()


def read_all(files: dict[str, Path | bytes]) -> dict[str, bytes]:
    return {n: v if isinstance(v, bytes) else v.read_bytes() for n, v in files.items()}


def git(*args: str, cwd: Path = ROOT) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=False)
    return (
        done.stdout.decode("utf-8", errors="replace").strip()
        if not done.returncode
        else ""
    )


def current(component: str) -> str:
    """Fingerprint of the component as the working tree would release it."""
    return fingerprint(read_all(package.mod_files(component)))


def previous(component: str, *, cwd: Path = ROOT) -> tuple[str, str | None] | None:
    """(tag, fingerprint or None if unknown) of the component's latest release, or None
    if it was never released."""
    tags = git("tag", "--list", f"{component}/v*", "--sort=-version:refname", cwd=cwd)
    if not tags:
        return None
    tag = tags.splitlines()[0]
    message = git("tag", "--list", tag, "--format=%(contents)", cwd=cwd)
    for line in message.splitlines():
        if line.startswith(PAYLOAD_LINE):
            return tag, line[len(PAYLOAD_LINE) :].strip()
    return tag, None


def tag_message(title: str, version: str, fp: str | None) -> str:
    head = f"{title} {version}"
    return f"{head}\n\n{PAYLOAD_LINE}{fp}\n" if fp else head
