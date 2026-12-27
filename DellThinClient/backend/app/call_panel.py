"""The call scenarios' list and side-by-side table (TI-024). Pure data.

The table's figures are read from the two ``call`` steps of the engine's
traces; the endpoint budget is :mod:`app.thermal`'s, for one of its three
guessed boxes.
"""

from __future__ import annotations

from functools import lru_cache

from twinkit.thermal import passive as P

from . import thermal
from .calls import CAMERA_RAW_MBPS, DISPLAY_VIDEO_MBPS, NOT_OFFLOADED, OFFLOADED
from .engine import DEFAULT_SCENARIO, simulate
from .leveling import L
from .models import CallRow, CallTable, ScenarioInfo

SCENARIOS = [
    ScenarioInfo(
        id=DEFAULT_SCENARIO,
        name="The recorded session",
        summary=L(
            standard="Typing, a save, a link drop and a power cut. No call.",
            novice="A normal stretch of work: typing, saving, the network failing and the power going. No video call.",
            expert="Default trace: no call.",
        ),
    ),
    ScenarioInfo(
        id=OFFLOADED,
        name="A video call, offloaded",
        summary=L(
            standard=(
                "A call plugin on the thin client encodes and decodes the meeting and sends it "
                "straight to the meeting service."
            ),
            novice=(
                "A video meeting where the small box on the desk does the camera work itself, "
                "with the help of an extra program."
            ),
            expert="Endpoint media offload; media bypasses the datacentre.",
        ),
    ),
    ScenarioInfo(
        id=NOT_OFFLOADED,
        name="A video call, not offloaded",
        summary=L(
            standard=(
                "With no call plugin, the camera is compressed for the trip and the meeting is "
                "processed in the virtual desktop."
            ),
            novice=(
                "The same video meeting without the extra program, so a computer in the "
                "datacentre has to do the camera work."
            ),
            expert="Unoptimised fallback: server-side rendering, hairpin via the datacentre.",
        ),
    ),
]

INTRO_TITLE = "A video call: the one job the desk has to share"

INTRO = L(
    standard=(
        "The same session up to the moment the desktop appears, then a video meeting. A camera "
        "breaks the rule that pixels come down and keystrokes go up, because uncompressed it is "
        "about 442 Mbit/s. Play both versions and watch where the media goes, what crosses the "
        "link and which side does the work. Apart from the camera arithmetic and Microsoft's "
        "1.5 Mbit/s call rate, the figures are estimates."
    ),
    novice=(
        "You sign in as before, then join a video meeting. A camera produces far too much to "
        "send as it is, so something has to squeeze it first. Play the two versions and see "
        "whether the small box or the datacentre does the work. Most of the numbers are guesses "
        "that show which way things move."
    ),
    expert=(
        "Shared steps to connect, then a call: offloaded or server-side. Raw 442 Mbit/s and 1.5 "
        "Mbit/s (Microsoft) aside, estimates."
    ),
)

NOTE = L(
    standard=(
        "The 1.5 Mbit/s of call video is Microsoft's recommended one-to-one rate. The display "
        "protocol's rate for moving video, the camera's rate on the redirected path and every "
        "processor figure are estimates; no vendor table was read for them. The not-offloaded "
        "link carries more only while carrying video over the display protocol costs more than "
        "about 1.8 Mbit/s. The watts are the fanless box's sustained touch limit for one of "
        "three guessed boxes; processor per cent is not converted into watts."
    ),
    novice=(
        "Only two numbers here come from outside: the camera arithmetic and the rate a meeting "
        "company recommends for video. The rest are sensible guesses, there to show which way "
        "each thing moves, not how much."
    ),
    expert=(
        "1.5 Mbit/s: Microsoft. Display-video rate, redirected camera rate, CPU and cores: "
        "estimates. Link ordering holds while display video exceeds ~1.8 Mbit/s."
    ),
)


@lru_cache(maxsize=1)
def table() -> CallTable:
    rows = []
    for scenario, name in ((OFFLOADED, "Offloaded"), (NOT_OFFLOADED, "Not offloaded")):
        call = next(s for s in simulate(scenario) if s.phase == "call")
        rows.append(
            CallRow(
                id=scenario,
                name=name,
                link_mbps=call.link_mbps,
                desktop_cpu_cores=call.desktop_cpu_cores,
                endpoint_cpu_pct=call.endpoint_cpu_pct,
            )
        )
    box = thermal.box("aluminium", "flat")
    budget = P.max_power(box, 25.0, thermal.TOUCH_LIMIT_C)
    return CallTable(
        camera_raw_mbps=round(CAMERA_RAW_MBPS, 1),
        display_video_mbps=DISPLAY_VIDEO_MBPS,
        base_power_w=thermal.BASE_POWER_W,
        sustained_budget_w=round(budget, 2),
        budget_box="aluminium top, flat on a desk, 25 °C room",
        rows=rows,
        note=NOTE,
    )
