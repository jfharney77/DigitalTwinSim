"""The failure rates and repair times the resiliency model runs on (DCI-130).

Every value here is an **estimate**. No primary source gives a field failure
rate for a 1.6 Tb/s pluggable module, for a laser in an external laser
source, or for a co-packaged optical engine, and NVIDIA publishes no
baseline for its resiliency claim. What was opened while looking
(2026-12-10) is in ``SOURCES_READ``; none of it is a rate for these parts,
and each entry says what it is instead. So the model's results are
conditional on this table, and the value of the model is its structure and
its break-even, not its percentages.

``source`` follows the repo's rule: it says ``estimate`` and gives the
reason for the value. ``unit`` is always present. One FIT is one failure in
10**9 device-hours.
"""

from __future__ import annotations

from typing import NamedTuple


class Estimate(NamedTuple):
    value: float
    unit: str
    source: str
    blurb: str
    estimated: bool = True


HOURS_PER_YEAR = 8_760
FIT_HOURS = 1_000_000_000

ESTIMATES: dict[str, Estimate] = {
    "laser_fit": Estimate(
        value=50, unit="FIT per laser",
        source=(
            "estimate — a round figure for a continuous-wave laser run hot "
            "and hard; the same value is used for a laser in a pluggable "
            "module and in an external laser source, so the laser count "
            "alone decides this term"
        ),
        blurb="Failure rate of one laser, in either build.",
    ),
    "els_fit": Estimate(
        value=50, unit="FIT per laser module",
        source=(
            "estimate — the laser module's own electronics (drivers, "
            "controller, cooler), counted once per module"
        ),
        blurb="Failure rate of an external laser source apart from its lasers.",
    ),
    "module_fit": Estimate(
        value=150, unit="FIT per pluggable module",
        source=(
            "estimate — the DSP, drivers and receivers of a twin-port "
            "module, everything in it but the lasers; the slider runs to "
            "2,000 because this is the rate the claim turns on"
        ),
        blurb="Failure rate of a pluggable module apart from its lasers.",
    ),
    "engine_fit": Estimate(
        value=0, unit="FIT per optical engine",
        source=(
            "not an estimate of the part: no co-packaged engine failure "
            "rate is published, so the default is the claim's best case, "
            "an engine that never fails, and the model solves for the rate "
            "at which the claim stops holding"
        ),
        blurb="Failure rate of one co-packaged optical engine.",
    ),
    "wait_hours": Estimate(
        value=4, unit="h",
        source="estimate — time from a fault to a technician at the rack",
        blurb="Wait for a technician before any faceplate swap.",
    ),
    "swap_hours": Estimate(
        value=0.5, unit="h",
        source=(
            "estimate — NVIDIA's manual allows a laser module's slot to "
            "stand empty for at most 30 minutes; the same half hour is used "
            "for a pluggable swap"
        ),
        blurb="Duration of a faceplate swap, module or laser source.",
    ),
    "osa_dark_hours": Estimate(
        value=72, unit="h",
        source=(
            "estimate — how long six ports stay dark before a switch with "
            "a failed engine is taken out; the twin assumes there is no "
            "faceplate repair, which is its reading of the manual"
        ),
        blurb="Time a failed engine's ports stay dark before the switch is replaced.",
    ),
    "switch_out_hours": Estimate(
        value=2, unit="h",
        source=(
            "estimate — time all 144 ports are down while the switch is "
            "drained, replaced and recabled"
        ),
        blurb="Time the whole switch is out for an engine repair.",
    ),
}

#: What was opened on 2026-12-10 while looking for rates. None is a field
#: failure rate for the parts above. ``is_not`` says why it does not source
#: a value in ``ESTIMATES``.
SOURCES_READ = [
    {
        "label": (
            "NVIDIA Technical Blog, Aug 18, 2025 — Scaling AI Factories "
            "with Co-Packaged Optics for Better Power Efficiency"
        ),
        "url": "https://developer.nvidia.com/blog/scaling-ai-factories-with-co-packaged-optics-for-better-power-efficiency/",  # noqa: E501
        "says": (
            "The claim itself: a 10x improvement in resiliency by reducing "
            "the number of overall optical components that may fail."
        ),
        "is_not": "No baseline, failure rate or method is given.",
    },
    {
        "label": "NVIDIA — Silicon Photonics product page",
        "url": "https://www.nvidia.com/en-us/networking/products/silicon-photonics/",
        "says": (
            "As read on 2026-12-10 the page says 15x higher resiliency "
            "over pluggable transceivers, and separately 10x higher mean "
            "time between incidents."
        ),
        "is_not": "No number, sample or method stands behind either figure.",
    },
    {
        "label": (
            "Avago Technologies, AV02-3650EN, July 9, 2012 — AFCT-5725PZ "
            "reliability data sheet"
        ),
        "url": "https://docs.broadcom.com/doc/AV02-3650EN",
        "says": (
            "A parts-count prediction (Telcordia SR-332 Issue 3) for a "
            "1 Gb/s SFP: 127.4 FIT at 40 °C, of which the laser is 3.2 FIT; "
            "649.5 FIT at 85 °C."
        ),
        "is_not": (
            "A prediction, not field data, for a 2012 module with one "
            "laser and no DSP. It shows the method and the order of "
            "magnitude, and that the electronics, not the laser, carry "
            "most of a module's predicted rate."
        ),
    },
    {
        "label": (
            "Broadcom, Oct 1, 2025 — Broadcom Showcases Industry-Leading "
            "Quality and Reliability of Co-Packaged Optics"
        ),
        "url": "https://www.broadcom.com/company/news/product-releases/63616",
        "says": (
            "One million cumulative 400G-equivalent port device-hours "
            "without a link flap, in Meta's high-temperature lab."
        ),
        "is_not": (
            "A lab test of another vendor's switch that counts link flaps, "
            "not part failures, and gives no rate."
        ),
    },
]
