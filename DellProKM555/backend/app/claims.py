"""Dell's one battery claim for the KM555 and what it implies for each
device: backend data.

Pure. Every number is computed by ``load.py``; this module only arranges the
results and attaches the prose. Dell's sentences are quoted from the product
page (``cells.PRODUCT_PAGE``, read on ``cells.READ_ON``). Everything else is
the twin's estimate and the response marks it so.
"""

from __future__ import annotations

from . import cells, load
from .leveling import L
from .models import ClaimsResponse, ConstantRow, ImpliedRow, KeyboardRow, MouseRow

#: Hours of mouse movement a working day that the mouse table lists.
MOVE_HOURS = (("move-15", 0.25), ("move-30", 0.5), ("move-60", 1.0), ("move-120", 2.0))

TITLE = L(
    novice="What Dell says, and what it would take to be true",
    standard="Dell's 36 months and what it implies for each device",
    expert="36 months: implied currents",
)

INTRO = L(
    novice=(
        "Dell makes one battery claim for this keyboard and mouse: up to 36 "
        "months. It does not say how the pair is used to get there, how "
        "much charge the batteries hold or how much current either device "
        "draws. This page works backwards from the claim. Rows marked Dell "
        "are quoted from Dell's product page. Everything else is this "
        "twin's estimate, and a different guess about the batteries or the "
        "currents would change every one of them. What would not change is "
        "the pattern: the keyboard's life follows hours awake, and the "
        "mouse's follows time moving."
    ),
    standard=(
        "One claim for two devices, and the average current it implies at "
        "each device's cells. Dell's figures are quoted from its product "
        "page; every capacity, current and usage figure is the twin's "
        "estimate. The month figures move with those estimates. The "
        "ordering does not: awake hours set the keyboard's life and "
        "movement time sets the mouse's."
    ),
    expert="One claim, two implied currents. All but Dell's quotes estimated.",
)

IMPLIED_NOTE = L(
    novice=(
        "A battery-life claim is a current in disguise. If you know how "
        "much charge a battery holds, lasting 36 months fixes how much "
        "current the device may draw on average, day and night. The table "
        "shows that current for each device on the twin's battery "
        "estimates, next to what the default desk here actually draws. The "
        "mouse is allowed more than twice the keyboard's current because "
        "its one AA holds more than twice the charge of the keyboard's "
        "AAA pair. Two AAA cells in series give more volts, not more "
        "charge."
    ),
    standard=(
        "A run-time claim fixes an average current once a capacity is "
        "assumed: capacity over hours. The mouse's allowance is 2.27 times "
        "the keyboard's because the AA is 2.27 times the charge of the "
        "series AAA pair, which adds volts and not milliamp-hours. Both "
        "capacities are estimates, so both currents are."
    ),
    expert="I = C / t. AA 2,500 mAh vs series AAA 1,100 mAh (estimates).",
)

KEYBOARD_NOTE = L(
    novice=(
        "Each row changes one thing about the default desk and shows how "
        "long the keyboard's batteries would last. Typing twice as much "
        "barely moves the answer. Keeping the keyboard awake at weekends "
        "takes about a quarter off. The last row is a warning about the "
        "estimate itself: if the keyboard really draws 300 millionths of "
        "an amp while awake and not 150, the same desk gets little more "
        "than half the life. That one current is the number this page "
        "depends on most, and Dell does not publish it."
    ),
    standard=(
        "One change per row against the default desk. Doubling the "
        "keystrokes costs under 3%; seven awake days cost about a quarter, "
        "typed on or not. The last row is sensitivity, not usage: the "
        "awake current is the estimate the result leans on most, and at "
        "twice the value the same desk reaches barely half of 36 months."
    ),
    expert="Keystrokes x2: under 3%. Awake days 5 to 7: about a quarter. I_awake x2: about half.",
)

MOUSE_NOTE = L(
    novice=(
        "The mouse's rows change only how long it is actually moving on a "
        "working day, which is less than the time a hand rests on it. "
        "Moving for a quarter of an hour a day, the battery outlasts "
        "Dell's 36 months. Moving for two hours a day, it lasts about a "
        "year. Someone buying batteries for a whole office needs the "
        "mouse's number, and it depends on what people do all day."
    ),
    standard=(
        "Movement time per working day against months on one AA. Movement "
        "means the sensor tracking, not a hand on the mouse. The life "
        "crosses 36 months at about half an hour a day and is about a year "
        "at two hours. All on the twin's estimates of the sensor current, "
        "the converter and the cell."
    ),
    expert="AA life vs movement time. 36 months at about 28 min/day.",
)

NOT_MODELLED = L(
    novice=(
        "Three things this page leaves out, each of which would shorten the "
        "lives shown. Batteries lose a little charge every year even when "
        "nothing is connected. A battery's voltage falls as it empties, "
        "and a device may give up before the battery is truly empty. And "
        "the mouse's converter has to pull harder as its battery's voltage "
        "falls, which this page ignores by treating the battery as a "
        "steady 1.5 volts."
    ),
    standard=(
        "Not modelled, all of which shorten the lives: alkaline "
        "self-discharge over three years, the device's own cut-off voltage "
        "(capacities here are to 0.8 V a cell), and the boost converter's "
        "rising input current as the AA sags below its nominal 1.5 V."
    ),
    expert="Omitted: self-discharge, device cut-off, cell sag at the boost input.",
)


