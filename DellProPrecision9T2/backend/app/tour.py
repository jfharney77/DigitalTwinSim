"""The narrated tour of the Dell Pro Precision 9 T2 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
move a camera over the tower's power map, peel it from what you can reach
from outside (the wall inlet and the supply) through the distribution to the
parts that draw the power, pin the trace at the moments that carry the story,
and narrate each one. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``the-supply-picks-the-pair``: a second 600 W card
beside the 250 W processor sums past the largest supply, Dell's list has no
such pair, and the pair it does list is at 300 W a card. Every figure the
scripts speak is one the engine or ``budget.py`` computes; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what you reach from outside: the wall inlet and the supply
    1  how power is handed out: the 12 V distribution and the card cables
    2  what spends it: processor, cooler, memory, storage, board, cards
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

from .leveling import L
from .models import TowerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-supply-picks-the-pair"

_OUTSIDE = 0
_DISTRIBUTION = 1
_CONSUMERS = 2


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"wall", "supply"}:
            layers[region.id] = _OUTSIDE
        elif region.kind in {"rail", "aux"}:
            layers[region.id] = _DISTRIBUTION
        else:
            layers[region.id] = _CONSUMERS
    return layers


def build_tour(anatomy: TowerAnatomy) -> Tour:
    """The Pro Precision 9 T2 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-xeon-tower-under-the-desk",
            title="A Xeon tower, drawn by where its power goes",
            script=L(
                novice=(
                    "This is the Dell Pro Precision 9 T2, a tower computer "
                    "for heavy professional work. We are looking at a map, "
                    "not a photograph, and the map is drawn by where the "
                    "electricity goes. Along the bottom is the power supply, "
                    "the box that feeds everything. Above it is a band that "
                    "hands the power out, and above that are the parts that "
                    "use it: the processor on the left, and on the right two "
                    "places for graphics cards, drawn the same size. The "
                    "question for this tour is what Dell will sell you to "
                    "put in the second place, and why."
                ),
                standard=(
                    "The Dell Pro Precision 9 T2, drawn as a power map. "
                    "Along the bottom, the wall inlet and the supply; above "
                    "them one band, the 12 V distribution; above that the "
                    "consumers: a Xeon 658X under its cooler, memory, "
                    "storage and the board, and two card positions of equal "
                    "size. This build has one RTX PRO 6000 in the first "
                    "position. The tour asks what Dell's list allows in the "
                    "second, and checks the list against a sum. The machine "
                    "is off."
                ),
                expert=(
                    "Precision 9 T2 power map: inlet + PSU, 12 V band, Xeon "
                    "658X, two card positions. One 600 W card fitted. Off."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="three-supplies-one-chosen",
            title="Three supplies, one chosen on the order form",
            script=L(
                novice=(
                    "Start with the power supply. It turns the wall's "
                    "electricity into the kind the parts use, and it has a "
                    "rating: the most it is meant to deliver. Dell sells "
                    "this tower with one of three: 500, 750 or 1,500 watts. "
                    "The page picks 750 for you unless you change it. This "
                    "machine has the largest, 1,500 watts, and on Dell's US "
                    "page that cost 40 dollars more than the 750. It is "
                    "chosen when the machine is ordered. Everything above "
                    "has to fit under that one number, added together."
                ),
                standard=(
                    "The supply. Dell lists three under Base Options: 750 W "
                    "selected by default, 1,500 W, and 500 W. This build has "
                    "the 1,500 W unit, a $40.00 step from the default on "
                    "Dell's US page on 2026-12-18. Its rating is the one "
                    "number the processor, the cards and everything else "
                    "share. The page gives no efficiency rating and no "
                    "connector counts, so the twin works on the DC side "
                    "only."
                ),
                expert=(
                    "PSU: 500 / 750 (default) / 1500 W, chosen at order; "
                    "1500 W fitted, +$40.00 over 750 W on the US page. DC "
                    "side only."
                ),
            ),
            camera=frame("psu", "ac-inlet", "rail-12v"),
            region_ids=["psu", "ac-inlet", "rail-12v"],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-card-at-full-power",
            title="One 600 W card at work: 990 W of 1,500 W",
            script=L(
                novice=(
                    "An evening's rendering job. The graphics card runs at "
                    "its full 600 watts. The processor is counted at the 250 "
                    "watts Dell's list gives for it. Everything else, the "
                    "memory, the drives, the main board and the fans, is "
                    "allowed 140 watts; that last figure is this twin's own "
                    "estimate. Together that is 990 watts. The supply can "
                    "give 1,500, so 510 watts are left over. The standard "
                    "750 watt supply could not have run this: the sum is a "
                    "third more than it gives."
                ),
                standard=(
                    "The render on one card: 250 W of processor, 600 W of "
                    "card and a 140 W allowance for the rest, which is this "
                    "twin's estimate. 990 W, 66% of the rating, 510 W spare. "
                    "Against the 750 W default the same sum is 132%, and "
                    "the 600 W card needs the 1,500 W supply with any "
                    "processor Dell lists. The cable strip is lit because "
                    "a slot alone delivers 75 W."
                ),
                expert=(
                    "Render: 250 + 600 + 140 (est.) = 990 W, 66%, 510 W "
                    "spare. 750 W supply: 132%."
                ),
            ),
            camera=frame("cpu", "card-a", "gpu-cables", "rail-12v", "board"),
            region_ids=["cpu", "card-a", "gpu-cables", "rail-12v", "board"],
            layer_reveal=_CONSUMERS,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-second-position",
            title="The buyer wants a second card",
            script=L(
                novice=(
                    "The job is done and the machine is quiet. Its owner "
                    "wants more for the next machine: a second graphics "
                    "card, in the empty place beside the first. During the "
                    "render the supply had 510 watts left over. The card "
                    "they know uses 600. Before reading on, try the sum "
                    "yourself: the processor, two of those cards, and the "
                    "rest of the machine, against a 1,500 watt supply."
                ),
                standard=(
                    "Idle again. The buyer wants a second card for the next "
                    "order: two cards, 192 GB of graphics memory. The render "
                    "left 510 W spare and the card is 600 W. The second "
                    "position on the map is empty. What does a second 600 W "
                    "card do to the sum?"
                ),
                expert=(
                    "Idle. Wanted: second card. 510 W spare, card 600 W."
                ),
            ),
            camera=frame("card-a", "card-b", "gpu-cables"),
            region_ids=["card-a", "card-b"],
            layer_reveal=_CONSUMERS,
            trace_cursor=3,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The supply is rated 1,500 watts. The processor is "
                        "counted at 250 watts, each big graphics card at 600 "
                        "watts, and the twin allows 140 watts for everything "
                        "else. Can this tower hold two of the 600 watt cards?"
                    ),
                    standard=(
                        "On the 1,500 W supply, with the 250 W processor and "
                        "140 W allowed for the rest: do two 600 W cards fit?"
                    ),
                    expert="1,500 W supply, 250 W CPU, 140 W rest: 2 × 600 W?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Yes. Two cards are 1,200 watts and the supply "
                            "gives 1,500, so there are 300 watts to spare"
                        ),
                        standard="Yes: two cards are 1,200 W of a 1,500 W rating",
                        expert="Yes; 1,200 < 1,500",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "No. The processor, both cards and the rest add "
                            "up to 1,590 watts, which is 90 watts more than "
                            "the supply can give"
                        ),
                        standard="No: 250 + 1,200 + 140 = 1,590 W, 90 W over the rating",
                        expert="No; 1,590 W, 90 W over",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Yes. When two cards share a job each one only "
                            "needs half its power, so together they use 600 "
                            "watts"
                        ),
                        standard="Yes: two cards sharing a job draw half each",
                        expert="Yes; cards halve under load sharing",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Every part draws on the same supply at the same "
                        "time, so it is one sum: 250 watts for the "
                        "processor, 600 and 600 for the cards, and 140 for "
                        "the rest make 1,590 watts. The largest supply "
                        "gives 1,500. Even without the 140 watt estimate, "
                        "the processor and two cards alone are 1,450 watts, "
                        "which leaves 50 watts for everything else. A card "
                        "does not use less because a second one is "
                        "present. Dell's list offers the 600 watt card "
                        "once and never twice."
                    ),
                    standard=(
                        "It is one sum against one rating: 250 + 1,200 + "
                        "140 = 1,590 W, 90 W over. Without the estimated "
                        "allowance the listed figures are 1,450 W, leaving "
                        "50 W for memory, drives, board and fans. Dell "
                        "lists the 600 W card as a single only."
                    ),
                    expert=(
                        "250 + 1,200 + 140 = 1,590 W vs 1,500 W. Bare "
                        "1,450 W, 50 W left. Single-only on Dell's list."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The supply picks the pair",
            script=L(
                novice=(
                    "Here is the sum on paper. The processor, 250 watts. Two "
                    "of the big cards, 600 watts each. About 140 for the "
                    "rest. That is 1,590 watts, and the largest supply Dell "
                    "sells for this tower gives 1,500. It is 90 watts too "
                    "much. Leave out the 140 watt estimate and the "
                    "processor and two cards alone are 1,450, which leaves "
                    "50 watts for all the rest of the machine. Now look at "
                    "Dell's order page. It lists this card once. It does "
                    "not list it twice. Nothing was built and nothing "
                    "failed: the machine in front of you still has one "
                    "card and is idling. The limit was on the order page "
                    "all along. Dell does not say the supply is its "
                    "reason, and the sum only shows it would be reason "
                    "enough."
                ),
                standard=(
                    "The paper ledger: 250 + 1,200 + 140 = 1,590 W against "
                    "the 1,500 W supply, 90 W over. The 140 W is this "
                    "twin's estimate, so take it away: Dell's listed 250 W "
                    "and two listed 600 W cards are 1,450 W, leaving 50 W "
                    "of the largest supply for everything else. Dell's "
                    "graphics list has the 600 W card as a single and no "
                    "pair of it. The supply is enough to explain that. "
                    "Dell does not state its reason, and with the 150 W "
                    "processor the same sum is 1,490 W, 10 W inside the "
                    "rating, so the explanation is clean for five "
                    "processors of six. The running machine is unchanged: "
                    "one card, idle."
                ),
                expert=(
                    "Paper: 250 + 1,200 + 140 = 1,590 W vs 1,500 W, 90 W "
                    "over; bare 1,450 W, 50 W left. Unlisted. 634: 1,490 W. "
                    "Sufficient, not confirmed."
                ),
            ),
            camera=frame("psu", "rail-12v", "cpu", "card-a", "card-b", "gpu-cables"),
            region_ids=["psu", "rail-12v", "cpu", "card-a", "card-b"],
            layer_reveal=_CONSUMERS,
            trace_cursor=4,
            duration_ms=40_000,
        ),
        TourStep(
            id="half-the-watts-twice-the-cards",
            title="Half the watts, twice the cards",
            script=L(
                novice=(
                    "Dell's list does have a pair of this card, in a "
                    "version called Max-Q, and it prints the power beside "
                    "it: 300 watts each. Do the sum again. The processor, "
                    "250. Two cards at 300. The rest, 140. That is 990 "
                    "watts, exactly the same as one big card, with the "
                    "same 510 watts left over. Read down the whole list "
                    "and the pattern holds: single cards go up to 600 "
                    "watts, pairs stop at 300 watts each, and no choice "
                    "on the list puts more than 600 watts of cards in "
                    "the box."
                ),
                standard=(
                    "The pair Dell lists: two RTX PRO 6000 Blackwell Max-Q "
                    "cards, printed as (300W). 250 + 600 + 140 = 990 W, "
                    "66% of the rating, 510 W spare: the same sum as one "
                    "600 W card. Across the twenty listed options, singles "
                    "reach 600 W, pairs stop at 300 W a card, the large "
                    "triple is three 145 W cards, and none holds more "
                    "than 600 W of cards."
                ),
                expert=(
                    "Listed pair: 2 × Max-Q (300W). 250 + 600 + 140 = 990 "
                    "W, 66%. Max listed card sum: 600 W."
                ),
            ),
            camera=frame("card-a", "card-b", "gpu-cables", "rail-12v", "psu"),
            region_ids=["card-a", "card-b", "gpu-cables", "psu"],
            layer_reveal=_CONSUMERS,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-pair-at-work",
            title="The pair at work: 990 W again",
            script=L(
                novice=(
                    "This is the tower Dell sells with the pair, running "
                    "the same evening job. Each card is at its full 300 "
                    "watts and both places on the map are lit. The total "
                    "is 990 watts again, and the supply has the same 510 "
                    "watts to spare. From the power supply's side nothing "
                    "has changed. Whether two half-power cards finish the "
                    "work sooner than one full-power card depends on the "
                    "software, and this twin makes no claim about that."
                ),
                standard=(
                    "The pair under load: 250 + 300 + 300 + 140 = 990 W, "
                    "66% of the rating, 510 W spare, over budget zero. "
                    "Term for term the supply sees what it saw with one "
                    "600 W card. The second card came from halving each "
                    "card's power, since the supply could not grow: 1,500 "
                    "W is the largest on the list. Render speed is not "
                    "modelled."
                ),
                expert=(
                    "Pair render: 250 + 2 × 300 + 140 = 990 W, 66%, over "
                    "0. Speed not modelled."
                ),
            ),
            camera=frame("cpu", "card-a", "card-b", "gpu-cables", "rail-12v", "board"),
            region_ids=["cpu", "card-a", "card-b", "gpu-cables", "rail-12v"],
            layer_reveal=_CONSUMERS,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="read-the-list-as-a-sum",
            title="Read the list as a sum",
            script=L(
                novice=(
                    "Step back. Neither machine ever asked its supply for "
                    "more than it could give. The only sum that went over "
                    "was on paper, for an order Dell does not take. You "
                    "can find a limit like this without opening the case, "
                    "by reading what the maker will and will not sell and "
                    "adding up the watts. Keep two cautions. The 140 watts "
                    "for the rest of the machine is this twin's estimate. "
                    "And Dell has not said why the pair is missing: space "
                    "between the slots, the cables, or cooling could each "
                    "be part of it."
                ),
                standard=(
                    "Closed up again. The running load peaked at 990 W on "
                    "both builds and never passed the rating; the paper "
                    "sum passed it once, for the one build missing from "
                    "the menu. An option list can be read as a set of "
                    "sums the maker has already done. What stays open "
                    "here: the 140 W allowance is an estimate, and Dell "
                    "publishes no rule, so slots, cabling or airflow may "
                    "decide as well."
                ),
                expert=(
                    "Max running 990 W; paper over once, on the unlisted "
                    "build. Estimate: 140 W rest. Dell's rule unpublished."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="pro-precision-9-t2-tour",
        title="Inside a Pro Precision 9 T2, reading its option list as a sum",
        intro=L(
            novice=(
                "A guided walk through the tower: one graphics card at "
                "work, the question of a second, and what Dell's order "
                "page says about it. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk from one 600 W card to the pair Dell "
                "lists, with the sum at each step. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated menu-versus-sum walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TowerAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
