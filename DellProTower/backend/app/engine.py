"""The Dell Pro Tower's build trace: a pure function of one order.

``simulate(cpu, card, supply)`` returns the whole trace as plain data. An
accepted order runs ``pick -> supply -> post -> idle -> office -> full``; a
refused one stops at ``pick -> supply -> refused`` and never draws a watt.

The numbers come from ``budget.py``. On every step the five ledger rows sum to
``dc_watts``, ``wall_watts - dc_watts`` is ``supply_heat_watts``, and
``over_budget_watts`` is zero. The shares of each part's power that a step
draws (``SHARES``) and the times are estimates.

Pure: no I/O, no clock, no randomness.
"""

from __future__ import annotations

from . import budget as b
from .leveling import L
from .models import (
    BuildState,
    CurvePoint,
    FitRow,
    LedgerPart,
    OrderEcho,
    RegionOverride,
    Verdict,
)

PHASES = ["pick", "supply", "post", "idle", "office", "full"]
REFUSED_PHASES = ["pick", "supply", "refused"]

#: Share of each part's full-load figure a step draws: processor, card, board,
#: memory, drive. Estimates; Dell publishes no per-activity power for this box.
SHARES: dict[str, tuple[float, float, float, float, float]] = {
    "post": (0.5, 0.2, 0.6, 0.5, 0.5),
    "idle": (0.12, 0.1, 0.4, 0.3, 0.25),
    "office": (0.4, 0.2, 0.5, 0.5, 0.5),
    "full": (1.0, 1.0, 1.0, 1.0, 1.0),
}

#: Illustrative clock, seconds since the order was written down.
ELAPSED = {"pick": 0, "supply": 1, "refused": 2, "post": 6, "idle": 40, "office": 640, "full": 4240}
CYCLE_COST = {"pick": 1, "supply": 1, "refused": 1, "post": 1, "idle": 2, "office": 4, "full": 6}

#: The card whose full-load order the 180 W supply refuses; the what-if the
#: supply step quotes.
BIG_CARD = "rtx-5060"


def ledger(cpu: str, card: str, phase: str) -> tuple[int, int, int, int, int]:
    """The five rows at one phase, in whole tenths of a watt."""
    full = (
        b.CPUS[cpu].dc_watts, b.CARDS[card].dc_watts,
        b.REST["board"].dc_watts, b.REST["memory"].dc_watts, b.REST["drive"].dc_watts,
    )
    if phase not in SHARES:
        return (0, 0, 0, 0, 0)
    return tuple(b.tenths(w * s) for w, s in zip(full, SHARES[phase]))  # type: ignore[return-value]


def dc_w(cpu: str, card: str, phase: str) -> float:
    return sum(ledger(cpu, card, phase)) / 10


def _active(card: str, phase: str) -> list[str]:
    gpu = [] if card == "integrated" else ["gpu", "pcie-x16"]
    return {
        "pick": ["cpu", "ddr5", "m2", "board", *gpu],
        "supply": ["ac-inlet", "psu"],
        "refused": ["psu"],
        "post": ["ac-inlet", "psu", "cpu", "ddr5", "board"],
        "idle": ["ac-inlet", "psu", "cpu", "board"],
        "office": ["ac-inlet", "psu", "cpu", "ddr5", "m2", "board", *gpu],
        "full": ["ac-inlet", "psu", "cpu", "cpu-cooler", "sys-fan", "ddr5", "m2", "board", *gpu],
    }[phase]


def _g(x: float) -> str:
    return f"{x:g}"


def _short(card: str) -> str:
    """A card's name without its memory size."""
    return b.CARDS[card].name.split(",")[0]


def _refused_cards(cpu: str, supply: str) -> list[str]:
    return [c for c in b.CARDS if not b.fits(cpu, c, supply)]


# --- prose -------------------------------------------------------------------


