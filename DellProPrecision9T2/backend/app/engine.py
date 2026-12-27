"""Pure power-budget engine for the Dell Pro Precision 9 T2.

``simulate()`` returns the deterministic trace of one Xeon 6 tower running an
evening's render on a single 600 W card, its buyer weighing two ways to a
second card on Dell's order form, and the pair Dell does sell running the
same job. Same purity rule as every other twin in this repo: no FastAPI, no
IO, no timers, no randomness. The frontend owns the playback clock, and each
``BudgetState`` is plain data the renderer consumes.

The one idea is that **the option list is the evidence**. Every step keeps
two ledgers against one rating:

    running:  dc    = cpu + card A + card B + rest     over  = max(0, dc - rating) = 0
    on paper: paper = cpu + cards + rest (listed max)  paper_over = max(0, paper - rating)

The running machine never passes its supply (the model constrains the field
to zero). The paper sum does, once: a second 600 W card beside the 250 W
processor is 1,590 W against the 1,500 W supply, and Dell's list has no such
option. Two 300 W cards are 990 W, and that option is listed.

What is published and what is not. Supply ratings, processor watts and the
two cards' "(600W)" and "(300W)" are Dell's listing; other cards' maximum
power is NVIDIA's or AMD's (see ``budget.py``). The 140 W allowance, the idle
figures and the timings are this twin's estimates. Dell does not say why it
lists no pair of 600 W cards; the sum shows the supply is enough to explain
it, not that it is the only reason.
"""

from __future__ import annotations

from .budget import (
    BIG_SUPPLY,
    CARDS,
    PROCESSORS,
    REST_W,
    SUPPLIES,
    TOP_CPU,
    build_watts,
    rest_room,
)
from .leveling import L
from .models import BudgetState

FITTED_PSU = BIG_SUPPLY
FITTED_CPU = TOP_CPU
BIG_CARD = "rtx-pro-6000"
PAIR_CARD = "rtx-pro-6000-max-q"

RATING_W = SUPPLIES[FITTED_PSU].rating_w      # 1500
CPU_W = PROCESSORS[FITTED_CPU].watts          # 250
BIG_CARD_W = CARDS[BIG_CARD].watts            # 600
PAIR_CARD_W = CARDS[PAIR_CARD].watts          # 300

# Illustrative idle figures; nothing published sets them.
IDLE_CPU_W = 30
IDLE_BIG_CARD_W = 25
IDLE_PAIR_CARD_W = 20
IDLE_REST_W = 65

ONE_600 = (BIG_CARD,)
TWO_600 = (BIG_CARD, BIG_CARD)
TWO_300 = (PAIR_CARD, PAIR_CARD)

PAPER_LABELS = {
    ONE_600: "Xeon 658X + one RTX PRO 6000 (600 W)",
    TWO_600: "Xeon 658X + two RTX PRO 6000 (600 W each)",
    TWO_300: "Xeon 658X + two RTX PRO 6000 Max-Q (300 W each)",
}


def paper(cards: tuple[str, ...]) -> dict[str, object]:
    """A build's sizing sum at its listed figures, against the fitted supply."""
    gpu = sum(CARDS[c].watts for c in cards)
    total = build_watts(FITTED_CPU, cards)
    return {
        "paper_label": PAPER_LABELS[cards],
        "paper_cards_600w": sum(1 for c in cards if CARDS[c].watts == 600),
        "paper_cards_300w": sum(1 for c in cards if CARDS[c].watts == 300),
        "paper_cpu_watts": CPU_W,
        "paper_gpu_watts": gpu,
        "paper_rest_watts": REST_W,
        "paper_dc_watts": total,
        "paper_load_percent": round(100 * total / RATING_W),
        "paper_headroom_watts": RATING_W - total,
        "paper_over_watts": max(0, total - RATING_W),
        "paper_listed": cards != TWO_600,
    }


def ledger(cpu_w: int, card_a_w: int, card_b_w: int, rest_w: int, rating_w: int = RATING_W) -> dict[str, int]:
    """One step's running ledger against a supply of the given rating."""
    dc = cpu_w + card_a_w + card_b_w + rest_w
    return {
        "gpu_watts": card_a_w + card_b_w,
        "dc_watts": dc,
        "headroom_watts": rating_w - dc,
        "over_budget_watts": max(0, dc - rating_w),
        "load_percent": round(100 * dc / rating_w),
    }


