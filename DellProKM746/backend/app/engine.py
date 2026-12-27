"""Pure engine for the Dell Pro 7 Rechargeable Compact Keyboard and Mouse
(KM746) twin.

``simulate()`` returns the deterministic trace of one supercapacitor cell in
one keyboard: a full charge, three months of typing with the voltage falling
the whole way, the cut-off, a five-second charge and the day it buys, a year
in a drawer, a five-second charge that buys nothing, and a full charge. Same
purity rule as every twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock.

The story is a list of events run through the closed forms in ``cell.py``,
so every volt, joule and day is computed, not typed in, and the prose reads
its numbers from the same run. One ledger is closed on every step and
``tests/test_engine.py`` rebuilds each side of it independently:

    energy_in == delivered + converter_loss + leaked + usable + below_cutoff

What is Dell's and what is the twin's. Dell states three months for the
keyboard, five seconds of charge for a day, a USB-C charging port and a
charging current of 700 to 820 mA (product page, ``sources.json``). Dell
publishes no capacitance, voltage, leakage or draw. The cell here is the one
Dell's three months implies under the estimates in ``cell.CONSTANTS``, and
the charger is Dell's 820 mA read as current at a 5 V port. Each surface
that shows a number says so.
"""

from __future__ import annotations

from . import cell
from .leveling import L
from .models import CellFigures, CellState

#: The cell the trace runs on: implied by Dell's run time, not measured.
C_F = cell.keyboard_cell_f()
R_LEAK = cell.leak_resistance_ohm()
LOAD_W = cell.average_load_w()
#: Charger, under the port-current reading of Dell's 820 mA.
CHARGER_W = cell.charger_cell_w()
CHARGER_LIMIT_A = cell.charger_current_limit_a()

#: Days the keyboard lies unused in the drawer step.
DRAWER_DAYS = 365.0

#: The regions each kind of step lights.
CHARGE_PATH = ["usb-source", "usb-c", "charge-circuit"]
USE_PATH = ["boost", "keys", "controller", "radio", "receiver"]

_DAY = cell.SECONDS_PER_DAY


def cell_figures() -> CellFigures:
    return CellFigures(
        capacitance_f=C_F,
        v_max=cell.V_MAX,
        v_cut=cell.V_CUT,
        usable_full_j=cell.usable_j(C_F),
        usable_full_wh=cell.usable_j(C_F) / 3600.0,
        below_cutoff_full_j=cell.stranded_j(C_F, cell.V_MAX),
        load_uw=LOAD_W * 1e6,
        boost_eta=cell.BOOST_ETA,
        leak_kohm=R_LEAK / 1000.0,
        charger_w=CHARGER_W,
        charger_limit_a=CHARGER_LIMIT_A,
        day_j=cell.usable_j(C_F) / cell.KEYBOARD_CLAIM_DAYS,
    )


def _events() -> list[dict]:
    """The story as events: (kind, argument). Prose is attached afterwards,
    once the numbers it quotes exist."""
    return [
        dict(phase="full", event=("start", None), cost=1),
        dict(phase="typing", event=("use", 30.0), cost=2),
        dict(phase="typing", event=("use", 30.0), cost=2),
        dict(phase="cutoff", event=("use", 30.0), cost=3),
        dict(phase="turbo", event=("charge", cell.TURBO_SECONDS), cost=6),
        dict(phase="day", event=("use", 1.0), cost=2),
        dict(phase="drawer", event=("store", DRAWER_DAYS), cost=3),
        dict(phase="no-turbo", event=("charge", cell.TURBO_SECONDS), cost=4),
        dict(phase="recharge", event=("fill", None), cost=2),
    ]