def _pick(cpu: str, card: str, supply: str) -> tuple[str, str]:
    c, k = b.CPUS[cpu], b.CARDS[card]
    planned = _g(b.planned_dc_w(cpu, card))
    rest = _g(b.REST_W)
    cw, kw = _g(c.dc_watts), _g(k.dc_watts)
    dells = c.source == "dell"
    cpu_n = f"is rated by Dell at {cw} watts" if dells else f"is estimated at {cw} watts"
    cpu_p = "Dell's figure" if dells else "an estimate"
    cpu_s = "Dell" if dells else "an estimate"
    cpu_t = "Dell" if dells else "estimate"
    if card == "integrated":
        card_n = "There is no graphics card in this order, so the card's line is 0 watts."
        card_s = "No card is ordered, so its row is 0 W."
        card_t = "card 0 W (integrated)"
    else:
        tag = {"maker": "its maker's figure", "estimate": "an estimate"}[k.source]
        card_n = f"The graphics card, the {_short(card)}, is listed at {kw} watts ({tag})."
        card_s = f"The {_short(card)} is {kw} W ({tag})."
        card_t = f"card {kw} W ({k.source})"
    return "The order, added up", L(
        novice=(
            f"Before anything is switched on, add up what the parts in this order use when they are busy. "
            f"The processor, an {c.name}, {cpu_n}. {card_n} Everything else, which is "
            f"the circuit board, the memory, the drive and the fans, is guessed at {rest} watts because Dell "
            f"publishes no figure for it. Together that is {planned} watts. This is power inside the "
            "computer, after the supply has converted it, and it is the number the supply has to be able to "
            "give."
        ),
        plain=(
            f"The order at its busiest, before power-on. The {c.name} is {cw} W, {cpu_p}. {card_s} "
            f"Board, memory, drive and fans are an estimate of {rest} W. The total is {planned} W of DC "
            "power, which is what the supply must be able to deliver."
        ),
        standard=(
            f"The order at full load: {c.name} at its {cw} W base power ({cpu_s}). {card_s} Board, memory, "
            f"drive and fans are estimated at {rest} W. The sum is {planned} W DC. The "
            "processor is held at base power because Dell does not publish its turbo limits in this chassis."
        ),
        technical=(
            f"Planned DC = cpu {cw} W ({cpu_t}, base power) + {card_t} + rest {rest} W (estimate: board 25, "
            f"memory 6, drive 4) = {planned} W. Turbo excluded: Dell's PL2 for this chassis is unpublished."
        ),
        expert=f"Planned DC {planned} W = {cw} + {kw} + {rest}. CPU at base power.",
    )


