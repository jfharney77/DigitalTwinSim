"""The stream as a data bill: hours played against a monthly data cap (TI-073).
Pure.

One hour of a stream at ``r`` bits a second is ``r * 3600 / 8 / 1e9`` GB, so
the twin's 42 Mbit/s 4K stream is 18.9 GB an hour and the 100 hours a month
of a paid membership are 1,890 GB.

The bitrates are the engine's own rungs and are illustrative: NVIDIA
publishes the connection it asks for (45 Mbit/s for 4K at 120 fps), not the
rate it sends. That requirement is shown beside the twin's figure as the
upper one for the mode. The data cap and the other household use are the
reader's own inputs, not a claim about any provider.

No FastAPI, no IO, no clock.
"""

from __future__ import annotations

from .engine import BITRATE_4K, BITRATE_ADAPTED, FPS, FPS_FLOOR, MODE_1080P, MODE_4K, MODE_720P
from .leveling import L
from .models import DataCapResponse, DataCapRung, SourceLink
from .scenarios import BITRATE_FLOOR, NVIDIA_MINIMUM_MBPS

#: Monthly playtime on Performance and Ultimate, and the unused hours that
#: roll over (NVIDIA GeForce NOW FAQ).
ALLOWANCE_HOURS = 100
ROLLOVER_HOURS = 15
#: Defaults of the reader's inputs. The cap is an example, not any provider's.
DEFAULT_CAP_GB = 1200.0
DEFAULT_OTHER_GB = 0.0

#: The connection NVIDIA asks for at 4K and 120 fps, in Mbit/s (system
#: requirements page).
NVIDIA_4K120_MBPS = 45

#: ``(id, label, mode, fps, the twin's bitrate, NVIDIA's connection in Mbit/s)``,
#: best first. NVIDIA's computer list gives no figure for 1080p at 120 fps.
RUNGS = (
    ("4k120", "4K at 120 fps", MODE_4K, FPS, BITRATE_4K, NVIDIA_4K120_MBPS),
    ("1080p120", "1080p at 120 fps (adapted)", MODE_1080P, FPS, BITRATE_ADAPTED, None),
    ("720p60", "720p at 60 fps (floor)", MODE_720P, FPS_FLOOR, BITRATE_FLOOR, NVIDIA_MINIMUM_MBPS),
)

SOURCES = [
    SourceLink(
        label=(
            "NVIDIA — GeForce NOW FAQ (100 hours of monthly playtime on "
            "Performance and Ultimate, up to 15 unused hours roll over)"
        ),
        url="https://www.nvidia.com/en-us/geforce-now/faq/",
    ),
    SourceLink(
        label=(
            "NVIDIA — GeForce NOW system requirements (45 Mbit/s for 4K at "
            "120 fps, 15 Mbit/s for 720p at 60 fps)"
        ),
        url="https://www.nvidia.com/en-us/geforce-now/system-reqs/",
    ),
]

NOTE = L(
    novice=(
        "A stream uses up internet data the whole time you play. If your "
        "internet plan has a monthly limit, count the hours as well as the "
        "picture quality. A smaller picture uses less data, so the same "
        "limit lasts for more hours. The data figures here are this "
        "simulator's estimates. NVIDIA says how fast your connection should "
        "be, not how much data the stream sends, so a real game can use "
        "more or less."
    ),
    standard=(
        "The stream is also a data bill: hours times gigabytes an hour, "
        "against the cap. The buyer chooses a mode and a number of hours. "
        "The bitrates are this twin's estimates; NVIDIA publishes the "
        "connection it asks for, not the rate it sends, and a real "
        "encoder's rate varies with the game."
    ),
    expert=(
        "GB = hours x bitrate x 3600 / 8e9. Bitrates illustrative; a real "
        "encoder is variable-rate."
    ),
)


def gb_per_hour(bitrate_bps: int) -> float:
    return bitrate_bps * 3600 / 8 / 1e9


def month_gb(hours: float, bitrate_bps: int) -> float:
    return hours * bitrate_bps * 3600 / 8 / 1e9


def hours_to_cap(cap_gb: float, other_household_gb: float, bitrate_bps: int) -> float:
    """Hours of play before the month reaches the cap; 0 if the rest of the
    household has already used it."""
    return max(0.0, cap_gb - other_household_gb) / gb_per_hour(bitrate_bps)


def rows(hours: float, cap_gb: float, other_gb: float) -> list[DataCapRung]:
    out = []
    for rung_id, label, mode, fps, bitrate, required in RUNGS:
        month = month_gb(hours, bitrate)
        ceiling = None if required is None else required * 1_000_000
        out.append(
            DataCapRung(
                id=rung_id,
                label=label,
                width=mode[0],
                height=mode[1],
                fps=fps,
                bitrate_mbps=bitrate / 1_000_000,
                gb_per_hour=gb_per_hour(bitrate),
                month_gb=month,
                total_gb=month + other_gb,
                hours_to_cap=hours_to_cap(cap_gb, other_gb, bitrate),
                fits_cap=month + other_gb <= cap_gb,
                required_mbps=required,
                required_gb_per_hour=None if ceiling is None else gb_per_hour(ceiling),
                required_month_gb=None if ceiling is None else month_gb(hours, ceiling),
            )
        )
    return out


def binding_rung(table: list[DataCapRung]) -> str | None:
    """The best rung whose month stays inside the cap: the one the cap holds
    the reader to. ``None`` when even the lowest rung runs over."""
    return next((r.id for r in table if r.fits_cap), None)


def datacap_response(
    hours: float = ALLOWANCE_HOURS,
    cap_gb: float = DEFAULT_CAP_GB,
    other_gb: float = DEFAULT_OTHER_GB,
) -> DataCapResponse:
    table = rows(hours, cap_gb, other_gb)
    return DataCapResponse(
        hours=hours,
        cap_gb=cap_gb,
        other_gb=other_gb,
        allowance_hours=ALLOWANCE_HOURS,
        rollover_hours=ROLLOVER_HOURS,
        rows=table,
        binding=binding_rung(table),
        note=NOTE,
        sources=SOURCES,
    )