def _run() -> list[dict]:
    """Run the events through the closed forms. Returns one row of numbers
    per step, with no prose."""
    v = cell.V_MAX
    start_j = cell.stored_j(C_F, v)
    charged = delivered = loss = leaked = 0.0
    seconds = 0.0
    rows: list[dict] = []
    for i, e in enumerate(_events()):
        kind, arg = e["event"]
        step_s = added = usable_added = 0.0
        mode = "in-use"
        duration = 1.0
        if kind == "start":
            pass
        elif kind == "use":
            # Typing at the average rate. The load stops at the cut-off.
            want = arg * _DAY
            run = min(want, cell.runtime_s(C_F, LOAD_W, cell.BOOST_ETA, R_LEAK, v))
            leaked += cell.leaked_j(C_F, v, run, LOAD_W, cell.BOOST_ETA, R_LEAK)
            delivered += LOAD_W * run
            loss += LOAD_W * run * (1.0 / cell.BOOST_ETA - 1.0)
            v = cell.voltage_after(C_F, v, run, LOAD_W, cell.BOOST_ETA, R_LEAK)
            if want - run > 1e-6:
                rest = want - run
                leaked += cell.leaked_j(C_F, v, rest, 0.0, cell.BOOST_ETA, R_LEAK)
                v = cell.voltage_after(C_F, v, rest, 0.0, cell.BOOST_ETA, R_LEAK)
            duration = want
        elif kind == "store":
            # Unused: asleep until the cut-off, then leakage alone.
            want = arg * _DAY
            asleep = min(want, cell.runtime_s(C_F, cell.SLEEP_W, cell.BOOST_ETA, R_LEAK, v))
            leaked += cell.leaked_j(C_F, v, asleep, cell.SLEEP_W, cell.BOOST_ETA, R_LEAK)
            delivered += cell.SLEEP_W * asleep
            loss += cell.SLEEP_W * asleep * (1.0 / cell.BOOST_ETA - 1.0)
            v = cell.voltage_after(C_F, v, asleep, cell.SLEEP_W, cell.BOOST_ETA, R_LEAK)
            rest = want - asleep
            leaked += cell.leaked_j(C_F, v, rest, 0.0, cell.BOOST_ETA, R_LEAK)
            v = cell.voltage_after(C_F, v, rest, 0.0, cell.BOOST_ETA, R_LEAK)
            duration = want
            mode = "stored"
        elif kind in ("charge", "fill"):
            # On the charger. Load and leakage over these seconds are left
            # out: at most a few millijoules against joules.
            step_s = (
                arg if kind == "charge"
                else cell.charge_time_s(C_F, v, cell.V_MAX, CHARGER_W, CHARGER_LIMIT_A)
            )
            v1 = (
                cell.charge(C_F, v, step_s, CHARGER_W, CHARGER_LIMIT_A)
                if kind == "charge" else cell.V_MAX
            )
            added = cell.stored_j(C_F, v1) - cell.stored_j(C_F, v)
            usable_added = cell.usable_added_j(C_F, v, v1)
            charged += added
            v = v1
            duration = step_s
            mode = "charging"
        else:
            raise ValueError(f"unknown event {kind!r}")

        powered = v > cell.V_CUT + 1e-9
        if mode == "in-use" and not powered:
            mode = "off"
        seconds += duration
        stored = cell.stored_j(C_F, v)
        below = cell.stranded_j(C_F, v)
        usable = stored - below
        energy_in = start_j + charged
        rows.append(dict(
            step=i, phase=e["phase"], kind=kind, mode=mode, powered=powered,
            cell_v=v, stored_j=stored, usable_j=usable, below_cutoff_j=below,
            days_left=cell.runtime_days(C_F, LOAD_W, cell.BOOST_ETA, R_LEAK, v),
            seconds_to_cutoff=cell.charge_time_s(C_F, v, cell.V_CUT, CHARGER_W, CHARGER_LIMIT_A),
            step_charge_s=step_s, step_added_j=added, step_usable_added_j=usable_added,
            start_j=start_j, charged_j=charged, energy_in_j=energy_in,
            delivered_j=delivered, converter_loss_j=loss, leaked_j=leaked,
            unaccounted_j=round(energy_in - delivered - loss - leaked - stored, 6) + 0.0,
            day=(seconds - 1.0) / _DAY, elapsed_ms=round(seconds * 1000.0),
            cycle_cost=e["cost"],
        ))
    return rows