def _supply(cpu: str, card: str, supply: str) -> tuple[str, str]:
    s = b.SUPPLIES[supply]
    k = b.CARDS[card]
    v = b.verdict(cpu, card, supply)
    planned, rated = _g(v.planned_w), s.rated_w
    allow = _g(b.card_allowance_w(cpu, supply))
    kw = _g(k.dc_watts)
    big = b.CARDS[BIG_CARD]
    kn, bn = _short(card), _short(BIG_CARD)
    big_planned = _g(b.planned_dc_w(cpu, BIG_CARD))
    if isinstance(v, b.Refused):
        short = _g(v.short_by_w)
        o = b.SUPPLIES[b.other(supply)]
        return "The supply refuses the card", L(
            novice=(
                f"This order asks for {planned} watts and the {s.name} supply is rated to give {rated}. That is "
                f"{short} watts more than it has. After the processor and everything else, this supply has "
                f"{allow} watts left for a graphics card, and the {kn} needs {kw}. So the order is "
                f"refused here, on paper, before anything is plugged in. The same parts on the {o.name} "
                "supply would be accepted."
            ),
            plain=(
                f"{planned} W is asked of a supply rated {rated} W, which is {short} W too much. The supply "
                f"leaves {allow} W for a card and the {kn} needs {kw} W. The order is refused. On the "
                f"{o.name} supply it fits."
            ),
            standard=(
                f"The {s.name} supply is asked for {planned} W against a {rated} W rating: {short} W short. "
                f"It leaves {allow} W for a card and the {kn} is {kw} W, so the twin refuses the order. "
                f"The {o.name} supply carries it. This is the plain sum; Dell's own rule for which card needs "
                "which supply was not found."
            ),
            technical=(
                f"{planned} W > {rated} W: refused, {short} W short. Card allowance {allow} W < {kw} W. "
                f"Fits on {o.rated_w} W. Rule: planned DC <= rating (twin's; Dell's card-to-supply table not "
                "found)."
            ),
            expert=f"{planned} > {rated} W: refused by {short} W. Allowance {allow} W, card {kw} W.",
        )
    head = _g(v.headroom_w)
    refused = _refused_cards(cpu, supply)
    if card == "integrated":
        took_n = f"No card is ordered, so those {allow} watts are spare."
        took_s = f"No card is ordered, so the {allow} W is unused."
    else:
        took_n = f"The {kn} uses {kw} of them."
        took_s = f"The {kn} takes {kw} W of it."
    if refused:
        else_n = (
            f"The {bn}, at {_g(big.dc_watts)} watts, would not fit: the order would come to "
            f"{big_planned} watts, and this supply would refuse it. The 360 watt supply would accept it."
        )
        else_s = (
            f"The {bn} at {_g(big.dc_watts)} W would make the order {big_planned} W: refused here, "
            "accepted on the 360 W supply."
        )
        else_t = f"{BIG_CARD} ({_g(big.dc_watts)} W) -> {big_planned} W: refused on {rated}, fits on 360."
    else:
        else_n = (
            f"Every card in the catalog fits on this supply. Even the largest, the {bn} at "
            f"{_g(big.dc_watts)} watts, brings the order to {big_planned} watts out of {rated}."
        )
        else_s = (
            f"Every card in the catalog fits: the {bn} at {_g(big.dc_watts)} W makes "
            f"{big_planned} of {rated} W."
        )
        else_t = f"All cards fit; max {big_planned} of {rated} W ({BIG_CARD})."
    return "The supply picks the card", L(
        novice=(
            f"Now the supply is chosen: the {s.name}. It is rated to give {rated} watts and this order asks "
            f"for {planned}, so it is accepted with {head} watts to spare. Here is the part worth "
            f"remembering. Take away the processor and everything else, and this supply has {allow} watts "
            f"left for a graphics card. {took_n} {else_n} So choosing the supply is also choosing which "
            "cards the computer can ever carry."
        ),
        plain=(
            f"The {s.name} supply is rated {rated} W and the order asks for {planned} W, so it is accepted "
            f"with {head} W spare. After the processor and the rest, this supply has {allow} W for a card. "
            f"{took_s} {else_s}"
        ),
        standard=(
            f"The {s.name} supply is asked for {planned} W of its {rated} W: accepted, {head} W of headroom. "
            f"Less the processor and the rest it leaves {allow} W for a card. {took_s} {else_s} The supply "
            "is the option that decides the card."
        ),
        technical=(
            f"{planned} W <= {rated} W: accepted, headroom {head} W. Card allowance = {rated} - cpu - rest = "
            f"{allow} W; ordered card {kw} W. {else_t}"
        ),
        expert=f"{planned}/{rated} W, headroom {head} W. Card allowance {allow} W. {else_t}",
    )


def _refused(cpu: str, card: str, supply: str) -> tuple[str, str]:
    s = b.SUPPLIES[supply]
    return "Refused: nothing is powered on", L(
        novice=(
            f"The order stops here. A computer that needs more than its {s.name} supply can give is not "
            "built, so nothing is switched on and no power is drawn. That is why the over-budget counter "
            "reads zero even for this order: the mistake is caught on paper. Pick the larger supply or a "
            "smaller card and the story continues."
        ),
        plain=(
            f"The build is not made. Nothing powers on and no power is drawn from the {s.name} supply, so "
            "the over-budget counter stays at zero. Choose the other supply or a smaller card to continue."
        ),
        standard=(
            "A refused order powers nothing on: every draw is 0 W and the over-budget counter stays at "
            "zero. Change the supply or the card to see the build run."
        ),
        technical="Refused: no power-on, all rows 0 W, overBudgetWatts 0. Change supply or card.",
        expert="Refused. 0 W drawn.",
    )