def _value(c: load.Constant) -> str:
    if c.id == "boost-eta":
        return f"{c.value * 100:.0f}%"
    if c.id == "keystrokes":
        return f"{c.value:,.0f}"
    text = f"{c.value:,.2f}".rstrip("0").rstrip(".") if c.value % 1 else f"{c.value:,.0f}"
    return f"{text} {c.unit}".strip()


def _origin(c: load.Constant) -> str:
    if c.estimated:
        return "estimate"
    return "dell" if "Dell US product page" in c.reason else "definition"


def _keyboard_rows() -> list[KeyboardRow]:
    base = load.keyboard_months()
    specs = [
        ("default", "The default desk: 8 hours awake on 5 days, 10,000 keystrokes a day",
         dict()),
        ("double-keystrokes", "Twice the typing: 20,000 keystrokes a day",
         dict(keystrokes=2 * load.KEYSTROKES)),
        ("awake-weekends", "Left awake at weekends, typed on for 5 days",
         dict(active_days=7.0, typing_days=5.0)),
        ("seven-days", "Used all 7 days",
         dict(active_days=7.0)),
        ("twelve-hours", "Awake 12 hours on 5 days",
         dict(awake_h=12.0)),
        ("double-awake-current", "The estimate itself: 300 µA awake, not 150",
         dict(awake_ua=2 * load.KB_AWAKE_UA)),
    ]
    rows = []
    for rid, label, change in specs:
        awake_h = change.get("awake_h", load.AWAKE_H)
        active = change.get("active_days", load.ACTIVE_DAYS)
        typing = change.get("typing_days", active)
        keys = change.get("keystrokes", load.KEYSTROKES)
        awake_ua = change.get("awake_ua", load.KB_AWAKE_UA)
        life = load.keyboard_months(awake_h, keys, active, awake_ua, typing_days=typing)
        rows.append(KeyboardRow(
            id=rid, label=label, awake_h=awake_h, active_days=active, typing_days=typing,
            keystrokes=keys, awake_ua=awake_ua, months=life, change=life / base - 1.0,
            meets_claim=life >= load.CLAIM_MONTHS,
        ))
    return rows


def _mouse_rows() -> list[MouseRow]:
    rows = []
    for rid, hours in MOVE_HOURS:
        life = load.mouse_months(hours)
        minutes = hours * 60.0
        label = f"{minutes:.0f} minutes a day" if hours < 1 else (
            "1 hour a day" if hours == 1 else f"{hours:.0f} hours a day"
        )
        rows.append(MouseRow(
            id=rid, label=label, move_h=hours, months=life,
            cells_per_year=load.cells_per_year(cells.MOUSE_CELL_COUNT, life),
            meets_claim=life >= load.CLAIM_MONTHS,
        ))
    return rows


def build_claims() -> ClaimsResponse:
    kb_cap = cells.KEYBOARD_PACK.capacity_mah
    mouse_cap = cells.MOUSE_PACK.capacity_mah
    hours_per_week = load.HOURS_PER_DAY * load.DAYS_PER_WEEK
    return ClaimsResponse(
        title=TITLE,
        intro=INTRO,
        dell_text="Up to 36 months of battery life",
        dell_footnote=load.CLAIM_FOOTNOTE,
        implied=[
            ImpliedRow(
                id="keyboard", device="Keyboard", cells="2 x AAA in series (Dell); 1,100 mAh (estimate)",
                capacity_mah=kb_cap, implied_ua=load.implied_ua(kb_cap),
                default_ua=1000.0 * load.keyboard_week().total / hours_per_week,
                default_months=load.keyboard_months(),
            ),
            ImpliedRow(
                id="mouse", device="Mouse", cells="1 x AA (Dell); 2,500 mAh (estimate)",
                capacity_mah=mouse_cap, implied_ua=load.implied_ua(mouse_cap),
                default_ua=1000.0 * load.mouse_week().total / hours_per_week,
                default_months=load.mouse_months(),
            ),
        ],
        implied_note=IMPLIED_NOTE,
        keyboard=_keyboard_rows(),
        keyboard_note=KEYBOARD_NOTE,
        kb_awake_h_for_claim=load.keyboard_awake_h_for(),
        keystroke_share=load.keystroke_share(),
        keystrokes_per_awake_hour=load.keystrokes_per_awake_hour(),
        mouse=_mouse_rows(),
        mouse_note=MOUSE_NOTE,
        mouse_move_h_for_claim=load.mouse_move_h_for(),
        not_modelled=NOT_MODELLED,
        constants=[
            ConstantRow(
                id=c.id, label=c.label, value=_value(c), estimated=c.estimated,
                origin=_origin(c), reason=c.reason,
            )
            for c in load.CONSTANTS
        ],
        source_label="Dell US product page, KM555",
        source_url=cells.PRODUCT_PAGE,
        read_on=cells.READ_ON,
    )


CLAIMS = build_claims()