def _active(row: dict) -> tuple[list[str], list[str]]:
    """Lit regions and the regions energy is moving through."""
    kind = row["kind"]
    if kind == "start":
        return ["cell", "cell-floor", "mouse"], []
    if row["mode"] == "charging":
        flow = [*CHARGE_PATH, "cell-floor"]
        if row["cell_v"] > cell.V_CUT + 1e-9:
            flow.append("cell")
        return list(flow), flow
    if row["mode"] == "in-use":
        flow = ["cell", *USE_PATH]
        return ["cell", "cell-floor", "leak", *USE_PATH], flow
    # Off at the cut-off, or stored below it: only the floor and the leak.
    return ["cell-floor", "leak"], []


def _n(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}"


def _prose(rows: list[dict]) -> list[tuple[str, str]]:
    """(label, description) for each step, quoting the run's own numbers."""
    full, m1, m2, cut, turbo, day, drawer, nothing, refill = rows
    fig = cell_figures()
    cap = _n(C_F)
    usable = _n(fig.usable_full_j)
    wh = _n(fig.usable_full_wh, 2)
    below = _n(fig.below_cutoff_full_j)
    below_pct = _n(100 * fig.below_cutoff_full_j / full["stored_j"])
    load = _n(fig.load_uw)
    port_w = _n(cell.USB_V * cell.KEYBOARD_CHARGE_A_MAX, 1)
    cell_w = _n(CHARGER_W, 1)
    turbo_j = _n(turbo["step_usable_added_j"], 1)
    turbo_days = _n(turbo["days_left"], 1)
    day_j = _n(turbo["usable_j"] - day["usable_j"], 1)
    no_leak = _n(cell.runtime_days(C_F, LOAD_W, cell.BOOST_ETA, None))
    drawer_v = _n(drawer["cell_v"], 2)
    short_j = _n(cut["below_cutoff_j"] - drawer["stored_j"])
    wait_s = _n(drawer["seconds_to_cutoff"])
    nothing_j = _n(nothing["step_added_j"])
    nothing_v = _n(nothing["cell_v"], 2)
    more_s = _n(nothing["seconds_to_cutoff"])
    refill_s = _n(refill["step_charge_s"])
    refill_min = _n(refill["step_charge_s"] / 60.0, 1)
    top_s = _n(refill["step_charge_s"] - nothing["seconds_to_cutoff"])

    return [
        (
            f"A full charge: {_n(full['cell_v'], 1)} V in the cell",
            L(
                novice=(
                    "This keyboard has no battery. It stores its energy in a "
                    "supercapacitor, a part that holds electric charge "
                    "directly, with no chemical reaction. Dell says a full "
                    "charge lasts the keyboard up to 3 months and publishes "
                    "nothing about the part itself, so this twin works "
                    f"backwards: a cell of about {cap} farads, charged to "
                    "2.7 volts, would last 90 days at the typing this twin "
                    "assumes. Every one of those numbers is the twin's "
                    f"estimate. Full, the cell holds about {usable} joules "
                    f"the keyboard can use, which is {wh} watt-hours. The "
                    "mouse has a cell of its own; this page follows the "
                    "keyboard's."
                ),
                plain=(
                    "The keyboard stores energy in a supercapacitor, not a "
                    "battery. Dell gives a run time of up to 3 months and no "
                    f"figures for the cell. The twin's estimate is a {cap} "
                    f"farad cell at 2.7 V with about {usable} joules "
                    f"({wh} Wh) the keyboard can use. The mouse has its own "
                    "cell and is not followed here."
                ),
                standard=(
                    "The keyboard runs on a supercapacitor. Dell states up "
                    "to 3 months per charge and publishes no capacitance or "
                    "voltage, so the cell here is the one that claim implies "
                    f"under the twin's estimates: about {cap} F, charged to "
                    f"2.7 V, with {usable} J ({wh} Wh) above a 1.0 V "
                    f"cut-off and {below} J below it that the electronics "
                    "cannot reach. The mouse has a cell of its own, which "
                    "the trace does not follow."
                ),
                technical=(
                    f"Full: 2.7 V on a fitted {cap} F cell (estimate). "
                    f"Usable above the 1.0 V cut-off {usable} J ({wh} Wh); "
                    f"{below} J below it. Dell states 3 months and no cell "
                    "data."
                ),
                expert=f"2.7 V, {cap} F fitted, {usable} J usable. Estimates.",
            ),
        ),
        (
            f"A month of typing: the voltage has fallen to {_n(m1['cell_v'], 2)} V",
            L(
                novice=(
                    "A month has passed. A battery would still show nearly "
                    "the voltage it started with. A capacitor does not: its "
                    "voltage falls steadily as it empties, and it has "
                    f"already dropped from 2.7 to {_n(m1['cell_v'], 2)} "
                    "volts. The keyboard's chips need a steady voltage, so a "
                    "small circuit called a boost converter sits between the "
                    "cell and the chips and lifts whatever the cell gives to "
                    "the level they need. The energy left is about "
                    f"{_n(m1['usable_j'])} joules of the {usable} it started "
                    f"with. About {_n(m1['leaked_j'])} joules have leaked "
                    "away inside the cell without doing any work. Every "
                    "figure here is the twin's estimate."
                ),
                plain=(
                    f"After a month the cell is at {_n(m1['cell_v'], 2)} V. "
                    "A capacitor's voltage falls as it empties, so a boost "
                    "converter lifts it to what the chips need. About "
                    f"{_n(m1['usable_j'])} of {usable} usable joules are "
                    f"left, and {_n(m1['leaked_j'])} joules have leaked "
                    "inside the cell. All estimates."
                ),
                standard=(
                    f"Thirty days in, the cell reads {_n(m1['cell_v'], 2)} V. "
                    "Stored energy goes as the square of the voltage, so the "
                    "voltage falls all the way down and a boost converter "
                    "holds the electronics' supply steady. Usable energy is "
                    f"{_n(m1['usable_j'])} J of {usable} J: more than a third "
                    "is gone in a third of the time, because the cell leaks "
                    f"fastest when it is fullest. Leakage so far is "
                    f"{_n(m1['leaked_j'])} J, on the twin's estimate of "
                    "10 µA at 2.7 V."
                ),
                technical=(
                    f"Day 30: {_n(m1['cell_v'], 2)} V, {_n(m1['usable_j'])} J "
                    f"usable, {_n(m1['leaked_j'])} J leaked. Load {load} µW "
                    "average through an 85% boost converter (estimates)."
                ),
                expert=(
                    f"Day 30: {_n(m1['cell_v'], 2)} V, {_n(m1['usable_j'])} J, "
                    f"leaked {_n(m1['leaked_j'])} J."
                ),
            ),
        ),
        (
            f"Two months in: {_n(m2['cell_v'], 2)} V, and a month still to run",
            L(
                novice=(
                    "Two months in, the cell has lost over a third of its "
                    f"voltage and reads {_n(m2['cell_v'], 2)} volts. That "
                    "sounds like plenty left, and it is not. The energy in a "
                    "capacitor depends on the voltage multiplied by itself, "
                    "so the top volts hold far more than the bottom ones. "
                    f"About {_n(m2['usable_j'])} joules remain for the "
                    "keyboard, under a third of a full charge. It is still "
                    "enough for the last month, because the leak inside the "
                    "cell slows down as the voltage falls. These are the "
                    "twin's estimates, not Dell's figures."
                ),
                plain=(
                    f"After two months the cell is at {_n(m2['cell_v'], 2)} V "
                    f"with about {_n(m2['usable_j'])} usable joules, under a "
                    "third of a full charge. Energy depends on voltage "
                    "squared, so the top volts hold the most. Leakage slows "
                    "as the voltage drops, and a month of typing is left. "
                    "Estimates."
                ),
                standard=(
                    f"Sixty days in: {_n(m2['cell_v'], 2)} V and "
                    f"{_n(m2['usable_j'])} J usable. The voltage has fallen "
                    "by 37% and the usable energy by 69%, which is the "
                    "square law at work. The last month costs fewer joules "
                    "than the first because leakage falls with the square of "
                    f"the voltage; {_n(m2['leaked_j'])} J have leaked so far. "
                    f"Days left at the average rate: {_n(m2['days_left'])}."
                ),
                technical=(
                    f"Day 60: {_n(m2['cell_v'], 2)} V, {_n(m2['usable_j'])} J "
                    f"usable, {_n(m2['leaked_j'])} J leaked, "
                    f"{_n(m2['days_left'])} days left."
                ),
                expert=(
                    f"Day 60: {_n(m2['cell_v'], 2)} V, {_n(m2['usable_j'])} J, "
                    f"{_n(m2['days_left'])} d left."
                ),
            ),
        ),
        (
            "Day 90: the cell reaches 1.0 V and the keyboard stops",
            L(
                novice=(
                    "On day 90 the cell is down to 1.0 volt. The boost "
                    "converter cannot work from less than that, so it shuts "
                    "off and the keyboard stops. The cell is not empty. "
                    f"About {below} joules are still inside it, and the "
                    "keyboard cannot use them. That sounds wasteful and is "
                    f"small: it is only about {below_pct}% of what a full "
                    "cell held. Over the three months the keys and the radio "
                    f"used about {_n(cut['delivered_j'])} joules, the "
                    f"converter lost about {_n(cut['converter_loss_j'])} as "
                    f"heat, and about {_n(cut['leaked_j'])} leaked away "
                    "inside the cell. Without that leak the same cell would "
                    f"have run about {no_leak} days. The 1.0 volt cut-off and every "
                    "joule here are the twin's estimates."
                ),
                plain=(
                    "On day 90 the cell reaches 1.0 V, the boost converter "
                    f"stops and the keyboard is off. About {below} joules "
                    f"stay in the cell out of reach, {below_pct}% of a full "
                    "cell. Of the energy that left, about "
                    f"{_n(cut['delivered_j'])} J ran the keyboard, "
                    f"{_n(cut['converter_loss_j'])} J was lost in the "
                    f"converter and {_n(cut['leaked_j'])} J leaked. With no "
                    f"leak the run would be about {no_leak} days. Estimates."
                ),
                standard=(
                    "Day 90, Dell's three months: the cell reaches the "
                    "twin's 1.0 V cut-off, the boost converter stops and the "
                    f"keyboard is off. {below} J remain below the cut-off, "
                    f"{below_pct}% of a full cell's energy, so the cut-off "
                    "costs little. The ledger for the run: "
                    f"{_n(cut['delivered_j'])} J to the electronics, "
                    f"{_n(cut['converter_loss_j'])} J lost in the converter, "
                    f"{_n(cut['leaked_j'])} J leaked. With no leakage the "
                    f"same cell would run about {no_leak} days, so leakage takes "
                    "about a sixth of that."
                ),
                technical=(
                    f"Day 90: 1.0 V, converter off. Below cut-off {below} J "
                    f"({below_pct}% of full). Delivered "
                    f"{_n(cut['delivered_j'])} J, converter "
                    f"{_n(cut['converter_loss_j'])} J, leaked "
                    f"{_n(cut['leaked_j'])} J. No-leak run {no_leak} days."
                ),
                expert=(
                    f"Cut-off, day 90. {below} J stranded. Leak "
                    f"{_n(cut['leaked_j'])} J: 90 of {no_leak} days."
                ),
            ),
        ),
        (
            "Five seconds on USB-C from the cut-off",
            L(
                novice=(
                    "The keyboard has just stopped, and its owner plugs in "
                    "the USB-C cable for five seconds. Dell says that is "
                    "enough for a full day. Here is why it can be. A "
                    "capacitor takes charge as fast as the charger can push "
                    "it, with no chemistry to wait for. Dell's table gives "
                    "the keyboard a charging current of up to 820 milliamps. "
                    "The twin reads that as current from a 5 volt USB port, "
                    f"which is about {port_w} watts, and assumes 85% of it "
                    f"reaches the cell. Five seconds then adds {turbo_j} "
                    "joules. The cell was sitting exactly at the cut-off, so "
                    "every one of those joules is above it and usable. A day "
                    f"of typing takes about {day_j} joules from a cell this "
                    f"low, on the twin's estimate, so this is about "
                    f"{turbo_days} days of use."
                ),
                plain=(
                    "Plugged in for five seconds from the cut-off. Dell's "
                    "table gives a charging current of up to 820 mA; read as "
                    f"current at a 5 V port that is {port_w} W, or about "
                    f"{cell_w} W into the cell at 85%. Five seconds adds "
                    f"{turbo_j} joules, all of it usable because the cell "
                    f"started at the cut-off. A day takes about {day_j} "
                    f"joules, so that is about {turbo_days} days. The "
                    "reading and the 85% are the twin's."
                ),
                standard=(
                    "Five seconds on USB-C, starting from the cut-off. "
                    "Dell's table lists the keyboard's charging current as "
                    "700 to 820 mA and does not say where it is measured. "
                    f"Read as current at a 5 V port it is {port_w} W; at the "
                    f"twin's 85% charger efficiency {cell_w} W reaches the "
                    f"cell, and five seconds adds {turbo_j} J. The cell "
                    "began at the cut-off, so all of it is usable: about "
                    f"{turbo_days} days of typing against Dell's one. Read "
                    "as current into the cell, the same 820 mA adds about "
                    "4 J, which is less than a day on these estimates."
                ),
                technical=(
                    f"5 s from the cut-off at {cell_w} W into the cell "
                    f"(5 V x 0.82 A x 85%, the twin's reading): +{turbo_j} J, "
                    f"all usable, {turbo_days} days. At 0.82 A into the "
                    "cell: about 4 J."
                ),
                expert=(
                    f"Turbo from cut-off: +{turbo_j} J usable, "
                    f"{turbo_days} d. Port-current reading."
                ),
            ),
        ),
        (
            "A day of typing on those five seconds",
            L(
                novice=(
                    "A full day of typing later, the keyboard is still "
                    "working. Out of the joules the five seconds added, "
                    f"about {_n(day['usable_j'], 1)} are left, enough for "
                    f"roughly {_n(day['days_left'], 1)} more days. So on "
                    "this twin's numbers Dell's sentence holds: five seconds "
                    "of charge, a full day of use, with some to spare. It "
                    "holds because the cell started at the cut-off. Remember "
                    "that condition, because the next step breaks it. The "
                    "amounts are the twin's estimates."
                ),
                plain=(
                    "One day of typing later the keyboard still works, with "
                    f"about {_n(day['usable_j'], 1)} usable joules and "
                    f"{_n(day['days_left'], 1)} days left. Dell's five "
                    "seconds for a day holds on the twin's estimates, "
                    "because the charge began at the cut-off."
                ),
                standard=(
                    "One day of typing at the average rate later, "
                    f"{_n(day['usable_j'], 1)} J of the five-second charge "
                    f"remain and the cell reads {_n(day['cell_v'], 3)} V: "
                    f"{_n(day['days_left'], 1)} more days. Dell's claim holds "
                    "on these estimates. The condition it rests on is that "
                    "the cell was at the cut-off when the cable went in."
                ),
                technical=(
                    f"After one day: {_n(day['cell_v'], 3)} V, "
                    f"{_n(day['usable_j'], 1)} J usable, "
                    f"{_n(day['days_left'], 1)} days left."
                ),
                expert=(
                    f"+1 d: {_n(day['usable_j'], 1)} J, "
                    f"{_n(day['days_left'], 1)} d left."
                ),
            ),
        ),
        (
            "A year in a drawer: the cell leaks below the cut-off",
            L(
                novice=(
                    "Now the keyboard goes into a drawer for a year. Asleep, "
                    "it uses up the little usable energy it had within a few "
                    "days and switches off at the cut-off. After that "
                    "nothing is drawing from the cell, and it still goes "
                    "down, because a supercapacitor slowly leaks through "
                    "itself. A year later this twin's simple model puts it "
                    f"at {drawer_v} volts, well under the 1.0 volt the "
                    "keyboard needs. A real cell would probably be lower "
                    "still, since real cells lose charge faster at first "
                    "than this model shows, so treat the figure as an "
                    f"illustration. The cell is now about {short_j} joules "
                    "short of the cut-off, and that gap has to be filled "
                    "before the keyboard can do anything."
                ),
                plain=(
                    "The keyboard spends a year in a drawer. It reaches the "
                    "cut-off within days and then leaks on its own. A year "
                    f"later the twin's model gives {drawer_v} V, about "
                    f"{short_j} joules short of the cut-off. The model is "
                    "one resistor; a real cell falls faster at first, so "
                    "this is illustrative."
                ),
                standard=(
                    "A year unused. Asleep, the keyboard reaches the cut-off "
                    "in about three days; from there only the cell's own "
                    "leakage acts. With leakage as a single resistor the "
                    f"cell is at {drawer_v} V a year later, {short_j} J "
                    "below the cut-off. This step is illustrative: real "
                    "double-layer cells self-discharge faster in their first "
                    "days than one resistor shows, so the true figure is "
                    f"probably lower. The charger now needs {wait_s} s "
                    "before the first usable joule."
                ),
                technical=(
                    f"365 days stored: {drawer_v} V, {short_j} J below the "
                    f"cut-off, {wait_s} s of charge to reach it. One-resistor "
                    "leak, illustrative."
                ),
                expert=(
                    f"1 y stored: {drawer_v} V, {wait_s} s to cut-off. "
                    "Illustrative."
                ),
            ),
        ),
        (
            "Five seconds again: nothing usable",
            L(
                novice=(
                    "The owner takes the keyboard out of the drawer and "
                    "gives it the same five seconds on the cable. This time "
                    "it does not come on. The charger did its work: about "
                    f"{nothing_j} joules went into the cell and the voltage "
                    f"rose to {nothing_v} volts. All of that energy went "
                    "into the part of the cell below the cut-off, where the "
                    "keyboard cannot reach it. Usable joules added: zero. It "
                    f"needs about {more_s} more seconds on the cable before "
                    "the first useful joule arrives. Dell's five seconds for "
                    "a day describes a keyboard that stopped yesterday, not "
                    "one that sat unused for a year. The numbers are the "
                    "twin's estimates."
                ),
                plain=(
                    "Five seconds on the cable after the year in the drawer. "
                    f"About {nothing_j} joules go in and the cell rises to "
                    f"{nothing_v} V, still under the cut-off, so the "
                    "keyboard gets nothing and stays off. It needs about "
                    f"{more_s} more seconds to reach the cut-off. Estimates."
                ),
                standard=(
                    "The same five seconds from below the cut-off. The "
                    f"charger delivers {nothing_j} J and the cell rises to "
                    f"{nothing_v} V, still under 1.0 V: zero usable joules, "
                    "and the keyboard stays off. The first usable joule is "
                    f"{more_s} s further on. Five seconds buy a day only "
                    "when the cell starts at its cut-off."
                ),
                technical=(
                    f"5 s from {drawer_v} V: +{nothing_j} J stored, 0 J "
                    f"usable, {nothing_v} V. {more_s} s more to the cut-off."
                ),
                expert=f"5 s from {drawer_v} V: 0 J usable. {more_s} s short.",
            ),
        ),
        (
            "A full charge from below the cut-off",
            L(
                novice=(
                    "The cable stays in this time. After about "
                    f"{more_s} seconds the cell passes 1.0 volt and the "
                    f"keyboard comes back on. About {top_s} seconds after "
                    "that it is full at 2.7 volts, with the same usable "
                    "energy it had at the start. The whole charge took "
                    f"about {refill_min} minutes. Dell publishes no time for a full "
                    "charge, so these minutes come from the twin's own "
                    "estimates of the cell and the charger, and they ignore "
                    "the slower finish a real charger has near full."
                ),
                plain=(
                    f"Left on the cable, the cell passes the cut-off after "
                    f"about {more_s} seconds and is full about {top_s} "
                    f"seconds later: {refill_min} minutes in all. Dell "
                    "publishes no full-charge time; this is the twin's "
                    "estimate and leaves out the slower finish near full."
                ),
                standard=(
                    f"Left connected: {more_s} s to the cut-off, then "
                    f"{top_s} s at constant power to 2.7 V, {refill_min} "
                    f"minutes in all. The cell is back at {usable} J usable "
                    "and the ledger closes. Dell publishes no full-charge "
                    "time. The figure ignores the taper near full voltage."
                ),
                technical=(
                    f"Fill: {refill_s} s ({more_s} s current-limited to the "
                    f"cut-off, {top_s} s at {cell_w} W). Back to 2.7 V, "
                    f"{usable} J. No taper modelled."
                ),
                expert=f"Fill {refill_s} s to 2.7 V. No taper.",
            ),
        ),
    ]