def _running(cpu: str, card: str, supply: str, phase: str) -> tuple[str, str]:
    s, o = b.SUPPLIES[supply], b.SUPPLIES[b.other(supply)]
    dc = dc_w(cpu, card, phase)
    wall, heat = b.wall_w(dc, supply), b.supply_heat_w(dc, supply)
    eff = round(b.efficiency(dc, supply) * 100, 1)
    load = round(dc / s.rated_w * 100, 1)
    d, w, h = _g(dc), _g(wall), _g(heat)
    # Below 20 % load the efficiency is this twin's estimate: say so for
    # whichever of the two supplies is down there.
    own_est = b.estimated(dc, supply)
    mark = " (estimated)" if own_est else ""
    why = " Below 20% load 80 PLUS certifies nothing, so that efficiency is an estimate." if own_est else ""
    why_n = (" This load is under a fifth of the supply's rating, where its badge promises nothing, so the "
             "figure is an estimate.") if own_est else ""
    both = b.can_carry(dc, b.other(supply))
    if both:
        oe = " (estimated)" if b.other_estimated(dc, supply) else ""
        ow, oh = _g(b.wall_w(dc, b.other(supply))), _g(b.supply_heat_w(dc, b.other(supply)))
        diff = _g(abs(b.tenths(b.supply_heat_w(dc, b.other(supply))) - b.tenths(heat)) / 10)
        more = "more" if b.supply_heat_w(dc, b.other(supply)) > heat else "less"
        other_n = (
            f"The {o.name} supply would draw {ow} watts for the same work and keep {oh} as heat{oe}, "
            f"{diff} watts {more}."
        )
        other_s = f"On the {o.name} supply the same load is {ow} W at the wall and {oh} W of heat{oe}, {diff} W {more}."
        other_t = f"{o.rated_w} W unit: wall {ow} W, heat {oh} W{oe} ({more} by {diff} W)."
    else:
        other_n = f"The {o.name} supply could not carry this load at all."
        other_s = f"The {o.name} supply cannot carry this load."
        other_t = f"{o.rated_w} W unit: cannot carry {d} W."
    if phase == "post":
        return "Power on: firmware and memory check", L(
            novice=(
                f"The power button. For a few seconds the computer checks its memory and finds its drive. "
                f"The parts draw {d} watts between them. The supply pulls {w} watts from the wall socket to "
                f"provide that, and the {h} watts of difference stay inside the supply as heat. Every step "
                "from here shows the same three numbers: what the parts use, what the wall gives, and what "
                f"the supply keeps.{why_n}"
            ),
            plain=(
                f"Power on. The parts draw {d} W while the firmware checks memory and finds the drive. The "
                f"supply takes {w} W from the wall, and {h} W stays in the supply as heat.{why}"
            ),
            standard=(
                f"POST: {d} W DC, {load}% of the {s.name} supply's rating. At {eff}% efficiency that is {w} W "
                f"at the wall and {h} W left in the supply as heat.{why} The per-step shares are estimates."
            ),
            technical=f"POST: DC {d} W ({load}% load), eta {eff}%{mark}, wall {w} W, supply heat {h} W.",
            expert=f"POST {d} W DC, {w} W wall, {h} W heat{mark}.",
        )
    if phase == "idle":
        return "Idle at the desktop", L(
            novice=(
                f"The desktop is up and nothing is running. The parts draw only {d} watts, which is {load} "
                f"percent of what this supply can give. The 80 PLUS badge on a supply promises its "
                "efficiency from 20 percent of its rating upward, and says nothing below that, so the "
                f"efficiency used here, {eff} percent, is this page's estimate. With it, {w} watts come "
                f"from the wall and {h} stay in the supply. {other_n} At idle the two supplies are close."
            ),
            plain=(
                f"Idle: the parts draw {d} W, {load}% of the supply's rating. 80 PLUS grades certify nothing "
                f"below 20% load, so the {eff}% used here is an estimate. Wall {w} W, supply heat {h} W. "
                f"{other_s}"
            ),
            standard=(
                f"Idle is {d} W DC, {load}% of the rating and below the 20% where the 80 PLUS grade's first "
                f"certified point sits, so the {eff}% efficiency is an estimate: {w} W at the wall, {h} W in "
                f"the supply. {other_s} A larger supply idles at a smaller share of its rating, which is "
                "where a grade says least."
            ),
            technical=(
                f"Idle: DC {d} W, {load}% load (< 20%, uncertified), eta {eff}% (estimate), wall {w} W, heat "
                f"{h} W. {other_t}"
            ),
            expert=f"Idle {d} W DC at {load}%: eta estimated. Heat {h} W. {other_t}",
        )
    if phase == "office":
        return "Office work", L(
            novice=(
                f"Documents, mail and a browser. The parts draw {d} watts, the supply takes {w} from the "
                f"wall and keeps {h} as heat.{why_n} {other_n} A computer that spends its days at this "
                "kind of work repeats this small difference for hours every day."
            ),
            plain=(
                f"Office work draws {d} W. The supply takes {w} W from the wall and {h} W stays in it as "
                f"heat.{why} {other_s}"
            ),
            standard=(
                f"Office work: {d} W DC, {load}% of the rating, {eff}% efficient, {w} W at the wall and {h} W "
                f"in the supply.{why} {other_s}"
            ),
            technical=f"Office: DC {d} W ({load}%), eta {eff}%{mark}, wall {w} W, heat {h} W. {other_t}",
            expert=f"Office {d} W DC, heat {h} W{mark}. {other_t}",
        )
    head = _g((s.rated_w * 10 - b.tenths(dc)) / 10)
    # The gap between the supplies is mostly the grade and partly the share of
    # its rating each one works at (tests/test_budget.py splits it). With one
    # supply out of the running there is no gap to explain.
    if both:
        grade_n = (
            "Most of that gap is what the words Bronze and Platinum mean: less power wasted for the same "
            "work. The rest comes from how hard each supply is working for its size. "
        )
        grade_p = (
            "Most of the gap is the grade, Bronze or Platinum; the rest is how much of its rating each "
            "supply is using. "
        )
        grade_s = (
            "Most of that gap is the grade; the rest is the share of its rating each unit works at. "
        )
    else:
        grade_n = grade_p = grade_s = ""
    return "Full load: what stays in the supply", L(
        novice=(
            f"Everything in the order is working as hard as it can. The parts draw {d} watts, exactly the "
            f"sum worked out at the start, and the supply has {head} watts to spare. It takes {w} watts "
            f"from the wall and keeps {h} of them as heat. {other_n} {grade_n}The "
            "efficiency figures are the least each grade must reach, so a real supply may do a little "
            "better."
        ),
        plain=(
            f"Full load: the parts draw {d} W, the planned sum, with {head} W of headroom. Wall {w} W, "
            f"supply heat {h} W. {other_s} {grade_p}The "
            "efficiencies are the minimums each grade must meet."
        ),
        standard=(
            f"Full load is the planned {d} W, {load}% of the {s.name} supply, with {head} W of headroom. At "
            f"the grade's minimum of {eff}% that is {w} W at the wall and {h} W of heat in the supply. "
            f"{other_s} {grade_s}The curve is the 80 PLUS minimum at 115 V; a "
            "real unit may beat it."
        ),
        technical=(
            f"Full: DC {d} W ({load}%), headroom {head} W, eta {eff}% (80 PLUS {s.grade.capitalize()} minimum, 115 V, "
            f"interpolated), wall {w} W, heat {h} W. {other_t}"
        ),
        expert=f"Full {d} W DC, {head} W headroom, heat {h} W. {other_t}",
    )