_BASE = ["ac-inlet", "psu", "rail-12v", "board"]
_ONE = _BASE + ["cpu", "ddr5", "nvme", "card-a"]
_ONE_LOADED = _ONE + ["cpu-cooler", "gpu-cables"]
_TWO = _ONE + ["card-b"]
_TWO_LOADED = _TWO + ["cpu-cooler", "gpu-cables"]


def _state(
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    watts: tuple[int, int, int, int],
    installed: tuple[str, ...],
    weighed: tuple[str, ...],
    elapsed: int,
    cycle_cost: int = 1,
) -> BudgetState:
    cpu_w, a_w, b_w, rest_w = watts
    return BudgetState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        cpu_watts=cpu_w,
        card_a_watts=a_w,
        card_b_watts=b_w,
        rest_watts=rest_w,
        psu_rating_watts=RATING_W,
        cards_600w=sum(1 for c in installed if CARDS[c].watts == 600),
        cards_300w=sum(1 for c in installed if CARDS[c].watts == 300),
        elapsed_seconds=elapsed,
        cycle_cost=cycle_cost,
        **ledger(cpu_w, a_w, b_w, rest_w),
        **paper(weighed),
    )


_IDLE_ONE = (IDLE_CPU_W, IDLE_BIG_CARD_W, 0, IDLE_REST_W)
_IDLE_TWO = (IDLE_CPU_W, IDLE_PAIR_CARD_W, IDLE_PAIR_CARD_W, IDLE_REST_W)


