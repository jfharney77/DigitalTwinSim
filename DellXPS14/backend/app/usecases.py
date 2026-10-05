"""Use-case build sheets for the XPS 14 (2026) twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Hours and watts in the outcomes are the twin's
illustrative arithmetic unless they are labelled as Dell's claim or a
reviewer's measurement."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="all-day-away-from-the-desk",
        title="Two working days away from a socket",
        summary=(
            "A consultant who reads, writes and travels: nearly every hour "
            "is island work, so the cheaper chip and the LCD buy the most "
            "runtime."
        ),
        narrative=[
            (
                "This reader's day is documents, mail, a browser and a film "
                "on the train home. None of it outgrows the low-power "
                "island, so the P-cores spend the day power-gated whichever "
                "chip is fitted, and the choice of processor barely moves "
                "the battery. What moves it is everything around the "
                "processor: at light load the panel and the rest of the "
                "platform outdraw the SoC, so the FHD+ LCD with variable "
                "refresh is the battery decision here, not the CPU."
            ),
            (
                "The arithmetic is the whole plan. At the twin's idle draw "
                "of about 3.2 W the 70 Wh pack lasts about 22 hours; Dell's "
                "own claim for this configuration class is up to 27 hours "
                "of Netflix streaming. Reviewers measured anything from "
                "about 16.75 hours of browsing (Notebookcheck, 358H) to 43 "
                "hours with the 1 Hz refresh mode at 150 nits (Hardware "
                "Canucks, via TweakTown), which shows how much the "
                "conditions matter."
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="cu7-355", qty=1,
                        rationale="The chip Dell's battery claims were measured on; the same island as the 358H without the E-cores this day never uses."),
            UseCaseItem(category_id="display", option_id="fhd-lcd", qty=1,
                        rationale="At light load the panel is the largest consumer; 1 Hz variable refresh is the cheapest way to show a static page."),
            UseCaseItem(category_id="memory", option_id="lp5x-16", qty=1,
                        rationale="Enough for documents and a browser, and the least DRAM to keep in self-refresh overnight."),
            UseCaseItem(category_id="battery", option_id="pack-70wh", qty=1,
                        rationale="The fixed budget: 70 Wh divided by a few watts is the runtime."),
            UseCaseItem(category_id="power-management", option_id="power-modes", qty=1,
                        rationale="Best power efficiency keeps more of the day on the island."),
            UseCaseItem(category_id="power-management", option_id="modern-standby", qty=1,
                        rationale="Lid shut between meetings costs a fraction of a watt, not a reboot."),
        ],
        outcomes=[
            Stat(label="Dell's claim", value="Up to 27 h Netflix streaming (355, 2K LCD, 250 nits)"),
            Stat(label="Twin's idle draw", value="~3.2 W → ~22 h on 70 Wh (illustrative)"),
            Stat(label="P-cores awake on a light day", value="Boot only"),
        ],
    ),
    UseCase(
        id="developer-builds-on-battery",
        title="A developer whose day is bursts",
        summary=(
            "Editing is island work; the build is not. The 358H's E-cores "
            "finish bursts sooner, and the sooner the big cores sleep, the "
            "longer the pack lasts."
        ),
        narrative=[
            (
                "A developer's day alternates between long stretches of "
                "reading and typing, which the island carries, and builds, "
                "which wake every cluster. In the twin one compile burst of "
                "just over three minutes takes more out of the pack than "
                "the half hour of idle before it: at PL2 the system draws "
                "about 45 W, and the runtime figure falls below an hour and "
                "a half while it lasts."
            ),
            (
                "That turns the usual reasoning around. A faster chip is "
                "not a battery cost here, because the energy of a build is "
                "power multiplied by time, and the X7 358H's eight E-cores "
                "shorten the time. The habit that matters more is letting "
                "the machine return to the island: a build left watching "
                "files in the background can keep a big core awake all "
                "afternoon."
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="cx7-358h", qty=1,
                        rationale="Eight E-cores shorten every build, and a shorter burst is a cheaper burst."),
            UseCaseItem(category_id="memory", option_id="lp5x-32", qty=1,
                        rationale="Room for the toolchain and a container or two, at 9600 MT/s."),
            UseCaseItem(category_id="storage", option_id="ssd-4tb", qty=1,
                        rationale="Source trees, caches and images; fast reads keep the burst short."),
            UseCaseItem(category_id="thermals", option_id="active-cooling", qty=1,
                        rationale="The fans are what let PL2 hold for its window before PL1 takes over."),
            UseCaseItem(category_id="power-management", option_id="thread-director", qty=1,
                        rationale="Editing lands on the island; only the build escalates to the P-cores."),
            UseCaseItem(category_id="ports-charging", option_id="tb4-usbc", qty=1,
                        rationale="A dock at the desk; the battery for everywhere else."),
        ],
        outcomes=[
            Stat(label="PL2 burst draw", value="~45.5 W system (illustrative)"),
            Stat(label="One minute of burst", value="≈ 14 minutes of idle, in Wh"),
            Stat(label="Processor ratings", value="25 W base · 80 W max turbo (Intel)"),
        ],
    ),
    UseCase(
        id="calls-all-day",
        title="Back-to-back video calls",
        summary=(
            "A hybrid worker in calls most of the day. The call runs on "
            "fixed-function engines, the NPU and the island, so it never "
            "needs a big core."
        ),
        narrative=[
            (
                "A video call feels heavy, but almost none of it is general-"
                "purpose computing. The image signal processor cleans up "
                "the webcam feed, the media engine encodes and decodes the "
                "video, and NPU 5 runs background blur and noise "
                "suppression. The four LP E-cores coordinate. In the twin "
                "the package stays under 3 W through a 45-minute call and "
                "the P-cores never wake."
            ),
            (
                "The system draw roughly doubles against idle, to about "
                "6.4 W in the twin, mostly because the camera, the Wi-Fi "
                "and the panel are all working. That is still about ten "
                "hours of calls from a full pack at this rate, "
                "illustratively. The tandem OLED is a fair choice for this "
                "reader: call windows are mostly faces and dark UI, which "
                "an OLED lights cheaply."
            ),
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="cu7-355", qty=1,
                        rationale="The island and the NPU are identical across SKUs; calls do not need the E-cores."),
            UseCaseItem(category_id="npu", option_id="npu5", qty=1,
                        rationale="Camera and audio effects at NPU energy, not CPU energy."),
            UseCaseItem(category_id="display", option_id="oled-28k", qty=1,
                        rationale="Dark UI and faces are cheap on OLED; the tandem stack holds brightness for a bright room."),
            UseCaseItem(category_id="memory", option_id="lp5x-16", qty=1,
                        rationale="Calls and office apps fit comfortably."),
            UseCaseItem(category_id="battery", option_id="pack-70wh", qty=1,
                        rationale="About ten hours of calls at the twin's call draw."),
        ],
        outcomes=[
            Stat(label="Package power in a call", value="~2.8 W, under the twin's 5 W light ceiling"),
            Stat(label="System power in a call", value="~6.4 W → ~10 h (illustrative)"),
            Stat(label="P-cores awake during the call", value="0"),
        ],
    ),
]
