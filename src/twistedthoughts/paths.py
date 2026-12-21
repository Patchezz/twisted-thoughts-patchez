"""Locations inside the repository (the tools only run from a checkout)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODS = ROOT / "mods"
SITE = ROOT / "site"
