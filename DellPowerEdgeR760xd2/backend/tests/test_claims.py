"""The ordering sentences of the map, the tour and the use cases, checked on
the trace (DCI-100).

A region's "temperature" here is the hottest disk of that row (front,
middle, rear) or the processor case, read from the step that carries it and
measured from that part's own limit (the 60 °C disk maximum, the 86 °C
processor target), because the controller follows the part nearest its limit,
not the hottest in °C. All four drive rows of the default build share the
60 °C limit, so the drive orderings are the same in °C. The part the fans
follow is the trace's ``sets_fans``. The engine runs one build
per text, so each text is checked through a stand-in carrying it under
``scenario/<id>``, with the step number as the clock.
"""

from __future__ import annotations

from types import SimpleNamespace

from app.anatomy import AIRFLOW_INTRO, ANATOMY
from app.engine import CPU_TARGET_C, HDD_LIMIT_C, simulate
from app.leveling import registry
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE
from app.usecases import BUILDS, USE_CASES
from twinkit.testing import Claim, assert_claims

DRIVES = ("drives-front", "drives-mid", "drives-rear")
PARTS = (*DRIVES, "cpu1")
SETTER_REGION = {"front-disk": "drives-front", "middle-disk": "drives-mid", "rear-disk": "drives-rear", "cpu": "cpu1"}
STEPS = {s.id: s for s in TOUR_RESPONSE.tour.steps}
CASES = {u.id: u for u in USE_CASES}


def temps(state) -> dict[str, float]:
    def above(v, limit):
        return None if v is None else v - limit
    return {"drives-front": above(state.front_disk_c, HDD_LIMIT_C),
            "drives-mid": above(state.middle_disk_c, HDD_LIMIT_C),
            "drives-rear": above(state.rear_disk_c, HDD_LIMIT_C),
            "cpu1": above(state.cpu_case_c, CPU_TARGET_C)}


def fan_setter(state):
    return SETTER_REGION.get(state.sets_fans)


DEFAULT = BUILDS["full-of-disks"]
STAND_INS = [
    SimpleNamespace(id="default", scenario=DEFAULT, narration=[AIRFLOW_INTRO]),
    SimpleNamespace(id="tour-front", scenario=DEFAULT, narration=[STEPS["the-front-row"].script]),
    SimpleNamespace(id="tour-signature", scenario=DEFAULT, narration=[STEPS[SIGNATURE_STEP_ID].title]),
    SimpleNamespace(id="full-of-disks", scenario=DEFAULT,
                    narration=[CASES["full-of-disks"].summary, *CASES["full-of-disks"].narrative]),
]

SETTLED = (6, 7)
CLAIMS = (
    Claim(kind="coolest", subject="drives-front", among=DRIVES, scenario="default", window=(5, 7),
          text_ref="drives-front", quote="These disks get the coolest air in the box"),
    Claim(kind="coolest", subject="drives-front", among=DRIVES, scenario="tour-front", window=(5, 7),
          text_ref="scenario/tour-front", quote="These disks get the coolest air in the box"),
    Claim(kind="hottest", subject="drives-rear", among=DRIVES, scenario="default", window=(5, 7),
          text_ref="drives-rear", quote="They sit in the hottest air in the server"),
    Claim(kind="sets_fans", subject="drives-rear", among=PARTS, scenario="default", window=SETTLED,
          text_ref="scenario/default", quote="a rear disk sets the fans"),
    Claim(kind="sets_fans", subject="drives-rear", among=PARTS, scenario="tour-signature", window=SETTLED,
          text_ref="scenario/tour-signature", quote="A disk sets the fans"),
    Claim(kind="sets_fans", subject="drives-rear", among=PARTS, scenario="full-of-disks", window=SETTLED,
          text_ref="scenario/full-of-disks", quote="it is a rear disk, not a processor, that sets the fans"),
    Claim(kind="sets_fans", subject="drives-rear", among=PARTS, scenario="full-of-disks", window=SETTLED,
          text_ref="scenario/full-of-disks", quote="rear disk sets the fans"),
    Claim(kind="sets_fans", subject="drives-rear", among=PARTS, scenario="full-of-disks", window=SETTLED,
          text_ref="scenario/full-of-disks", quote="so a disk sets the fan speed"),
)


def check(claims) -> None:
    assert_claims(ANATOMY, STAND_INS, simulate, claims=claims, registry=registry(),
                  temps=temps, fan_setter=fan_setter, clock=lambda s: s.step)


def test_the_ordering_sentences_hold_on_the_trace():
    check(CLAIMS)


def test_a_wrong_part_is_caught():
    wrong = Claim(kind="sets_fans", subject="cpu1", among=PARTS, scenario="default", window=SETTLED,
                  text_ref="scenario/default", quote="a rear disk sets the fans")
    try:
        check([wrong])
    except AssertionError:
        return
    raise AssertionError("a claim naming the processor passed")
