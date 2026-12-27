"""The three traces ``GET /api/licence`` serves, as scenario records.

The default is the story on sourced clocks and prices. ``with-liquid`` prices
Dell's liquid cooling into every part over the default heat sink's 240 W.
``cube-root`` is the catalog item's estimate, kept so its table can be read
beside the sourced one. Prose only; the numbers are engine.py's. Pure.
"""

from __future__ import annotations

from .engine import CPU_BY_ID, ESTIMATE_ID, LIQUID_ID, STORY_ID, TRACES, crossovers, per_core_rate
from .leveling import L
from .menu import AMD_SERIES_URL, LIQUID_COOLING_USD, PRODUCT_URL
from .models import ContrastLink, ScenarioInfo, SourceLink

_DELL = SourceLink(label="Dell US product page: PowerEdge R7715 Rack Server (configurator), read 2026-12-19", url=PRODUCT_URL)
_AMD = SourceLink(label="AMD EPYC 9005 series: each processor's product page, read 2026-12-19", url=AMD_SERIES_URL)


def _cross(scenario: str) -> str:
    return ", ".join(f"${c.licence_per_core_year:,.2f}" for c in crossovers(TRACES[scenario][0]))


def _last(scenario: str) -> float:
    """The licence above which the 16-core 9175F wins."""
    return crossovers(TRACES[scenario][0])[-1].licence_per_core_year


def _edge(scenario: str) -> str:
    """How much more per core the 9175F gets than the 9575F under a scenario's rate model."""
    a = TRACES[scenario][0]
    few, f64 = CPU_BY_ID["9175f"], CPU_BY_ID["9575f"]
    return f"{100.0 * (per_core_rate(few, a) / per_core_rate(f64, a) - 1.0):.1f}%"


STORY = ScenarioInfo(
    id=STORY_ID,
    name="AMD's clocks, Dell's prices",
    summary=L(
        novice=(
            "Nine licence prices, from nothing to $15,000 for each core each year. At every one the twin "
            "works out which of Dell's eighteen processors gets the most work done for the money, using "
            "the clock speeds AMD publishes and the prices on Dell's page."
        ),
        plain=(
            "Nine licence prices from $0 to $15,000 a core a year, and the processor that is cheapest per "
            "unit of work at each, on AMD's all-core clocks and Dell's listed prices."
        ),
        standard=(
            f"Work = cores x AMD's all-core boost clock; hardware = Dell's starting price plus the "
            f"processor's price difference, over four years. The winner changes at {_cross(STORY_ID)} "
            f"per core per year."
        ),
        technical=(
            f"Lower envelope of 18 lines, slope 1 / all-core clock, intercept listed price / 4 y / "
            f"core-GHz. Crossovers {_cross(STORY_ID)}."
        ),
        expert=f"amd-clocks, dell-listed, 4 y: crossovers {_cross(STORY_ID)}.",
    ),
    hero_metric="cheapest processor per unit of work",
    basis=(
        "Cores, TDP and prices: Dell's US product page. All-core boost clocks: AMD's product pages. "
        "Both read 2026-12-19. Taking work to be cores x clock is the twin's model: it leaves out "
        "cache, memory bandwidth and every real benchmark. Four years and no resale value are "
        "assumptions. The licence prices are points on an axis, not any vendor's price list."
    ),
    sources=[_DELL, _AMD],
)

LIQUID = ScenarioInfo(
    id=LIQUID_ID,
    name="With liquid cooling priced in",
    summary=L(
        novice=(
            f"The same nine prices, but every processor that uses more than 240 watts also pays "
            f"${LIQUID_COOLING_USD:,.2f} for Dell's liquid cooling, because the default heat sink is "
            f"labelled for 240 watts or less. The answers move a little and the order stays the same."
        ),
        plain=(
            f"The same axis with Dell's ${LIQUID_COOLING_USD:,.2f} liquid cooling added to every part "
            f"over 240 W. The same four processors win, at slightly higher licence prices."
        ),
        standard=(
            f"As the story, with ${LIQUID_COOLING_USD:,.2f} of liquid cooling added to the hardware of "
            f"every part over the default heat sink's 240 W. Crossovers move to {_cross(LIQUID_ID)}."
        ),
        technical=f"Intercepts of the 13 parts over 240 W rise by 851.96 / 4 y / work. Crossovers {_cross(LIQUID_ID)}.",
        expert=f"+liquid over 240 W: crossovers {_cross(LIQUID_ID)}.",
    ),
    hero_metric="cheapest processor per unit of work",
    basis=(
        "As the story, plus Dell's listed price for liquid cooling. That every part over 240 W takes "
        "the liquid option is the twin's assumption: the page read on 2026-12-19 lists the default "
        "heat sink and liquid cooling and no other, and Dell's thermal restriction tables could not "
        "be read (HTTP 403)."
    ),
    sources=[_DELL, _AMD],
)

ESTIMATE = ScenarioInfo(
    id=ESTIMATE_ID,
    name="The cube-root estimate",
    summary=L(
        novice=(
            "An older guess, kept for comparison. It does not look up how fast each chip's cores run. "
            "It assumes a core gets faster the more watts it has, and it prices every server at "
            f"$20,000. On that guess the 16-core chip wins from about ${_last(ESTIMATE_ID):,.0f} a core. "
            f"AMD's real clock speeds put that at about ${round(_last(STORY_ID), -2):,.0f}: see the first story."
        ),
        plain=(
            "The estimate this twin was first specified with: core speed from the cube root of the "
            "watts per core, and $20,000 for every build. It makes the 16-core 9175F win from about "
            f"${_last(ESTIMATE_ID):,.0f} a core, far sooner than AMD's clocks do."
        ),
        standard=(
            f"Rate = ((TDP - 60 W) / cores)^(1/3), hardware $20,000 for every build, four years. "
            f"Crossovers at {_cross(ESTIMATE_ID)}. The rule overstates what a core gains from power: "
            f"it gives the 9175F {_edge(ESTIMATE_ID)} more per core than the 9575F, where AMD's all-core "
            f"clocks differ by {_edge(STORY_ID)}."
        ),
        technical=f"P ~ f V^2, V ~ f, 60 W uncore, flat $20,000. Crossovers {_cross(ESTIMATE_ID)}.",
        expert=f"cube-root, flat 20k: crossovers {_cross(ESTIMATE_ID)}.",
    ),
    hero_metric="cheapest processor per unit of work (estimate)",
    basis=(
        "Every figure in this trace is an estimate. Only the cores and TDP are Dell's. The cube-root "
        "clock rule, the 60 W taken for everything but the cores and the $20,000 hardware price are "
        "the catalog item's assumptions (DCI-322), not Dell's or AMD's."
    ),
    sources=[_DELL],
)

SCENARIOS = [STORY, LIQUID, ESTIMATE]
SCENARIO_BY_ID = {s.id: s for s in SCENARIOS}

#: Sibling twins whose lesson sits beside this one. Ports are checked against ports.json in the tests.
CONTRAST = [
    ContrastLink(
        twin="DellPowerEdgeR6715", title="Dell PowerEdge R6715", frontend_port=5287,
        note="The same socket in 1U, where the question is memory: a second DIMM on a channel doubles its capacity and slows the bus.",
    ),
    ContrastLink(
        twin="DellPowerEdgeR7725", title="Dell PowerEdge R7725", frontend_port=5240,
        note="Two of these sockets in 2U, with CXL cards adding memory outside the 24 DIMM slots.",
    ),
]
