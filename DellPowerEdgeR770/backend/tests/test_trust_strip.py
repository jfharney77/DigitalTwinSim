"""DCI-256: the fixture behind the frontend's trust-gate strip is the served trace."""

import json
import pathlib

from app.engine import simulate

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "poweron.json"
FIELDS = (
    "elapsedSeconds", "scmWatts", "hostWatts", "peripheralWatts",
    "firmwareVerified", "modulesIdentified",
)


def strip_fields() -> list[dict]:
    rows = [s.model_dump(by_alias=True) for s in simulate()]
    return [{k: r[k] for k in FIELDS} for r in rows]


def test_the_frontend_fixture_is_the_served_trace():
    """frontend/test/trustStrip.test.ts checks the strip against this file."""
    assert json.loads(FIXTURE.read_text()) == strip_fields()
