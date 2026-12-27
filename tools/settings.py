"""Paths and project configuration shared by all build stages."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "inputs"
TRANSLATIONS = ROOT / "translations"
CONFIG = ROOT / "config"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


RELEASE = load(ROOT / "release.json")
EDITIONS = load(CONFIG / "editions.json")
FONT = load(CONFIG / "fonts.json")
SCENES = load(CONFIG / "ui_labels.json")