# --- the trace ---------------------------------------------------------------


def _state(step: int, phase: str, cpu: str, card: str, supply: str, label: str, description: str) -> BuildState:
    rows = ledger(cpu, card, phase)
    dc10 = sum(rows)
    dc = dc10 / 10
    rated = b.SUPPLIES[supply].rated_w
    wall = b.wall_w(dc, supply)
    o = b.other(supply)
    carried = dc > 0 and b.can_carry(dc, o)
    return BuildState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=_active(card, phase),
        cpu_watts=rows[0] / 10,
        card_watts=rows[1] / 10,
        board_watts=rows[2] / 10,
        memory_watts=rows[3] / 10,
        drive_watts=rows[4] / 10,
        rest_watts=(rows[2] + rows[3] + rows[4]) / 10,
        dc_watts=dc,
        planned_dc_watts=b.planned_dc_w(cpu, card),
        psu_rating_watts=rated,
        headroom_watts=(rated * 10 - dc10) / 10,
        over_budget_watts=max(0, dc10 - rated * 10) / 10,
        load_percent=round(dc / rated * 100, 1),
        efficiency_percent=round(b.efficiency(dc, supply) * 100, 1) if dc > 0 else 0.0,
        wall_watts=wall,
        supply_heat_watts=b.supply_heat_w(dc, supply),
        other_wall_watts=b.wall_w(dc, o) if carried else (0.0 if dc == 0 else None),
        other_supply_heat_watts=b.supply_heat_w(dc, o) if carried else (0.0 if dc == 0 else None),
        elapsed_seconds=ELAPSED[phase],
        cycle_cost=CYCLE_COST[phase],
    )


