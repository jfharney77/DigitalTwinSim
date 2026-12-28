"""The narrated tour of the Dell Pro Tower: pure data.

Six beats over the power map, pinned to the default order's trace (Core
i5-14500, Radeon RX 7400, 180 W Bronze supply). The signature beat is
``the-supply-picks-the-card``: at the supply step the order is accepted, the
supply's allowance for a card is on the page, and so is the card it would
refuse.

Layers: 0 the box and its supply; 1 the slots; 2 what spends the power.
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

from . import budget as b
from .engine import BIG_CARD, simulate
from .leveling import L
from .models import TowerAnatomy

SIGNATURE_STEP_ID = "the-supply-picks-the-card"

_OUTSIDE = 0
_SLOTS = 1
_CONSUMERS = 2

_TRACE = {s.phase: s for s in simulate()}
_CURSOR = {s.phase: s.step for s in simulate()}


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"wall", "supply", "chassis"}:
            layers[region.id] = _OUTSIDE
        elif region.kind == "slot":
            layers[region.id] = _SLOTS
        else:
            layers[region.id] = _CONSUMERS
    return layers


def build_tour(anatomy: TowerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    idle, full = _TRACE["idle"], _TRACE["full"]
    cpu, card, big = b.CPUS[b.DEFAULT_CPU], b.CARDS[b.DEFAULT_CARD], b.CARDS[BIG_CARD]
    planned = b.planned_dc_w(b.DEFAULT_CPU, b.DEFAULT_CARD)
    allow = b.card_allowance_w(b.DEFAULT_CPU, b.SMALL)
    allow_big = b.card_allowance_w(b.DEFAULT_CPU, b.LARGE)
    head = b.verdict(b.DEFAULT_CPU, b.DEFAULT_CARD, b.SMALL).headroom_w
    big_planned = b.planned_dc_w(b.DEFAULT_CPU, BIG_CARD)
    rest = b.REST_W
    heat_gap = (b.tenths(full.supply_heat_watts) - b.tenths(full.other_supply_heat_watts)) / 10
    idle_gap = (b.tenths(idle.supply_heat_watts) - b.tenths(idle.other_supply_heat_watts)) / 10

    steps = [
        TourStep(
            id="a-business-tower",
            title="A business tower with two supplies on the order form",
            script=L(
                novice=(
                    "This is the Dell Pro Tower, an ordinary office computer in a box about 15 centimetres "
                    "wide and 32 tall. You can see it from the front on the right, drawn to scale. Along the "
                    "top of the side view is the power supply. Dell sells this computer with one of two: a "
                    "180 watt supply or a 360 watt supply. This tour is about what that one choice decides."
                ),
                standard=(
                    "The Dell Pro Tower, QCT1250: a 14.6-litre business tower, front view to scale on the "
                    "right. It is sold with a 180 W Bronze or a 360 W Platinum internal supply and the same "
                    "65 W processors either way. The question: what does the supply choice decide?"
                ),
                expert="QCT1250, 14.6 L. 180 W Bronze or 360 W Platinum. What does the choice fix?",
            ),
            camera=whole_map(anatomy),
            region_ids=["psu", "chassis-front"],
            layer_reveal=_OUTSIDE,
            trace_cursor=_CURSOR["pick"],
            duration_ms=24_000,
        ),
        TourStep(
            id="the-order-is-a-sum",
            title="An order is a sum",
            script=L(
                novice=(
                    "Before anything is switched on, add the order up. The processor is estimated at "
                    f"{cpu.dc_watts:g} watts. The graphics card in this order, a Radeon RX 7400, is listed "
                    f"at {card.dc_watts:g}. The board, memory, drive and fans are guessed at {rest:g}, because "
                    f"Dell gives no figure for them. That makes {planned:g} watts when everything is busy. "
                    "The card figure comes from AMD, who make it. The processor figure and the rest are this "
                    "page's estimates."
                ),
                standard=(
                    f"The order at full load: {cpu.name} at {cpu.dc_watts:g} W (an estimate), {card.name} at "
                    f"{card.dc_watts:g} W (AMD's board power), and {rest:g} W estimated for board, memory, "
                    f"drive and fans. {planned:g} W in all. Dell publishes no card wattage, so that row is "
                    "the maker's."
                ),
                expert=f"{cpu.dc_watts:g} + {card.dc_watts:g} + {rest:g} = {planned:g} W planned DC.",
            ),
            camera=frame("cpu", "gpu", "ddr5", "m2", "board"),
            region_ids=["cpu", "gpu", "ddr5", "m2", "board"],
            layer_reveal=_CONSUMERS,
            trace_cursor=_CURSOR["pick"],
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"The small supply can give 180 watts. The processor takes {cpu.dc_watts:g} and "
                        f"everything else is guessed at {rest:g}. How many watts does that leave for a "
                        "graphics card?"
                    ),
                    standard=(
                        f"180 W supply, {cpu.dc_watts:g} W processor, {rest:g} W for the rest (estimate). "
                        "What is left for a card?"
                    ),
                    expert=f"180 - {cpu.dc_watts:g} - {rest:g}?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=f"{allow:g} watts, enough for a small card and not for a large one",
                        standard=f"{allow:g} W: small cards fit, a 145 W card does not",
                        expert=f"{allow:g} W",
                    ), correct=True),
                    TourChoice(text=L(
                        novice="180 watts, because the card has the supply to itself",
                        standard="180 W: the whole rating",
                        expert="180 W",
                    ), correct=False),
                    TourChoice(text=L(
                        novice="75 watts, because that is all a slot can give",
                        standard="75 W: the slot's limit",
                        expert="75 W",
                    ), correct=False),
                ],
                explanation=L(
                    novice=(
                        f"180 take away {cpu.dc_watts:g} take away {rest:g} leaves {allow:g} watts. The slot's "
                        "75 watts is a separate limit, on what a card can take without its own cable."
                    ),
                    standard=(
                        f"180 - {cpu.dc_watts:g} - {rest:g} = {allow:g} W. The slot's 75 W is a different "
                        "limit: what a card gets without a cable."
                    ),
                    expert=f"{allow:g} W. Slot 75 W is separate.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The supply picks the card",
            script=L(
                novice=(
                    f"Now the supply is chosen: the 180 watt one. The order asks for {planned:g} watts, so it "
                    f"is accepted with {head:g} to spare. But look at what the supply has left for a card: "
                    f"{allow:g} watts. This card needs {card.dc_watts:g}, so it fits. A GeForce RTX 5060 "
                    f"needs {big.dc_watts:g}. That order would come to {big_planned:g} watts and this supply "
                    f"would refuse it. The 360 watt supply has {allow_big:g} watts for a card and would take "
                    "it. So the supply you tick on the order form is also the list of cards you can have."
                ),
                standard=(
                    f"The 180 W supply accepts the order: {planned:g} W asked, {head:g} W of headroom. It "
                    f"leaves {allow:g} W for a card; the RX 7400 takes {card.dc_watts:g} W. A "
                    f"{big.dc_watts:g} W GeForce RTX 5060 would make {big_planned:g} W and be refused here; "
                    f"the 360 W supply leaves {allow_big:g} W and carries it. The supply is the option that "
                    "decides the card."
                ),
                expert=(
                    f"{planned:g}/180 W, headroom {head:g} W. Card allowance {allow:g} W (360: {allow_big:g} "
                    f"W). 5060: {big_planned:g} W, refused on 180."
                ),
            ),
            camera=frame("psu", "gpu", "pcie-x16", "cpu"),
            region_ids=["psu", "gpu", "pcie-x16"],
            layer_reveal=_CONSUMERS,
            trace_cursor=_CURSOR["supply"],
            duration_ms=30_000,
        ),
        TourStep(
            id="idle-below-the-certificate",
            title="Idle, below what the badge promises",
            script=L(
                novice=(
                    f"The computer is on and idle. The parts draw {idle.dc_watts:g} watts. The supply takes "
                    f"{idle.wall_watts:g} from the wall and keeps {idle.supply_heat_watts:g} as heat. A "
                    "supply's 80 PLUS badge only promises its efficiency from a fifth of its rating upward, "
                    "and an idle computer is below that, so these idle figures are estimates. At idle the "
                    f"two supplies are nearly the same: {idle_gap:g} watts apart."
                ),
                standard=(
                    f"Idle: {idle.dc_watts:g} W DC, {idle.load_percent:g}% of the 180 W rating. 80 PLUS "
                    "certifies nothing below 20% load at these grades, so the efficiency here is an "
                    f"estimate: {idle.wall_watts:g} W at the wall, {idle.supply_heat_watts:g} W in the "
                    f"supply, {idle_gap:g} W more than the 360 W unit would keep."
                ),
                expert=(
                    f"Idle {idle.dc_watts:g} W at {idle.load_percent:g}% load: uncertified region. Heat "
                    f"{idle.supply_heat_watts:g} W, gap {idle_gap:g} W."
                ),
            ),
            camera=frame("ac-inlet", "psu", "cpu", "board"),
            region_ids=["ac-inlet", "psu"],
            layer_reveal=_CONSUMERS,
            trace_cursor=_CURSOR["idle"],
            duration_ms=24_000,
        ),
        TourStep(
            id="platinum-is-a-number",
            title="What Bronze and Platinum are worth in watts",
            script=L(
                novice=(
                    f"Now everything is working flat out. The parts draw the {full.dc_watts:g} watts worked "
                    f"out at the start. The 180 watt Bronze supply takes {full.wall_watts:g} watts from the "
                    f"wall to give that, and keeps {full.supply_heat_watts:g} as heat. The 360 watt Platinum "
                    f"supply would take {full.other_wall_watts:g} and keep {full.other_supply_heat_watts:g}. "
                    f"That is {heat_gap:g} watts less heat for the same work. Most of it is the better "
                    "badge, and some is that the bigger supply is working less hard. These use the lowest "
                    "efficiency each badge allows, so real supplies may do a little better."
                ),
                standard=(
                    f"Full load, {full.dc_watts:g} W DC. Bronze 180 W: {full.wall_watts:g} W at the wall, "
                    f"{full.supply_heat_watts:g} W of heat in the supply. Platinum 360 W at the same load: "
                    f"{full.other_wall_watts:g} W and {full.other_supply_heat_watts:g} W. The gap is "
                    f"{heat_gap:g} W on the 80 PLUS minimums at 115 V, most of it the grade and the rest the "
                    "smaller share of its rating the larger unit works at."
                ),
                expert=(
                    f"{full.dc_watts:g} W DC: Bronze {full.supply_heat_watts:g} W heat, Platinum "
                    f"{full.other_supply_heat_watts:g} W. Delta {heat_gap:g} W."
                ),
            ),
            camera=frame("ac-inlet", "psu", "sys-fan"),
            region_ids=["ac-inlet", "psu", "sys-fan"],
            layer_reveal=_CONSUMERS,
            trace_cursor=_CURSOR["full"],
            duration_ms=28_000,
        ),
        TourStep(
            id="what-dell-has-not-said",
            title="What Dell has not published",
            script=L(
                novice=(
                    "The sum never went past the supply's rating, so that counter stayed at zero. Some "
                    "things here are not Dell's numbers. Dell does not publish how much power each card "
                    "uses, how efficient either supply is, how hard it lets the processor sprint, or which "
                    "card it requires the bigger supply for. Before ordering a card with the small supply, "
                    "ask Dell that last question."
                ),
                standard=(
                    "Over-budget watts stayed at zero. Not from Dell: card wattages (makers' figures), "
                    "efficiency (80 PLUS minimums), the supply grades, the processor's 65 W and the 35 W rest (estimates), processor turbo limits "
                    "(unpublished, so base power), and the card-to-supply rule (not found; the twin uses the "
                    "sum). Ask Dell the last one before ordering."
                ),
                expert="Over budget 0. Open: card W, eta curve, PL2, Dell's card-to-supply rule.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=_CURSOR["full"],
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="pro-tower-tour",
        title="Inside a Dell Pro Tower: the supply picks the card",
        intro=L(
            novice="A guided walk through an office tower and the one choice that decides its graphics card.",
            standard="A narrated walk through one order: the sum, the supply's verdict, and the supply's heat.",
            expert="Sum, verdict, heat. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TowerAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
