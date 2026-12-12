"""DCI-061: the frontend's scene test quotes the engine's lit fractions.

`frontend/test/scenes.test.ts` checks that MonitorView draws
`round(200 x litFraction)` zones for each content profile. It runs under
node and cannot import `constants.py`, so it carries the four fractions
and the dimming floor as literals. This test fails when they drift.
"""
import re
from pathlib import Path

from app.constants import value as C

TEST_TS = Path(__file__).resolve().parents[2] / "frontend" / "test" / "scenes.test.ts"


def test_scene_test_quotes_the_engine_lit_fractions():
    text = TEST_TS.read_text()
    block = re.search(r"const LIT[^=]*=\s*\{([^}]*)\}", text).group(1)
    quoted = {k: float(v) for k, v in re.findall(r"(\w+):\s*([0-9.]+)", block)}
    assert quoted == {
        "dark": C("lit_dark"), "mixed": C("lit_mixed"),
        "bright": C("lit_bright"), "hdr": C("lit_hdr"),
    }


def test_scene_test_quotes_the_engine_zone_floor():
    text = TEST_TS.read_text()
    floor = float(re.search(r"const ZONE_FLOOR = ([0-9.]+);", text).group(1))
    assert floor == C("zone_floor_fraction")
