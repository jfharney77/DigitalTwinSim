"""What the six supplies can carry (TI-122). Pure arithmetic.

Sources, read 2026-12-12 (see ``sources.json``):

* Dell's XE9680 Technical Guide, Rev. A07 (a third-party mirror of the PDF):
  six 2,800 W or 3,200 W Titanium supplies, 3,200 W in the US and Canada only;
  policies "Not Redundant (5+1)", which keeps full performance, and "PSU
  Redundant (3+3)", which throttles when more than one supply is down.
* Dell's XE9680 Installation and Service Manual: in the PSU-redundant policy,
  two or more failed supplies trigger the GPU power brake, a clock throttle.

The load figure is the twin's own illustrative trace watts, not a measurement.
The per-GPU cap is this module's arithmetic, not a Dell setting.
"""

from __future__ import annotations

from .engine import GPUS, simulate
from .leveling import L
from .models import PsuResponse, PsuRow

#: Supply rating, watts (200-240 V AC or 240 V DC).
PSU_WATTS = 2800
#: The larger option Dell lists, watts (US and Canada only).
PSU_WATTS_LARGE = 3200
PSU_COUNT = 6
#: Supplies on one feed when the six are split across two.
PSUS_PER_FEED = PSU_COUNT // 2
#: The rows of the table: supplies still live.
LIVE_ROWS = (6, 5, 4, 3)
#: Upper power of one H100 SXM GPU, watts (NVIDIA's H100 page).
GPU_MAX_WATTS = 700
#: Dell's integration article's approximate maximum for the H100 build, watts.
DELL_H100_MAX_WATTS = 11500


def psu_ledger(live: int, watts_each: float, load: float) -> dict:
    """Usable watts from ``live`` supplies, and what is left after ``load``.
    A load exactly equal to the rating counts as carried."""
    usable = live * watts_each
    return {"usable": usable, "headroom": usable - load, "sufficient": usable >= load}


def full_load_watts() -> int:
    """The twin's own figure: the last step of the power-on trace."""
    return simulate()[-1].power_watts


def non_gpu_watts() -> int:
    """Estimate: the full load less eight GPUs at their upper power."""
    return full_load_watts() - len(GPUS) * GPU_MAX_WATTS


def reduced_gpu_cap_watts(live: int = PSUS_PER_FEED, watts_each: int = PSU_WATTS) -> float:
    """Watts left for each GPU if the rest of the server keeps drawing its share."""
    return (live * watts_each - non_gpu_watts()) / len(GPUS)


def _note() -> str:
    load = full_load_watts()
    half = psu_ledger(PSUS_PER_FEED, PSU_WATTS, load)
    four = psu_ledger(4, PSU_WATTS, load)
    short = f"{-half['headroom']:,}"
    usable = f"{half['usable']:,}"
    spare = f"{four['headroom']:,}"
    large = f"{PSUS_PER_FEED * PSU_WATTS_LARGE:,}"
    cap = f"{reduced_gpu_cap_watts():.0f}"
    rest = f"{non_gpu_watts():,}"
    return L(
        standard=(
            f"Three supplies give {usable} W, {short} W short of the twin's "
            f"illustrative {load:,} W, so losing a whole feed is not free. Dell "
            "offers 5+1, which keeps full performance with one spare, and a 3+3 "
            "mode with reduced performance: it applies a GPU power brake once "
            "two or more supplies fail, even where four could carry the load on "
            f"paper (here by only {spare} W). Dell puts the H100 build's maximum "
            f"near {DELL_H100_MAX_WATTS:,} W, more than four supplies give. To "
            f"fit on three, with the other {rest} W unchanged (an estimate), "
            f"each GPU would have {cap} W of its {GPU_MAX_WATTS}. Three of the "
            f"{PSU_WATTS_LARGE:,} W option give {large} W, still short."
        ),
        novice=(
            "A data hall usually feeds a server from two separate power lines, "
            "three supplies on each. If one line goes dead, the three supplies "
            f"left can give {usable} watts. The server is shown drawing {load:,} "
            "watts, an example figure and not a measurement, so it is "
            f"{short} watts short and has to slow down. Dell offers two "
            "settings. One, called 5+1, keeps one supply spare at full speed. "
            "The other, called 3+3, runs at reduced speed: it slows the "
            "graphics chips sharply once two or more supplies have failed. "
            "That happens even with four left, which on paper would be just "
            f"enough, by {spare} watts. Dell's own figure for the largest draw "
            f"of this server with H100 chips is about {DELL_H100_MAX_WATTS:,} "
            "watts, and four supplies do not reach that. To run on three, with "
            f"everything else still drawing {rest} watts (an estimate), each "
            f"graphics chip would get {cap} watts instead of up to "
            f"{GPU_MAX_WATTS}. Bigger {PSU_WATTS_LARGE:,}-watt supplies give "
            f"{large} watts from three, which is still not enough."
        ),
        expert=(
            f"3 × {PSU_WATTS:,} = {usable} W against {load:,} W (illustrative): "
            f"short {short}. 5+1 is full performance; 3+3 is reduced (GPU power "
            "brake at two or more PSUs down). Four cover the twin's figure by "
            f"{spare} W, not Dell's ~{DELL_H100_MAX_WATTS:,} W H100 maximum. "
            f"Three-supply budget: {cap} W/GPU with {rest} W non-GPU (estimate). "
            f"3 × {PSU_WATTS_LARGE:,} = {large} W."
        ),
    )


def psu_table() -> PsuResponse:
    """``GET /api/psu``: capacity by live supply count, and the note."""
    load = full_load_watts()
    return PsuResponse(
        watts_each=PSU_WATTS,
        rows=[
            PsuRow(
                live=n,
                usable_watts=psu_ledger(n, PSU_WATTS, load)["usable"],
                feed_lost=n == PSUS_PER_FEED,
            )
            for n in LIVE_ROWS
        ],
        full_load_watts=load,
        non_gpu_watts_estimate=non_gpu_watts(),
        reduced_gpu_cap_watts=round(reduced_gpu_cap_watts()),
        note=_note(),
    )

# Sources read for the facts above (listed in sources.json):
# https://www.dokmeha.com/wp-content/uploads/2025/02/poweredge-xe9680-technical-guide_Dokmeha.pdf
# https://www.dell.com/support/manuals/en-ca/poweredge-xe9680/xe9680_ism_pub/psu-specifications?guid=guid-276c1120-86cd-46f1-94ac-30187636b996&lang=en-us
# https://www.dell.com/en-us/infohub/articles/poweredge-xe9680-rack-integration
