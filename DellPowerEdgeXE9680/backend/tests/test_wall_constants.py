"""DCI-376: the chassis wall ChassisView draws reads two rates and a set of
boxes that the engine and the anatomy own. This keeps the frontend's copies
honest: the constants in ``frontend/src/wallGeometry.ts`` must equal the
engine's, and the fixture its unit tests run on must be today's anatomy and
trace."""

from __future__ import annotations

import json
import pathlib
import re

from app import engine
from app.anatomy import ANATOMY
from app.engine import simulate

FRONTEND = pathlib.Path(__file__).resolve().parents[2] / "frontend"
HELPER = (FRONTEND / "src" / "wallGeometry.ts").read_text()
FIXTURE = FRONTEND / "test" / "fixtures" / "wall.json"


def _const(name: str) -> float:
    m = re.search(rf"export const {name} = ([0-9.]+);", HELPER)
    assert m, name
    return float(m.group(1))


def expected_fixture() -> dict:
    return {
        "regions": [
            {"id": r.id, "label": r.label, "x": r.x, "y": r.y, "w": r.w, "h": r.h} for r in ANATOMY.regions
        ],
        "trace": [
            {"phase": s.phase, "gpusInDomain": s.gpus_in_domain, "nicsUp": s.nics_up}
            for s in simulate()
        ],
    }


def test_the_frontend_rates_are_the_engines():
    assert _const("NVLINK_GB_S_BIDIR") == engine.NVLINK_GBPS_BIDIR
    assert _const("NIC_GBIT_S") == engine.NIC_GBITS


def test_the_wall_is_nine_to_one_from_the_engines_own_figures():
    """900 GB/s both ways inside; 400 Gb/s one way is 50 GB/s, 100 both ways."""
    out_both_ways = 2 * engine.NIC_GBITS / 8
    assert out_both_ways == 100
    assert engine.NVLINK_GBPS_BIDIR / out_both_ways == 9
    assert len(engine.GPUS) * engine.NVLINK_GBPS_BIDIR == 7200
    assert len(engine.GPUS) * out_both_ways == 800


def test_the_frontend_fixture_is_todays_anatomy_and_trace():
    """Regenerate with:
    .venv/bin/python -c "import json,tests.test_wall_constants as t; \
t.FIXTURE.write_text(json.dumps(t.expected_fixture(), indent=1) + '\\n')"
    """
    assert json.loads(FIXTURE.read_text()) == expected_fixture()