def simulate(cpu: str = b.DEFAULT_CPU, card: str = b.DEFAULT_CARD,
             supply: str = b.DEFAULT_SUPPLY) -> list[BuildState]:
    """The whole trace for one order."""
    accepted = b.fits(cpu, card, supply)
    phases = PHASES if accepted else REFUSED_PHASES
    out = []
    for i, phase in enumerate(phases):
        if phase == "pick":
            label, text = _pick(cpu, card, supply)
        elif phase == "supply":
            label, text = _supply(cpu, card, supply)
        elif phase == "refused":
            label, text = _refused(cpu, card, supply)
        else:
            label, text = _running(cpu, card, supply, phase)
        out.append(_state(i, phase, cpu, card, supply, label, text))
    return out


# --- what the page shows beside the trace --------------------------------------


def order_echo(cpu: str, card: str, supply: str) -> OrderEcho:
    return OrderEcho(
        cpu=cpu, card=card, supply=supply,
        cpu_name=b.CPUS[cpu].name, card_name=b.CARDS[card].name,
        supply_name=b.SUPPLIES[supply].name,
        other_supply_name=b.SUPPLIES[b.other(supply)].name,
    )


def verdict_model(cpu: str, card: str, supply: str) -> Verdict:
    v = b.verdict(cpu, card, supply)
    accepted = isinstance(v, b.Fits)
    return Verdict(
        fits=accepted,
        reason=(f"{v.planned_w:g} W of {v.rated_w} W: accepted, {v.headroom_w:g} W of headroom"
                if accepted else v.reason),
        planned_dc_watts=v.planned_w,
        psu_rating_watts=v.rated_w,
        card_allowance_watts=b.card_allowance_w(cpu, supply),
        short_by_watts=0.0 if accepted else v.short_by_w,
    )