def simulate() -> list[BudgetState]:
    """One card, the question of a second, and the pair: nine closed ledgers."""
    one = build_watts(FITTED_CPU, ONE_600)      # 990
    two = build_watts(FITTED_CPU, TWO_600)      # 1590
    pair = build_watts(FITTED_CPU, TWO_300)     # 990
    over = two - RATING_W                       # 90
    room = rest_room(FITTED_CPU, TWO_600)       # 50
    spare = RATING_W - one                      # 510
    idle_one = sum(_IDLE_ONE)                   # 120
    idle_two = sum(_IDLE_TWO)                   # 135
    return [
        _state(
            0, "off", "Under the desk, switched off",
            L(
                novice=(
                    "This is a tower computer for heavy work, standing under a "
                    "desk, plugged in and switched off. When it was ordered, "
                    "its buyer picked three things from Dell's lists that "
                    "matter for this story. The processor, the chip that runs "
                    "programs: Dell's list prints 250 watts beside the one "
                    "chosen. The graphics card, a separate board that does "
                    "the heavy picture and AI calculation: Dell's list prints "
                    "600 watts beside it. And the power supply, the box that "
                    f"feeds them both: the largest of three, {RATING_W:,} "
                    "watts. Nothing is drawing power yet. Keep an eye on two "
                    "sums as the story goes on: what the machine is using, "
                    "and what an order would add up to on paper."
                ),
                plain=(
                    "A Dell Pro Precision 9 T2 tower, plugged in and off. It "
                    "was ordered with an Intel Xeon 658X processor (250 W on "
                    "Dell's processor list), one NVIDIA RTX PRO 6000 "
                    "Blackwell graphics card (listed by Dell as 600W) and the "
                    f"{RATING_W:,} W power supply, the largest of the three "
                    "Dell offers (500, 750 and 1,500 W). The supply's rating "
                    "is the ceiling for everything inside added together. "
                    "The page keeps two sums: the watts the machine draws at "
                    "each step, and the watts a build adds up to at its "
                    "listed figures."
                ),
                standard=(
                    "A Pro Precision 9 T2 (PW9T2260), plugged in and off: "
                    "Xeon 658X, one RTX PRO 6000 Blackwell and the 1,500 W "
                    "supply. Dell's US page prints 250 W beside the "
                    "processor and \"(600W)\" beside the card, and lists "
                    "three supplies, 500, 750 and 1,500 W, with 750 W "
                    "selected by default. This trace keeps two ledgers "
                    "against the one rating. The running ledger is what the "
                    "machine draws: processor + cards + everything else. The "
                    "paper ledger is what a build sums to at its listed "
                    f"maxima plus a {REST_W} W allowance for the rest (this "
                    f"twin's estimate): {one} W for this build. The running "
                    "ledger never passes the rating. The paper one will, "
                    "once."
                ),
                technical=(
                    "Soft-off. PW9T2260: Xeon 658X (250 W, Dell's list), "
                    "RTX PRO 6000 Blackwell (600 W), 1500 W supply; 500 and "
                    "750 W (default) also listed. Two ledgers per step: dc = "
                    "cpu + cardA + cardB + rest with over constrained to 0; "
                    f"paper = listed maxima + {REST_W} W allowance (estimate) "
                    f"= {one} W here. Standby draw not modelled."
                ),
                expert=f"Off. 658X / RTX PRO 6000 600 W / 1500 W. Paper sum {one} W; running ledger zeroed.",
            ),
            [], (0, 0, 0, 0), ONE_600, ONE_600, 0,
        ),
        _state(
            1, "idle", "Idle at the desktop",
            L(
                novice=(
                    "The machine is switched on and waiting at the desktop. "
                    "The processor is barely working, the graphics card is "
                    "holding a still picture, and the whole machine uses "
                    f"about {idle_one} watts, less than a tenth of what the "
                    "power supply could give. That figure is this twin's "
                    "guess at a quiet machine; Dell publishes none. Idling "
                    "tells you nothing about which supply a machine needs. "
                    "The smallest one would do for this."
                ),
                plain=(
                    f"On and idle: about {idle_one} W of DC load (this twin's "
                    f"estimate), {round(100 * idle_one / RATING_W)}% of the "
                    f"{RATING_W:,} W rating. All three supplies Dell lists "
                    "would carry an idle machine, so idle draw says nothing "
                    "about which supply a build needs. The sum that sizes a "
                    "supply is the one where the big parts are busy "
                    "together."
                ),
                standard=(
                    f"Idle at the desktop: about {idle_one} W DC "
                    f"(illustrative), {round(100 * idle_one / RATING_W)}% of "
                    f"the rating, {RATING_W - idle_one:,} W unused. The 500 W "
                    "supply would carry this step as easily as the 1,500 W "
                    "one. The supplies separate only when the processor and "
                    "the card work at once, which is the next step and the "
                    "one the paper ledger already describes."
                ),
                technical=(
                    f"Idle: dc ~{idle_one} W (illustrative), "
                    f"{round(100 * idle_one / RATING_W)}% load. Any listed "
                    "supply carries it; sizing is decided by the concurrent "
                    "maximum, not by idle."
                ),
                expert=f"Idle ~{idle_one} W DC. Supplies indistinguishable here.",
            ),
            list(_ONE), _IDLE_ONE, ONE_600, ONE_600, 60,
        ),
        _state(
            2, "render", f"The evening's render: {one} W of {RATING_W:,} W",
            L(
                novice=(
                    "In the evening someone starts a long job: turning a 3D "
                    "scene into finished pictures, called rendering. The "
                    "graphics card does most of it and runs at its full 600 "
                    "watts. The processor feeds it and is counted at the 250 "
                    "watts Dell's list gives for it. Add about 140 watts for "
                    "everything else (memory, drives, the main board and the "
                    f"fans; that part is this twin's estimate) and you get "
                    f"{one} watts. The supply can give {RATING_W:,}, so "
                    f"{spare} watts are left over, about a third. The job "
                    "runs for three hours like this. The standard 750 watt "
                    "supply could not have run it: this sum is a third more "
                    "than it can give."
                ),
                plain=(
                    "A render runs for the evening. The card is at its "
                    "listed 600 W and the processor is counted at its listed "
                    f"250 W. With a {REST_W} W allowance for memory, drives, "
                    "board and fans (this twin's estimate) the DC load is "
                    f"{one} W: {round(100 * one / RATING_W)}% of the "
                    f"{RATING_W:,} W supply, with {spare} W spare. On the "
                    "750 W supply Dell selects by default the same sum would "
                    "be 132% of the rating, so a 600 W card means the "
                    "1,500 W supply. That holds with the smallest processor "
                    "too: 150 W plus 600 W is already 750 W before anything "
                    "else is counted."
                ),
                standard=(
                    f"The render: {CPU_W} W of processor, {BIG_CARD_W} W of "
                    f"card and {REST_W} W for the rest make {one} W, "
                    f"{round(100 * one / RATING_W)}% of the rating, with "
                    f"{spare} W spare. This is the sizing case, both parts "
                    "at their listed figures at once, held for three hours. "
                    "The processor figure is the one Dell's list prints; "
                    "Intel's turbo limits above it were not read and are not "
                    "modelled. Against the 750 W default the same sum is "
                    "132%, and the 600 W card alone leaves a 150 W processor "
                    "nothing: 750 W exactly, before memory or a fan. So this "
                    "card needs the largest supply with any processor Dell "
                    "lists. About a third of that supply is still unused, "
                    "which is where a second card would have to fit."
                ),
                technical=(
                    f"Render, held ~3 h (illustrative): cpu {CPU_W} (Dell's "
                    f"listed figure) + card {BIG_CARD_W} (listed) + rest "
                    f"{REST_W} (estimate) = {one} W DC, "
                    f"{round(100 * one / RATING_W)}% load, headroom {spare} W, "
                    "over 0. Same sum on 750 W: 132%. Bare 150 + 600 = 750 W, "
                    "so the 600 W card needs the 1500 W unit with every "
                    "listed CPU. Turbo above the listed watts not modelled."
                ),
                expert=f"Render {CPU_W} + {BIG_CARD_W} + {REST_W} = {one} W on 1500 W: 66%, {spare} W spare. 750 W: 132%.",
            ),
            list(_ONE_LOADED), (CPU_W, BIG_CARD_W, 0, REST_W), ONE_600, ONE_600, 10860,
            cycle_cost=6,
        ),
        _state(
            3, "ask", "The job ends, and the buyer wants a second card",
            L(
                novice=(
                    "The job finishes and the machine goes quiet again. The "
                    "work is growing, though, and its owner wants twice the "
                    "graphics power in the next machine: two cards instead "
                    f"of one. There were {spare} watts left over during the "
                    "render, and the card uses 600. So will a second one "
                    "fit? The next two steps do that sum on paper, the way "
                    "you would on the order page, before anything is bought. "
                    "The machine itself just idles while we work it out."
                ),
                plain=(
                    f"The render ends and the draw falls back to about "
                    f"{idle_one} W. The buyer now wants a second card for "
                    "the next order: twice the graphics memory, 192 GB "
                    f"instead of 96 GB. The render left {spare} W unused and "
                    "the card is listed at 600 W, so the question is "
                    "whether a second one fits under the same 1,500 W "
                    "supply. The next two steps weigh two answers on paper. "
                    "The running machine is unchanged while they do."
                ),
                standard=(
                    f"Back to idle, about {idle_one} W. The buyer wants a "
                    "second card: 192 GB of graphics memory across two "
                    "cards where one gives 96 GB. Two things are known from "
                    f"the last step: the supply had {spare} W spare, and the "
                    "card is 600 W. The next two steps put two builds on the "
                    "paper ledger, the way the order page would be read, "
                    "while the machine itself stays as it is. Dell's "
                    "graphics list is the evidence to check the sums "
                    "against: it names every single, pair and triple Dell "
                    "will build."
                ),
                technical=(
                    f"Idle ~{idle_one} W. Requirement: 2 cards, 192 GB. "
                    f"Headroom at the sizing case was {spare} W; the card is "
                    "600 W. Next: two candidate builds on the paper ledger "
                    "(running ledger unchanged), checked against Dell's "
                    "listed graphics options."
                ),
                expert=f"Idle. Wanted: second card. {spare} W spare vs 600 W card. Two paper builds follow.",
            ),
            list(_ONE), _IDLE_ONE, ONE_600, ONE_600, 10900,
        ),
        _state(
            4, "second-600",
            f"A second 600 W card: {two:,} W against the {RATING_W:,} W supply",
            L(
                novice=(
                    "First try: simply add a second card like the first. On "
                    "paper that is 250 watts of processor, 600 and 600 for "
                    "the two cards, and about 140 for everything else: "
                    f"{two:,} watts. The biggest power supply Dell offers "
                    f"for this tower gives {RATING_W:,}. The sum is {over} "
                    "watts too many. Even if you forget the 140 watt "
                    "estimate, the processor and the two cards alone come to "
                    f"1,450 watts, which leaves {room} watts for the memory, "
                    "the drives, the main board and every fan. Now look at "
                    "Dell's list of graphics choices. It offers this card "
                    "once. It does not offer it twice. Nothing was built and "
                    "nothing was overloaded: the order page simply has no "
                    "such line."
                ),
                plain=(
                    "On paper, a second 600 W card: 250 W + 600 W + 600 W + "
                    f"{REST_W} W = {two:,} W, which is {over} W more than "
                    f"the {RATING_W:,} W supply can deliver (106% of its "
                    "rating). Take the estimated allowance away and the "
                    "listed figures alone are 1,450 W, leaving "
                    f"{room} W for memory, drives, board and fans. Dell's "
                    "graphics list offers the RTX PRO 6000 (600W) as a "
                    "single card and has no dual entry for it. The sum shows "
                    "a reason the supply would give. It does not prove that "
                    "the supply is Dell's only reason."
                ),
                standard=(
                    f"The paper ledger for a second 600 W card: {CPU_W} + "
                    f"{2 * BIG_CARD_W:,} + {REST_W} = {two:,} W against "
                    f"{RATING_W:,} W, {over} W over. The {REST_W} W is this "
                    "twin's estimate, so read the result without it: Dell's "
                    f"listed {CPU_W} W and two listed 600 W cards are 1,450 "
                    f"W, which leaves {room} W of the largest supply for "
                    "memory, drives, the board and every fan. Dell's "
                    "graphics list has no pair of 600 W cards, and this is "
                    "the step that shows why the supply alone would be "
                    "enough to leave it out. Two cautions. With the 150 W "
                    "Xeon 634 the same sum is 1,490 W, 10 W inside the "
                    "rating with no margin, so the supply explains the gap "
                    "for five of the six processors and not cleanly for the "
                    "smallest. And Dell does not state its reason: slot "
                    "spacing, cabling or airflow could each rule the pair "
                    "out as well."
                ),
                technical=(
                    f"Paper: {CPU_W} + 2 x {BIG_CARD_W} + {REST_W} = {two} W "
                    f"vs {RATING_W} W: over {over} W, 106%. Without the "
                    f"allowance: 1450 W, {room} W left for everything else. "
                    "Not on Dell's list (single 600 W only). By processor "
                    "the totals run 1490 (634, 10 W inside) to 1590 W "
                    "(658X): over for five of six. Sufficient explanation, "
                    "not shown to be Dell's; slots, connectors and airflow "
                    "are not modelled. Running ledger unchanged."
                ),
                expert=f"Paper: {CPU_W} + 1200 + {REST_W} = {two} W > {RATING_W} W by {over}. Bare 1450, {room} W left. Unlisted.",
            ),
            _BASE + ["cpu", "card-a", "card-b", "gpu-cables"], _IDLE_ONE, ONE_600, TWO_600, 11200,
            cycle_cost=3,
        ),
        _state(
            5, "dual-max-q",
            f"Two 300 W Max-Q cards: {pair} W, and Dell lists the pair",
            L(
                novice=(
                    "Second try. Dell's list does have a line for two of "
                    "these cards, in a different version called Max-Q, and "
                    "it prints the power beside it: 300 watts each. That is "
                    "half. Do the sum again: 250 for the processor, 300 and "
                    f"300 for the cards, about 140 for the rest: {pair} "
                    "watts. That is the very same total as the one big card "
                    f"today, and it leaves the same {spare} watts spare. So "
                    "the list reads like the sum. One card at 600 watts, or "
                    "two at 300, but never two at 600. In fact no line on "
                    "Dell's list puts more than 600 watts of graphics cards "
                    "in this tower, however many cards it names."
                ),
                plain=(
                    "Dell's list has a pair: \"Dual NVIDIA RTX PRO 6000 "
                    "Blackwell Max-Q Workstation Edition (300W)\". Each "
                    "Max-Q card has the same 96 GB of memory and half the "
                    f"power. On paper: 250 W + 300 W + 300 W + {REST_W} W = "
                    f"{pair} W, exactly the sum for one 600 W card, with "
                    f"{spare} W spare on the 1,500 W supply. Across the "
                    "whole list the pattern holds: every pair and triple "
                    "Dell names adds up to 600 W of cards or less."
                ),
                standard=(
                    f"The pair Dell does list: two RTX PRO 6000 Blackwell "
                    f"Max-Q cards, printed as (300W). {CPU_W} + "
                    f"{2 * PAIR_CARD_W} + {REST_W} = {pair} W, "
                    f"{round(100 * pair / RATING_W)}% of the rating, "
                    f"{spare} W spare: the same paper sum as one 600 W card. "
                    "The menu's shape follows from that. Singles go up to "
                    "600 W; pairs stop at 300 W a card (Max-Q, or the RTX "
                    "PRO 5000); the one triple of large cards is three RTX "
                    "PRO 4000 at 145 W each. No listed option holds more "
                    "than 600 W of cards, and with the 250 W processor "
                    "every one fits the 1,500 W supply at 66% or less. "
                    "NVIDIA describes the Max-Q as a 300 W card built so "
                    "that several fit one system. A third of the supply "
                    "left unused is not waste here: a graphics card can "
                    "draw above its rated power for brief moments, which "
                    "this twin does not model."
                ),
                technical=(
                    f"Paper: {CPU_W} + 2 x {PAIR_CARD_W} + {REST_W} = {pair} "
                    f"W, {round(100 * pair / RATING_W)}% load, headroom "
                    f"{spare} W; equal to the single 600 W build. Listed by "
                    "Dell with (300W) printed. menu_check: max listed card "
                    "sum 600 W; every listed option fits 1500 W at <= 66% "
                    "with the 658X. Transients above board power not "
                    "modelled."
                ),
                expert=f"Paper: {CPU_W} + 600 + {REST_W} = {pair} W, 66%. Listed. No option exceeds 600 W of cards.",
            ),
            _BASE + ["cpu", "card-a", "card-b", "gpu-cables"], _IDLE_ONE, ONE_600, TWO_300, 11500,
            cycle_cost=3,
        ),
        _state(
            6, "pair-idle", "The tower Dell sells with the pair, idle",
            L(
                novice=(
                    "So the next machine is ordered the way Dell's list "
                    "allows: the same tower, the same processor, the same "
                    f"{RATING_W:,} watt supply, and two Max-Q cards side by "
                    "side. Here it is, switched on and waiting. Two resting "
                    "cards use a little more than one did, so the machine "
                    f"idles at about {idle_two} watts (this twin's estimate "
                    "again). Both card positions in the drawing are now "
                    "filled."
                ),
                plain=(
                    "The next order follows the list: the same tower with "
                    "two RTX PRO 6000 Max-Q cards on the 1,500 W supply. At "
                    f"idle it draws about {idle_two} W (this twin's "
                    "estimate), a little more than the single-card machine "
                    "because two cards are resting where there was one. The "
                    "counters now show two 300 W cards and no 600 W card."
                ),
                standard=(
                    "The tower as Dell sells it with the pair: Xeon 658X, "
                    "1,500 W supply, two Max-Q cards. Idle is about "
                    f"{idle_two} W (illustrative), "
                    f"{round(100 * idle_two / RATING_W)}% of the rating. The "
                    "running ledger now has two card terms where it had "
                    "one, and the paper ledger shows this build's own sum, "
                    f"{pair} W. Dell's page lists the cards and does not say "
                    "which slots they occupy; the drawing shows two card "
                    "positions and makes no claim about slot numbers."
                ),
                technical=(
                    f"Pair build, idle: dc ~{idle_two} W (illustrative), "
                    f"{round(100 * idle_two / RATING_W)}% load. cards_300w = "
                    f"2, cards_600w = 0. Paper = {pair} W. Slot assignment "
                    "for multi-card options is not stated on the pages read."
                ),
                expert=f"Pair build idle ~{idle_two} W. 2 x 300 W installed; paper {pair} W.",
            ),
            list(_TWO), _IDLE_TWO, TWO_300, TWO_300, 11800,
        ),
        _state(
            7, "pair-render", f"The same render on the pair: {pair} W again",
            L(
                novice=(
                    "The same evening job, on the new machine. Each card "
                    "runs at its full 300 watts, the processor is counted "
                    "at 250, and the rest takes about 140. The total is "
                    f"{pair} watts, exactly what the first machine drew "
                    "with one card, and the supply again has "
                    f"{spare} watts to spare. Two cards are working and the "
                    "power supply cannot tell the difference. Whether two "
                    "half-power cards finish the job sooner than one "
                    "full-power card depends on the software, and this twin "
                    "does not claim either way."
                ),
                plain=(
                    "The render again, on two cards: 250 W + 300 W + 300 W "
                    f"+ {REST_W} W = {pair} W, {round(100 * pair / RATING_W)}"
                    f"% of the supply with {spare} W spare. The ledger total "
                    "is identical to the single 600 W card's. What changes "
                    "is on the other side of it: two cards and 192 GB of "
                    "graphics memory for the same watts. How the job's "
                    "speed compares is a question about the software and "
                    "the cards, which this twin does not model."
                ),
                standard=(
                    f"The pair at load: {CPU_W} + {PAIR_CARD_W} + "
                    f"{PAIR_CARD_W} + {REST_W} = {pair} W, "
                    f"{round(100 * pair / RATING_W)}% of the rating, "
                    f"headroom {spare} W, over 0. Term for term the supply "
                    "sees the render it saw with one 600 W card. The buyer "
                    "got the second card by halving each card's power, and "
                    "the supply did not have to grow, which it could not: "
                    "1,500 W is the largest Dell lists for this tower. "
                    "Relative render speed is not modelled; NVIDIA "
                    "publishes the two cards' power, and this twin uses "
                    "nothing else about them."
                ),
                technical=(
                    f"Pair render, held ~3 h (illustrative): {CPU_W} + 2 x "
                    f"{PAIR_CARD_W} + {REST_W} = {pair} W DC, "
                    f"{round(100 * pair / RATING_W)}% load, headroom "
                    f"{spare} W, over 0. Equal to the single-card sizing "
                    "case. Performance per card not modelled."
                ),
                expert=f"Pair render {CPU_W} + 600 + {REST_W} = {pair} W, 66%, {spare} W spare. Same as one 600 W card.",
            ),
            list(_TWO_LOADED), (CPU_W, PAIR_CARD_W, PAIR_CARD_W, REST_W), TWO_300, TWO_300, 22600,
            cycle_cost=4,
        ),
        _state(
            8, "done", "The job ends: the list and the sum agree",
            L(
                novice=(
                    "The job finishes and the machine rests. Look back at "
                    "what happened. Neither machine ever asked its power "
                    f"supply for more than it could give: the most was "
                    f"{one} watts of {RATING_W:,}. The only sum that went "
                    f"over, {two:,} watts, was on paper, for an order Dell "
                    "does not take. You can read that limit straight off "
                    "the order page without opening the case: the biggest "
                    "card is sold alone, and pairs are sold at half the "
                    "power. The supply is a good enough reason for that. "
                    "Dell does not say it is the reason."
                ),
                plain=(
                    f"The render ends and the draw falls to about {idle_two} "
                    "W. Over the whole story the running ledger never "
                    f"passed the rating: its highest was {one} W, on both "
                    f"machines. The paper ledger passed it once, at {two:,} "
                    "W, for the pair of 600 W cards Dell does not list. The "
                    "option list and the arithmetic agree. That makes the "
                    "supply a sufficient explanation for the list, not a "
                    "confirmed one."
                ),
                standard=(
                    f"Done, back to about {idle_two} W. Across the trace the "
                    f"rating was {RATING_W:,} W on every step, the running "
                    f"load peaked at {one} W twice and over budget stayed "
                    f"at zero. The paper ledger read {one}, {two:,} and "
                    f"{pair} W for the three builds weighed, and the one "
                    "that passes the rating is the one missing from Dell's "
                    "list. The table beside the map repeats the sum for "
                    "all twenty listed options. What stays unconfirmed is "
                    f"the {REST_W} W allowance and Dell's actual rule, "
                    "which the pages read do not state."
                ),
                technical=(
                    f"Done: idle ~{idle_two} W. Trace-wide: rating "
                    f"{RATING_W} W constant; max dc {one} W (two steps); "
                    f"over = 0 throughout. Paper sums {one} / {two} / "
                    f"{pair} W; only the unlisted build exceeds the rating. "
                    f"Estimates: {REST_W} W allowance, idle figures, "
                    "timings."
                ),
                expert=f"Done. Max dc {one} W; over 0. Paper {one}/{two}/{pair} W; only the unlisted pair is over.",
            ),
            list(_TWO), _IDLE_TWO, TWO_300, TWO_300, 22640,
        ),
    ]
