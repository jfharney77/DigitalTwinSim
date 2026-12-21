"""The shape of a device sheet: one product's figures, each with where it
came from, the notes that say what is not known, and the arithmetic shown
beside the simulator's own numbers.

Pure (AST-checked like the engine). A product module (``d16p.py``,
``pmp14.py``, ``pv14.py``) builds one ``Sheet``; ``devices.py`` is the
registry ``GET /api/devices`` serves. Adding a product is a module and one
row there.
"""

from __future__ import annotations

from typing import NamedTuple


class Fact(NamedTuple):
    value: float | str
    unit: str
    source: str
    estimated: bool


class Sheet(NamedTuple):
    id: str
    name: str
    model: str
    lesson: str
    preset_ids: tuple[str, ...]
    scenario_id: str
    facts: dict[str, Fact]
    # What the pages read do not say, in so many words.
    not_published: list[str]
    notes: list[str]
    # Worked arithmetic, already plain data (rows of numbers and labels).
    tables: dict[str, object]


def camel(key: str) -> str:
    head, *rest = key.split("_")
    return head + "".join(w.title() for w in rest)


_UNIT_WORDS = {"w", "wh", "kg", "mm", "usd", "gbp", "nits"}
_UPPER = {"cpu": "CPU", "gpu": "GPU", "uk": "UK", "us": "US", "oled": "OLED",
          "rtx1000": "RTX PRO 1000", "rtx2000": "RTX PRO 2000", "rtx": "RTX PRO"}


def label(key: str) -> str:
    """A fact's key as a row label: ``cpu_base_w`` reads "CPU base"."""
    words = key.split("_")
    if len(words) > 1 and words[-1] in _UNIT_WORDS:
        words = words[:-1]
    text = " ".join(_UPPER.get(w, w) for w in words)
    return text[0].upper() + text[1:]


def as_payload(sheet: Sheet) -> dict[str, object]:
    return {
        "id": sheet.id,
        "name": sheet.name,
        "model": sheet.model,
        "lesson": sheet.lesson,
        "presetIds": list(sheet.preset_ids),
        "scenarioId": sheet.scenario_id,
        "facts": {camel(k): f._asdict() | {"label": label(k)} for k, f in sheet.facts.items()},
        "notPublished": sheet.not_published,
        "notes": sheet.notes,
        "tables": sheet.tables,
    }