def parts(cpu: str, card: str) -> list[LedgerPart]:
    """The order's rows at full load, each with its source tag."""
    c, k = b.CPUS[cpu], b.CARDS[card]
    rows = [
        LedgerPart(id="cpu", name=c.name, watts=c.dc_watts, source=c.source, note=c.note),
        LedgerPart(id="card", name=k.name, watts=k.dc_watts, source=k.source, note=k.note),
    ]
    rows += [LedgerPart(id=p.id, name=p.name, watts=p.dc_watts, source=p.source, note=p.note)
             for p in b.REST.values()]
    return rows


def matrix(cpu: str = b.DEFAULT_CPU, card: str = b.DEFAULT_CARD) -> list[FitRow]:
    """Every card with this processor, on both supplies, at full load."""
    rows = []
    for k in b.CARDS.values():
        planned = b.planned_dc_w(cpu, k.id)
        small, large = b.fits(cpu, k.id, b.SMALL), b.fits(cpu, k.id, b.LARGE)
        rows.append(FitRow(
            card_id=k.id, card_name=k.name, card_watts=k.dc_watts, source=k.source,
            listing=k.listing, needs_cable=k.needs_cable, planned_dc_watts=planned,
            fits_small=small, fits_large=large,
            wall_small_watts=b.wall_w(planned, b.SMALL) if small else None,
            heat_small_watts=b.supply_heat_w(planned, b.SMALL) if small else None,
            wall_large_watts=b.wall_w(planned, b.LARGE) if large else None,
            heat_large_watts=b.supply_heat_w(planned, b.LARGE) if large else None,
            ordered=k.id == card,
        ))
    return rows


#: DC loads the comparison curve is drawn at.
CURVE_LOADS = [*range(10, 181, 10), *range(210, 361, 30)]


def curve() -> list[CurvePoint]:
    """Both supplies' efficiency and heat across DC load."""
    out = []
    for dc in CURVE_LOADS:
        small = b.can_carry(dc, b.SMALL)
        out.append(CurvePoint(
            dc_watts=dc,
            small_efficiency_percent=round(b.efficiency(dc, b.SMALL) * 100, 2) if small else None,
            large_efficiency_percent=round(b.efficiency(dc, b.LARGE) * 100, 2),
            small_heat_watts=b.supply_heat_w(dc, b.SMALL) if small else None,
            large_heat_watts=b.supply_heat_w(dc, b.LARGE),
            small_estimated=b.estimated(dc, b.SMALL),
            large_estimated=b.estimated(dc, b.LARGE),
        ))
    return out


#: Width of the supply's block on the map, in map units per rated watt: the
#: 360 W block is drawn twice as wide as the 180 W one.
PSU_UNITS_PER_WATT = 20 / 180


def region_overrides(cpu: str, card: str, supply: str) -> list[RegionOverride]:
    """What the processor, card and supply blocks read for this order."""
    c, k, s = b.CPUS[cpu], b.CARDS[card], b.SUPPLIES[supply]
    allow = b.card_allowance_w(cpu, supply)
    return [
        RegionOverride(
            id="psu", label=f"{s.name} supply",
            description=(
                f"The {s.name} internal supply, one of the two Dell sells this tower with. With the "
                f"{c.name} and the 35 W estimated for everything else it leaves {allow:g} W for a "
                "graphics card. The block is drawn in proportion to its rating."
            ),
            w=round(s.rated_w * PSU_UNITS_PER_WATT, 2),
        ),
        RegionOverride(
            id="cpu", label=f"{c.name.replace('Intel ', '')} · {c.dc_watts:g} W",
            description=(
                f"{c.name}: {c.dc_watts:g} W. {c.note} The twin holds it at that base power; Dell does not "
                "publish the turbo limits it sets in this chassis."
            ),
        ),
        RegionOverride(
            id="gpu",
            label="No card fitted" if card == "integrated" else f"{k.name.split(',')[0]} · {k.dc_watts:g} W",
            description=(
                "No graphics card in this order: the displays run from the processor's integrated graphics."
                if card == "integrated" else
                f"{k.name}, {k.dc_watts:g} W. {k.note} Listing: {k.listing}."
            ),
        ),
    ]