def simulate() -> list[CellState]:
    """The cell's story as pure data."""
    rows = _run()
    prose = _prose(rows)
    if len(prose) != len(rows):
        raise ValueError("every step needs its prose")
    states: list[CellState] = []
    for row, (label, description) in zip(rows, prose):
        active, flow = _active(row)
        # Six decimal places on the wire: a microjoule is far below anything
        # the model claims, and it keeps float noise out of the served trace.
        fields = {
            k: (round(v, 6) + 0.0 if isinstance(v, float) else v)
            for k, v in row.items() if k != "kind"
        }
        # The two totals the page checks its bands against are the sums of
        # the rounded parts, added in the order the page adds them, so the
        # ledger closes exactly on the wire and not merely to a microjoule.
        fields["energy_in_j"] = (
            fields["delivered_j"] + fields["converter_loss_j"] + fields["leaked_j"]
            + fields["usable_j"] + fields["below_cutoff_j"]
        )
        fields["stored_j"] = fields["usable_j"] + fields["below_cutoff_j"]
        states.append(
            CellState(
                label=label,
                description=description,
                active_regions=active,
                flow_regions=flow,
                **fields,
            )
        )
    return states


ESTIMATE_NOTE = L(
    novice=(
        "Dell publishes the run time and the five-second charge, and nothing "
        "about the part that stores the energy. Every volt, joule and second "
        "on this page comes from this twin's own estimates, chosen so that "
        "the keyboard lasts Dell's three months."
    ),
    standard=(
        "Dell states the run time, the five-second charge and a charging "
        "current. The capacitance, the voltages, the leakage and the "
        "keyboard's draw are the twin's estimates, fitted to Dell's three "
        "months."
    ),
    expert="Cell fitted to Dell's 3 months; all cell figures are estimates.",
)

DRAWER_NOTE = L(
    novice=(
        "The year in the drawer is an illustration. Real supercapacitors "
        "lose charge quickly in their first days and more slowly afterwards, "
        "and this twin uses one steady leak."
    ),
    standard=(
        "The drawer step is illustrative: leakage is one resistor, and a "
        "real cell self-discharges faster at first."
    ),
    expert="Drawer step illustrative: single-resistor leak.",
)
