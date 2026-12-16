"""The fan what-if panel's data (DCI-244): the estimate's constants, the cap
that fits one grid at each inlet temperature, and the caveats. The sliders
recompute the closed form in ``frontend/src/fanEstimate.ts``; its unit test
and ``tests/test_airflow.py`` pin the same rows."""

from __future__ import annotations

from . import airflow
from .engine import DW_CAP_WATTS, DW_CARDS, FAILED_PSU, LINE_LOW, SW_CAP_WATTS, SW_CARDS, budget
from .leveling import L
from .models import FanModel

INLETS_C = range(20, 36)

#: One grid's worth after PSU 3 has failed at 208 V: the walk's hardest moment.
_GUARANTEED = budget("dw", DW_CARDS, LINE_LOW, (FAILED_PSU,)).gpu_zone_guaranteed_watts

FAN_MODEL = FanModel(
    full_fan_watts=airflow.FULL_FAN_WATTS,
    other_watts=airflow.OTHER_WATTS,
    cal_watts=airflow.CAL_WATTS,
    cal_inlet_c=airflow.CAL_INLET_C,
    air_limit_c=airflow.AIR_LIMIT_C,
    min_airflow=airflow.MIN_AIRFLOW,
    guaranteed_watts=_GUARANTEED,
    wide_cards=DW_CARDS,
    wide_cap_watts=DW_CAP_WATTS,
    narrow_cards=SW_CARDS,
    narrow_cap_watts=SW_CAP_WATTS,
    caps_from_inlet_c=INLETS_C.start,
    caps=[int(airflow.card_cap_watts(_GUARANTEED, t)) for t in INLETS_C],
    intro=L(
        novice=(
            "The budget above charges the fans the same power whichever cards are "
            "fitted, because Dell gives only one figure. Real fans slow down when "
            "there is less heat to move, and a fan at half speed needs only about "
            "an eighth of the power. This panel estimates what that is worth at "
            "the hardest moment of the walk: the lower voltage, one supply already "
            "failed, and then a whole power feed lost."
        ),
        standard=(
            "Estimate from the fan cube law; Dell publishes one fan figure, and the "
            "budget walk keeps it. Airflow follows the heat to carry, and fan power "
            "follows the cube of airflow. The case shown is 208 V with PSU 3 "
            "failed, and then a whole grid lost."
        ),
        expert=(
            "Fan cube-law estimate beside Dell's single nameplate figure. 208 V, "
            "PSU 3 down, then lose a grid."
        ),
    ),
    reading=L(
        novice=(
            "Cooling the room does not save the eight 600 W cards. The cards, the "
            "board and the network cards add up to 6,000 W, and one feed delivers "
            "5,800 W, so the server would be short even if its fans used nothing. "
            "Limiting each card's power does work, because it cuts the cards' own "
            "power and the fans' power together."
        ),
        standard=(
            "A cooler room never rescues eight 600 W cards: cards, baseboard and "
            "network cards come to 6,000 W before any fan turns, and one grid "
            "delivers 5,800 W. A per-card power cap does, because it cuts the card "
            "watts and the fan watts together."
        ),
        expert=(
            "No inlet temperature rescues 8 x 600 W: 6,000 W without fans against "
            "5,800 W. A card cap does."
        ),
    ),
    caveat=L(
        novice=(
            "Two inputs are assumptions: air may leave the cards at up to 70 °C, "
            "and the fans never run below 30% speed. The model was also set up so "
            "that eight 600 W cards at 30 °C need the fans at full speed. That "
            "means it cannot explain Dell's 30 °C limit for the H200 NVL; the "
            "limit was put in by hand. Dell allows 35 °C with eight Gaudi 3 cards "
            "at the same 600 W, so do not use this estimate for those."
        ),
        standard=(
            "Assumed: air leaves the cards at up to 70 °C and the fans never run "
            "below 30% airflow. The model is calibrated to need full fans for eight "
            "600 W cards at 30 °C, so it does not predict Dell's 30 °C limit for "
            "the H200 NVL. Dell allows 35 °C with eight 600 W Gaudi 3 cards, which "
            "this calibration does not cover. With 60 or 80 °C in place of 70, the "
            "conclusions hold."
        ),
        expert=(
            "Assumed: 70 °C exhaust limit, 30% airflow floor. Calibrated to k = 1 at "
            "4,800 W and 30 °C (H200 NVL), so that limit is an input. Not valid for "
            "Gaudi 3 (600 W, 35 °C). Conclusions hold for 60 to 80 °C."
        ),
    ),
)
