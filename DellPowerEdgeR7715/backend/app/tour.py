"""The narrated tour of the Dell PowerEdge R7715: pure data.

Seven beats over the block map, pinned to the story trace: one socket and
eighteen processors, the most cores winning with free software, the first
crossover, a frequency-optimised part taking over, the licence as nearly the
whole yearly cost (the signature beat, ``the-licence-is-the-server``, whose
``trace_cursor`` is the ``licence-is-the-server`` step), the 16-core part
winning late and barely, and the heat sink no winner fits. Every number is
read from ``simulate()`` here. Pure (AST-checked).

Layers: 0 the power supplies; 1 everything else.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .engine import CPU_BY_ID, FEWEST_FAST_CORES, SIGNATURE_PHASE, STORY_ID, TRACES, crossovers, simulate
from .leveling import L
from .menu import DEFAULT_HEATSINK_LIMIT_W, LIQUID_COOLING_USD
from .models import ServerAnatomy

SIGNATURE_STEP_ID = "the-licence-is-the-server"


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: (0 if r.kind == "power" else 1) for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    t = simulate()
    free, swap, fpart, server, last = t[0], t[2], t[4], t[6], t[8]
    assert server.phase == SIGNATURE_PHASE
    share = f"{server.licence_share_pct:g}"
    late = round(crossovers(TRACES[STORY_ID][0])[-1].licence_per_core_year, -2)
    few = CPU_BY_ID[FEWEST_FAST_CORES]
    cache_per_core = few.l3_mb // few.cores

    steps = [
        TourStep(
            id="one-socket-eighteen-processors",
            title="One socket, eighteen processors",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R7715, seen from above as a map of its parts, front on "
                    "the left. It has one AMD processor in the middle, with memory slots above and "
                    "below it. Dell's page lets you choose that processor from eighteen, with 8 cores "
                    "at the small end and 160 at the large end. This tour is about which one to pick."
                ),
                standard=(
                    "The R7715 as a plan view, front on the left: one EPYC 9005 socket between two "
                    "banks of DIMM slots, risers and power at the rear. Dell's page lists eighteen "
                    "processors for the socket, 8 to 160 cores."
                ),
                expert="R7715 plan view: 1S EPYC 9005, 18 SKUs, 8-160 C.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=0,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="free-software-most-cores",
            title="With free software, the most cores win",
            script=L(
                novice=(
                    f"Start with software that costs nothing per core. Count a processor's work as its "
                    f"cores times how fast each one runs. Spread the server's price over four years "
                    f"and divide by that work. The {free.best_cores}-core {free.best_model} comes out "
                    f"cheapest, at about ${free.best_cost_per_work:,.2f} for a unit of work a year. "
                    f"The 16-core chip costs ${free.fewest_fast_cores_cost_per_work:,.2f}."
                ),
                standard=(
                    f"At a licence of $0 the {free.best_model} ({free.best_cores} cores) is cheapest "
                    f"per unit of work: ${free.best_cost_per_work:,.2f} per core-GHz a year, against "
                    f"${free.fewest_fast_cores_cost_per_work:,.2f} for the 16-core 9175F. Work is "
                    f"cores times AMD's all-core clock, the twin's model."
                ),
                expert=f"L=0: {free.best_model} ${free.best_cost_per_work:,.2f} vs 9175F ${free.fewest_fast_cores_cost_per_work:,.2f} per core-GHz-yr.",
            ),
            camera=frame("cpu", "dimms-a", "dimms-b"),
            region_ids=["cpu"],
            layer_reveal=1,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="twenty-dollars-moves-it",
            title="Twenty dollars a core moves the answer",
            script=L(
                novice=(
                    f"Now charge a fee for every core, every year. At just $20 a core the winner is no "
                    f"longer the chip with the most cores. It is the {swap.best_cores}-core "
                    f"{swap.best_model}, whose cores each run faster, so each fee buys more work."
                ),
                standard=(
                    f"At $20 per core per year the {swap.best_model} ({swap.best_cores} cores) is "
                    f"cheapest, ${swap.best_cost_per_work:,.2f} per core-GHz against "
                    f"${swap.most_cores_cost_per_work:,.2f} for the 160-core part. Each licence buys one "
                    f"core's clock."
                ),
                expert=f"L=20: {swap.best_model} ${swap.best_cost_per_work:,.2f} vs 9845 ${swap.most_cores_cost_per_work:,.2f}.",
            ),
            camera=frame("cpu"),
            region_ids=["cpu"],
            layer_reveal=1,
            trace_cursor=2,
            duration_ms=22_000,
        ),
        TourStep(
            id="an-f-part-takes-over",
            title="A frequency-optimised part takes over",
            script=L(
                novice=(
                    f"At $300 a core the winner changes again, to the {fpart.best_cores}-core "
                    f"{fpart.best_model}. The F marks a chip built for fast cores. It uses "
                    f"{fpart.best_tdp_w} watts, more than the {DEFAULT_HEATSINK_LIMIT_W} watts Dell's "
                    f"default heat sink is labelled for."
                ),
                standard=(
                    f"At $300 the {fpart.best_model} ({fpart.best_cores} cores, {fpart.best_tdp_w} W) "
                    f"wins at ${fpart.best_cost_per_work:,.2f} per core-GHz. It is over the default "
                    f"heat sink's {DEFAULT_HEATSINK_LIMIT_W} W label."
                ),
                expert=f"L=300: {fpart.best_model}, {fpart.best_tdp_w} W > {DEFAULT_HEATSINK_LIMIT_W} W HSK.",
            ),
            camera=frame("cpu", "heatsink"),
            region_ids=["cpu", "heatsink"],
            layer_reveal=1,
            trace_cursor=4,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Raise the fee to $2,000 a core a year, the sort of price a commercial "
                        "database can cost. Out of everything this server costs in a year, how much "
                        "do you think is the software?"
                    ),
                    standard="At $2,000 per core per year, what share of the winning build's yearly cost is the licence?",
                    expert="L=2000: licence share?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="About a third: the server is still the big cost.",
                        standard="About a third.",
                        expert="~33%.",
                    )),
                    TourChoice(text=L(
                        novice="About two thirds: software has overtaken the server.",
                        standard="About two thirds.",
                        expert="~67%.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="More than nine tenths: the software is nearly the whole bill.",
                        standard="More than nine tenths.",
                        expert=">90%.",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"More than nine tenths: {share}%. The licences cost "
                        f"${server.licence_year_usd:,.0f} a year and the server "
                        f"${server.hardware_year_usd:,.0f}."
                    ),
                    standard=(
                        f"{share}%: ${server.licence_year_usd:,.0f} of licences against "
                        f"${server.hardware_year_usd:,.0f} of hardware a year."
                    ),
                    expert=f"{share}%.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The licence is the server",
            script=L(
                novice=(
                    f"At $2,000 a core the {server.best_model}'s {server.best_cores} licences cost "
                    f"${server.licence_year_usd:,.0f} a year. The machine itself, spread over four "
                    f"years, costs ${server.hardware_year_usd:,.0f} a year. So {share}% of the bill "
                    f"is software. A cheaper server would save almost nothing. Faster cores save "
                    f"licences, and that is why the fast chip wins."
                ),
                standard=(
                    f"At $2,000 the {server.best_model} costs ${server.cost_year_usd:,.0f} a year: "
                    f"${server.licence_year_usd:,.0f} of licences and ${server.hardware_year_usd:,.0f} "
                    f"of hardware. The licence is {share}% of the cost, so the processor is chosen "
                    f"for work per licensed core, not for its price."
                ),
                expert=(
                    f"L=2000: {server.best_model}, licence {share}% of ${server.cost_year_usd:,.0f}/yr."
                ),
            ),
            camera=frame("cpu"),
            region_ids=["cpu"],
            layer_reveal=1,
            trace_cursor=server.step,
            duration_ms=28_000,
        ),
        TourStep(
            id="sixteen-cores-barely",
            title="Sixteen cores win late, and barely",
            script=L(
                novice=(
                    f"The chip with the fewest, fastest cores, the 16-core {last.best_model}, only "
                    f"becomes cheapest at around ${late:,.0f} a core, and then by a fraction of a percent. "
                    f"Its cores are only slightly faster than the 64-core chip's. What it really "
                    f"offers is much more cache memory for each core, and this twin does not count "
                    f"that."
                ),
                standard=(
                    f"The 16-core {last.best_model} wins only at the top of the axis: at $15,000 it "
                    f"costs ${last.best_cost_per_work:,.2f} per core-GHz against "
                    f"${last.runner_up_cost_per_work:,.2f} for the runner-up. On clocks alone it is "
                    f"nearly a tie; its {cache_per_core} MB of L3 per core is outside the model."
                ),
                expert=(
                    f"L=15000: {last.best_model} ${last.best_cost_per_work:,.2f} vs "
                    f"${last.runner_up_cost_per_work:,.2f}; cache unmodelled."
                ),
            ),
            camera=frame("cpu"),
            region_ids=["cpu"],
            layer_reveal=1,
            trace_cursor=8,
            duration_ms=26_000,
        ),
        TourStep(
            id="no-winner-fits-the-heat-sink",
            title="No winner fits the default heat sink",
            script=L(
                novice=(
                    f"One thing stayed true at every price. Each winning chip uses more than "
                    f"{DEFAULT_HEATSINK_LIMIT_W} watts, so none fits the default heat sink. The other "
                    f"choice on Dell's page is liquid cooling, for ${LIQUID_COOLING_USD:,.2f}. Go to "
                    f"the first page to set your own licence and see the lines cross."
                ),
                standard=(
                    f"Every winner on the axis draws 320 W or more against the default heat sink's "
                    f"{DEFAULT_HEATSINK_LIMIT_W} W. The page's other option is liquid cooling at "
                    f"${LIQUID_COOLING_USD:,.2f}. Set your own licence on the first page."
                ),
                expert=f"All winners > {DEFAULT_HEATSINK_LIMIT_W} W; DLC +${LIQUID_COOLING_USD:,.2f}.",
            ),
            camera=whole_map(anatomy),
            region_ids=["heatsink", "fans"],
            layer_reveal=0,
            trace_cursor=8,
            duration_ms=22_000,
        ),
    ]
    return Tour(
        id="poweredge-r7715-tour",
        title="Inside an R7715: how a per-core licence picks the processor",
        intro=L(
            novice=(
                "A guided walk through one server and one question: which of eighteen processors "
                "to buy. Watch it play, or pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk along the licence axis, from free software to a licence that is "
                "nearly the whole cost. Watch it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated walk along the licence axis.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
