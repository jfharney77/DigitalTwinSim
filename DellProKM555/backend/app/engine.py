"""Pure engine for the Dell Pro 5 Silent Compact Keyboard and Mouse (KM555)
twin.

``simulate()`` returns the deterministic trace of one desk: a keyboard on two
AAA cells and a mouse on one AA, from the box through a first working day, a
first evening, a first weekend, month 12 and month 24, to the month the
mouse's cell is spent and the month the keyboard's pair is. Same purity rule
as every twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock.

The story is a list of moments run through the closed forms in ``load.py``,
so every milliamp-hour and month is computed, not typed in, and the prose
reads its numbers from the same run. Two ledgers are closed on every step
and ``tests/test_engine.py`` rebuilds each side independently:

    keyboard capacity == awake + asleep + keystrokes + remaining
    mouse capacity    == moving + idle + asleep + boost loss + remaining

The first week is run day by day. After it the trace jumps by months, and
the figures at month 12 and month 24 are the weekly pattern averaged over
the days (``AVERAGE_NOTE``).

What is Dell's and what is the twin's. Dell states "Up to 36 months of
battery life" for the pair, two AAA cells in the keyboard and one AA in the
mouse (product page, ``sources.json``). Dell publishes no capacity, no
current and no usage pattern. Every milliamp-hour here rests on the
estimates in ``load.CONSTANTS``, and each surface that shows one says so.
"""

from __future__ import annotations

from . import cells, load
from .leveling import L
from .models import DeskFigures, DeskState

KB_CAPACITY = cells.KEYBOARD_PACK.capacity_mah
MOUSE_CAPACITY = cells.MOUSE_PACK.capacity_mah

#: The default week, by what drew the charge.
KB_WEEK = load.keyboard_week()
MOUSE_WEEK = load.mouse_week()
KB_MONTHS = load.months(KB_CAPACITY, KB_WEEK.total)
MOUSE_MONTHS = load.months(MOUSE_CAPACITY, MOUSE_WEEK.total)

#: The regions each device lights when it is awake, in the order charge
#: moves through them.
KB_PATH = ["kb-cells", "kb-controller", "kb-keys", "kb-radio"]
MOUSE_PATH = ["mouse-cell", "mouse-boost", "mouse-controller", "mouse-sensor", "mouse-radio"]
#: What still draws when a device is asleep.
KB_SLEEP_PATH = ["kb-cells", "kb-controller"]
MOUSE_SLEEP_PATH = ["mouse-cell", "mouse-boost", "mouse-controller"]
LINK = ["receiver", "host-rf"]

#: Seconds awake in the pairing step, counted as the first of the working
#: day's eight hours.
PAIR_S = 60.0

_HOUR_MS = 3_600_000
_DAY_H = load.HOURS_PER_DAY


def figures() -> DeskFigures:
    return DeskFigures(
        claim_months=load.CLAIM_MONTHS,
        days_per_month=load.DAYS_PER_MONTH,
        kb_cells=cells.KEYBOARD_CELL_COUNT,
        mouse_cells=cells.MOUSE_CELL_COUNT,
        kb_capacity_mah=KB_CAPACITY,
        mouse_capacity_mah=MOUSE_CAPACITY,
        kb_pack_v=cells.KEYBOARD_PACK.v_nominal,
        mouse_cell_v=cells.MOUSE_PACK.v_nominal,
        kb_awake_ua=load.KB_AWAKE_UA,
        sleep_ua=load.SLEEP_UA,
        q_key_uc=load.Q_KEY_UC,
        mouse_move_ua=load.MOUSE_MOVE_UA,
        mouse_idle_ua=load.MOUSE_IDLE_UA,
        rail_v=load.RAIL_V,
        boost_eta=load.BOOST_ETA,
        awake_h=load.AWAKE_H,
        keystrokes=load.KEYSTROKES,
        move_h=load.MOVE_H,
        active_days=load.ACTIVE_DAYS,
        kb_months=KB_MONTHS,
        mouse_months=MOUSE_MONTHS,
        kb_implied_ua=load.implied_ua(KB_CAPACITY),
        mouse_implied_ua=load.implied_ua(MOUSE_CAPACITY),
        keystroke_share_of_battery=load.keystroke_share(),
        keystrokes_per_awake_hour=load.keystrokes_per_awake_hour(),
    )


def _moments() -> list[dict]:
    """The story as moments: a phase, the hours since the cells went in, and
    what each device is doing when the step is drawn."""
    month_h = load.DAYS_PER_MONTH * _DAY_H
    return [
        dict(phase="unbox", hours=0.0, kb="off", mouse="off", cost=1),
        dict(phase="pair", hours=PAIR_S / 3600.0, kb="awake", mouse="awake", cost=1),
        dict(phase="workday", hours=load.AWAKE_H, kb="awake", mouse="awake", cost=6),
        dict(phase="evening", hours=_DAY_H, kb="asleep", mouse="asleep", cost=2),
        dict(phase="weekend", hours=7 * _DAY_H, kb="asleep", mouse="asleep", cost=3),
        dict(phase="months", hours=12 * month_h, kb="awake", mouse="awake", cost=2),
        dict(phase="months", hours=24 * month_h, kb="awake", mouse="awake", cost=2),
        dict(phase="mouse-low", hours=MOUSE_MONTHS * month_h, kb="awake", mouse="spent", cost=3),
        dict(phase="keyboard-low", hours=KB_MONTHS * month_h, kb="spent", mouse="awake", cost=3),
    ]


def _keyboard_used(hours: float) -> load.KeyboardDay:
    """What the keyboard has drawn ``hours`` after the cells went in. Exact
    inside the first day, the weekly pattern from then on."""
    if hours <= load.AWAKE_H:
        share = hours / load.AWAKE_H
        day = load.keyboard_day()
        return load.KeyboardDay(day.awake * share, 0.0, day.keystrokes * share)
    if hours <= _DAY_H:
        day = load.keyboard_day()
        asleep = day.asleep * (hours - load.AWAKE_H) / (_DAY_H - load.AWAKE_H)
        return load.KeyboardDay(day.awake, asleep, day.keystrokes)
    weeks = hours / (7 * _DAY_H)
    return load.KeyboardDay(*(x * weeks for x in KB_WEEK))


def _mouse_used(hours: float) -> load.MouseDay:
    """The same for the mouse. Its half hour of movement is spread evenly
    through the eight hours awake."""
    day = load.mouse_day()
    lossy = 1.0 / load.BOOST_ETA - 1.0
    if hours <= load.AWAKE_H:
        share = hours / load.AWAKE_H
        moving, idle = day.moving * share, day.idle * share
        return load.MouseDay(moving, idle, 0.0, (moving + idle) * lossy)
    if hours <= _DAY_H:
        part = (hours - load.AWAKE_H) / (_DAY_H - load.AWAKE_H)
        asleep = day.asleep * part
        return load.MouseDay(day.moving, day.idle, asleep, (day.moving + day.idle + asleep) * lossy)
    weeks = hours / (7 * _DAY_H)
    return load.MouseDay(*(x * weeks for x in MOUSE_WEEK))


def _run() -> list[dict]:
    """Run the moments through the closed forms. One row of numbers per
    step, with no prose."""
    rows: list[dict] = []
    mouse_spent_h = MOUSE_MONTHS * load.DAYS_PER_MONTH * _DAY_H
    for i, m in enumerate(_moments()):
        hours = m["hours"]
        kb = _keyboard_used(hours)
        # The mouse's ledger follows its first cell and stops when it is spent.
        mouse = _mouse_used(min(hours, mouse_spent_h))
        # Six decimal places on the wire: a nanoamp-hour is far below
        # anything the model claims, and it keeps float noise out of the
        # served trace. What is left is capacity less the rounded parts, so
        # each ledger closes on the wire and not merely to a rounding.
        kb_parts = [round(x, 6) for x in kb]
        mouse_parts = [round(x, 6) for x in mouse]
        kb_left = max(0.0, round(KB_CAPACITY - sum(kb_parts), 6))
        mouse_left = max(0.0, round(MOUSE_CAPACITY - sum(mouse_parts), 6))
        kb_used = sum(kb_parts)
        mouse_used = sum(mouse_parts)
        unplaced = (KB_CAPACITY - kb_used - kb_left) + (MOUSE_CAPACITY - mouse_used - mouse_left)
        rows.append(dict(
            step=i, phase=m["phase"], kb_mode=m["kb"], mouse_mode=m["mouse"],
            day=round(hours / _DAY_H, 6),
            month=round(hours / _DAY_H / load.DAYS_PER_MONTH, 6),
            # Each total is the sum of the rounded bands in the order the page
            # adds them, so the ledger closes exactly on the wire.
            kb_capacity_mah=kb_parts[0] + kb_parts[1] + kb_parts[2] + kb_left,
            kb_awake_mah=kb_parts[0], kb_asleep_mah=kb_parts[1], kb_keystroke_mah=kb_parts[2],
            kb_remaining_mah=kb_left,
            kb_remaining_pct=round(100.0 * kb_left / KB_CAPACITY, 6),
            kb_keystroke_share=round(kb_parts[2] / kb_used, 6) if kb_used > 0 else 0.0,
            kb_average_ua=round(1000.0 * kb_used / hours, 6) if hours > 0 else 0.0,
            kb_months_left=round(kb_left / (KB_WEEK.total / 7.0) / load.DAYS_PER_MONTH, 6),
            mouse_capacity_mah=mouse_parts[0] + mouse_parts[1] + mouse_parts[2] + mouse_parts[3] + mouse_left,
            mouse_moving_mah=mouse_parts[0], mouse_idle_mah=mouse_parts[1],
            mouse_asleep_mah=mouse_parts[2], mouse_boost_loss_mah=mouse_parts[3],
            mouse_remaining_mah=mouse_left,
            mouse_remaining_pct=round(100.0 * mouse_left / MOUSE_CAPACITY, 6),
            mouse_average_ua=(
                round(1000.0 * mouse_used / min(hours, mouse_spent_h), 6) if hours > 0 else 0.0
            ),
            mouse_months_left=round(mouse_left / (MOUSE_WEEK.total / 7.0) / load.DAYS_PER_MONTH, 6),
            mouse_cell_number=2 if hours > mouse_spent_h else 1,
            unaccounted_mah=round(unplaced, 6) + 0.0,
            elapsed_ms=round(hours * _HOUR_MS),
            cycle_cost=m["cost"],
        ))
    return rows


def _active(row: dict) -> tuple[list[str], list[str]]:
    """Lit regions and the regions charge is moving through."""
    phase = row["phase"]
    if phase == "unbox":
        return ["kb-cells", "mouse-cell"], []
    if phase == "pair":
        flow = [*KB_PATH, *MOUSE_PATH]
        return [*flow, *LINK, "host-bt"], flow
    if phase in ("evening", "weekend"):
        flow = [*KB_SLEEP_PATH, *MOUSE_SLEEP_PATH]
        return list(flow), flow
    if phase == "mouse-low":
        return [*KB_PATH, *LINK, "mouse-cell"], list(KB_PATH)
    if phase == "keyboard-low":
        return ["kb-cells", *MOUSE_PATH, *LINK], list(MOUSE_PATH)
    flow = [*KB_PATH, *MOUSE_PATH]
    return [*flow, *LINK], flow


def _n(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}"


def _prose(rows: list[dict]) -> list[tuple[str, str]]:
    """(label, description) for each step, quoting the run's own numbers."""
    unbox, pair, work, evening, week, m12, m24, mouse_low, kb_low = rows
    fig = figures()
    kb_cap = _n(KB_CAPACITY)
    mouse_cap = _n(MOUSE_CAPACITY)
    kb_implied = _n(fig.kb_implied_ua, 1)
    mouse_implied = _n(fig.mouse_implied_ua, 1)
    keys = _n(load.KEYSTROKES)
    per_hour = _n(fig.keystrokes_per_awake_hour)
    work_kb = _n(work["kb_awake_mah"] + work["kb_keystroke_mah"], 2)
    work_awake = _n(work["kb_awake_mah"], 2)
    work_keys = _n(work["kb_keystroke_mah"], 3)
    work_share = _n(100 * work["kb_keystroke_share"], 1)
    work_mouse = _n(MOUSE_CAPACITY - work["mouse_remaining_mah"], 2)
    work_moving = _n(work["mouse_moving_mah"] / load.BOOST_ETA, 2)
    move_min = _n(load.MOVE_H * 60)
    eve_kb = _n(evening["kb_asleep_mah"], 2)
    eve_mouse = _n(evening["mouse_asleep_mah"] / load.BOOST_ETA, 2)
    day_kb = _n(KB_CAPACITY - evening["kb_remaining_mah"], 2)
    day_mouse = _n(MOUSE_CAPACITY - evening["mouse_remaining_mah"], 2)
    week_kb = _n(KB_WEEK.total, 2)
    week_mouse = _n(MOUSE_WEEK.total, 2)
    week_kb_ua = _n(week["kb_average_ua"], 1)
    week_mouse_ua = _n(week["mouse_average_ua"], 1)
    week_share = _n(100 * fig.keystroke_share_of_battery, 1)
    awake_share = _n(100 * KB_WEEK.awake / KB_WEEK.total)
    weekend_kb = _n(2 * load.keyboard_day(0.0, 0.0).total, 2)
    kb_all_week = _n(load.keyboard_months(active_days=7, typing_days=5), 1)
    m12_kb = _n(m12["kb_remaining_pct"])
    m12_mouse = _n(m12["mouse_remaining_pct"])
    m24_kb = _n(m24["kb_remaining_pct"])
    m24_mouse = _n(m24["mouse_remaining_pct"])
    mouse_m = _n(MOUSE_MONTHS, 1)
    kb_m = _n(KB_MONTHS, 1)
    kb_at_mouse = _n(mouse_low["kb_remaining_pct"])
    kb_left_m = _n(mouse_low["kb_months_left"], 1)
    move_share = _n(100 * (MOUSE_WEEK.moving / load.BOOST_ETA) / MOUSE_WEEK.total)
    two_hours = _n(load.mouse_months(2.0), 1)
    claim_min = _n(load.mouse_move_h_for() * 60)
    claim_h = _n(load.keyboard_awake_h_for(), 1)
    kb_keys_total = _n(kb_low["kb_keystroke_mah"])
    kb_awake_total = _n(kb_low["kb_awake_mah"])
    kb_asleep_total = _n(kb_low["kb_asleep_mah"])
    double_keys = _n(load.keyboard_months(keystrokes=2 * load.KEYSTROKES), 1)

    return [
        (
            "Out of the box: two AAA cells and one AA",
            L(
                novice=(
                    "The box holds a keyboard, a mouse, a small USB receiver "
                    "and three throwaway batteries. Dell's page lists two "
                    "AAA cells for the keyboard and one AA for the mouse, "
                    "and gives one battery figure for the pair: up to 36 "
                    "months. Dell does not say how much charge the cells "
                    "hold. This twin assumes ordinary alkaline cells: about "
                    f"{kb_cap} milliamp-hours in the keyboard's pair and "
                    f"about {mouse_cap} in the mouse's single cell. A "
                    "milliamp-hour is one thousandth of an amp flowing for "
                    "an hour. If those estimates are right, lasting 36 "
                    "months means the keyboard may draw only about "
                    f"{kb_implied} millionths of an amp on average, and the "
                    f"mouse about {mouse_implied}. Nothing has been drawn "
                    "yet."
                ),
                plain=(
                    "Dell ships two AAA cells for the keyboard and one AA "
                    "for the mouse, and states up to 36 months for the pair. "
                    "It gives no capacity. On the twin's estimates the "
                    f"keyboard's cells hold about {kb_cap} mAh and the "
                    f"mouse's about {mouse_cap} mAh, so 36 months allows an "
                    f"average of about {kb_implied} µA for the keyboard and "
                    f"{mouse_implied} µA for the mouse. Both cells are full."
                ),
                standard=(
                    "Dell's package contents: 2 x AAA for the keyboard, 1 x "
                    "AA for the mouse. One battery figure covers both, up to "
                    "36 months, and no capacity is published. On the twin's "
                    f"alkaline estimates ({kb_cap} mAh for the series AAA "
                    f"pair, {mouse_cap} mAh for the AA) that figure is an "
                    f"average of {kb_implied} µA at the keyboard's cells and "
                    f"{mouse_implied} µA at the mouse's. Both ledgers start "
                    "full."
                ),
                technical=(
                    f"2 x AAA in series ({kb_cap} mAh, 3.0 V) and 1 x AA "
                    f"({mouse_cap} mAh, 1.5 V), alkaline estimates. Dell's "
                    f"36 months implies {kb_implied} µA and {mouse_implied} "
                    "µA average at the cells. Nothing drawn."
                ),
                expert=(
                    f"{kb_cap} / {mouse_cap} mAh (estimates). 36 months = "
                    f"{kb_implied} / {mouse_implied} µA average."
                ),
            ),
        ),
        (
            "Switched on and connected",
            L(
                novice=(
                    "Both switches go to on. The keyboard and the mouse each "
                    "talk to the computer by radio, either through the small "
                    "USB receiver or over Bluetooth, and Dell says the pair "
                    "can be connected to two computers and switched between "
                    "them. From this moment each device is in one of two "
                    "states. Awake, it listens for keys or movement and "
                    "keeps its radio link ready. Asleep, it does almost "
                    "nothing until you touch it. The first minute awake "
                    "costs next to nothing. What matters is how many hours "
                    "a day the devices spend in each state."
                ),
                plain=(
                    "Both devices are switched on and connect by radio, "
                    "through the USB receiver or over Bluetooth; Dell says "
                    "the pair switches between two computers. From here "
                    "each device is either awake, with its link kept up, or "
                    "asleep. The first minute costs almost nothing. The "
                    "hours spent awake are what count."
                ),
                standard=(
                    "On and connected: Dell Secure Link receiver on 2.4 GHz "
                    "or Bluetooth 5.1, two hosts (Dell). Each device is now "
                    "awake or asleep. The twin's estimates are 150 µA for "
                    "the keyboard awake, 50 µA at the rail for the mouse "
                    "awake and still, and 5 µA for either asleep. One "
                    "minute awake has drawn microamp-hours."
                ),
                technical=(
                    "Linked over the WR3 receiver or Bluetooth 5.1. States: "
                    "awake (keyboard 150 µA, mouse 50 µA at 3 V) or asleep "
                    "(5 µA). Estimates."
                ),
                expert="Linked. Awake 150 / 50 µA, asleep 5 µA (estimates).",
            ),
        ),
        (
            f"A working day: eight hours awake, {keys} keystrokes",
            L(
                novice=(
                    "Eight hours at the desk. The keyboard stayed awake the "
                    f"whole time and {keys} keys were pressed. It drew "
                    f"about {work_kb} milliamp-hours. Of that, {work_awake} "
                    "went on simply being awake between keystrokes, and "
                    f"only {work_keys} on sending the keystrokes themselves, "
                    f"about {work_share}% of the total. One keystroke is two "
                    "radio packets that each last a thousandth of a second. "
                    "One hour awake costs as much as about "
                    f"{per_hour} keystrokes. So the keyboard's battery life "
                    "is set by how long it stays awake, and hardly at all "
                    "by how much you type. The mouse is the other way "
                    f"round. It moved for {move_min} minutes of the eight "
                    f"hours and drew about {work_mouse} milliamp-hours, "
                    "more than twice the keyboard, because its sensor "
                    "needs real current whenever it moves. All of these "
                    "currents are this twin's estimates."
                ),
                plain=(
                    f"Eight hours awake and {keys} keystrokes cost the "
                    f"keyboard about {work_kb} mAh: {work_awake} for staying "
                    f"awake and {work_keys} for the keystrokes, {work_share}% "
                    f"of it. An hour awake costs what {per_hour} keystrokes "
                    "do, so awake time decides the keyboard's life and "
                    f"typing barely does. The mouse moved for {move_min} "
                    f"minutes and drew about {work_mouse} mAh, more than "
                    "twice as much, because its sensor draws milliamps "
                    "while it moves. The currents are estimates."
                ),
                standard=(
                    f"Eight hours awake at 150 µA is {work_awake} mAh. "
                    f"{keys} keystrokes at 12 µC each are {work_keys} mAh, "
                    f"{work_share}% of the {work_kb} mAh the keyboard drew. "
                    f"An hour awake equals {per_hour} keystrokes, so the "
                    "keyboard's life is set by hours awake and not by "
                    f"typing. The mouse moved for {move_min} minutes at "
                    f"1.8 mA: {work_moving} mAh of the {work_mouse} mAh its "
                    "cell gave up through the boost converter. Every "
                    "current is the twin's estimate."
                ),
                technical=(
                    f"Keyboard {work_kb} mAh: {work_awake} awake, "
                    f"{work_keys} keystrokes ({work_share}%). 1 h awake = "
                    f"{per_hour} keystrokes. Mouse {work_mouse} mAh at the "
                    f"cell, {work_moving} of it for {move_min} min of "
                    "movement. Estimates."
                ),
                expert=(
                    f"Keyboard {work_kb} mAh, keystrokes {work_share}%. "
                    f"Mouse {work_mouse} mAh. Estimates."
                ),
            ),
        ),
        (
            "The evening: sixteen hours asleep",
            L(
                novice=(
                    "Nobody touches the desk for sixteen hours and both "
                    "devices go to sleep. They are not off. Each keeps a "
                    "small part awake to notice the next key or movement, "
                    "and that takes about 5 millionths of an amp on this "
                    "twin's estimate. Over the sixteen hours the keyboard "
                    f"draws {eve_kb} milliamp-hours and the mouse's cell "
                    f"gives up {eve_mouse}. That is a small part of the "
                    f"day: the keyboard's whole day came to {day_kb} "
                    f"milliamp-hours and the mouse's to {day_mouse}. "
                    "Sleeping is cheap. The cost of a day is nearly all in "
                    "the hours awake."
                ),
                plain=(
                    "Sixteen hours untouched. Asleep, each device still "
                    "draws about 5 µA (estimate) to catch the next key or "
                    f"movement: {eve_kb} mAh from the keyboard and "
                    f"{eve_mouse} mAh from the mouse's cell. The whole day "
                    f"cost the keyboard {day_kb} mAh and the mouse "
                    f"{day_mouse} mAh, nearly all of it in the eight hours "
                    "awake."
                ),
                standard=(
                    "Sixteen hours asleep at 5 µA (estimate): "
                    f"{eve_kb} mAh from the keyboard, {eve_mouse} mAh from "
                    "the mouse's cell after the boost converter. The first "
                    f"day totals {day_kb} mAh for the keyboard and "
                    f"{day_mouse} mAh for the mouse. Two thirds of the day "
                    "was spent asleep and took a small part of the charge."
                ),
                technical=(
                    f"16 h at 5 µA: keyboard {eve_kb} mAh, mouse "
                    f"{eve_mouse} mAh at the cell. Day one: {day_kb} and "
                    f"{day_mouse} mAh."
                ),
                expert=f"Asleep 16 h. Day: {day_kb} / {day_mouse} mAh.",
            ),
        ),
        (
            "The weekend: asleep for two days",
            L(
                novice=(
                    "Four more working days like the first, then a weekend "
                    "with the desk empty and both devices asleep. The two "
                    f"weekend days cost the keyboard only {weekend_kb} "
                    f"milliamp-hours. The whole week came to {week_kb} for "
                    f"the keyboard and {week_mouse} for the mouse. Spread "
                    "over every hour of the week, that is an average of "
                    f"{week_kb_ua} millionths of an amp for the keyboard "
                    f"and {week_mouse_ua} for the mouse. Hours awake took "
                    f"{awake_share}% of the keyboard's week and keystrokes "
                    f"{week_share}%. Now suppose the keyboard never got its "
                    "weekend, because something kept it awake eight hours "
                    "on Saturday and Sunday too, with nobody typing. On the "
                    "twin's estimates "
                    f"its cells would last {kb_all_week} months and not "
                    f"{kb_m}."
                ),
                plain=(
                    "The first week ends with two days asleep, which cost "
                    f"the keyboard {weekend_kb} mAh. The week's totals are "
                    f"{week_kb} mAh for the keyboard and {week_mouse} mAh "
                    f"for the mouse, averages of {week_kb_ua} µA and "
                    f"{week_mouse_ua} µA. Awake hours were {awake_share}% of "
                    f"the keyboard's week and keystrokes {week_share}%. A "
                    "keyboard awake eight hours on all seven days, typed on "
                    f"for five, would last {kb_all_week} months and not {kb_m} (estimates)."
                ),
                standard=(
                    f"Week one closes: {week_kb} mAh from the keyboard, "
                    f"{week_mouse} mAh from the mouse's cell, averages of "
                    f"{week_kb_ua} µA and {week_mouse_ua} µA. Hours awake "
                    f"are {awake_share}% of the keyboard's week and "
                    f"keystrokes {week_share}%. The two days asleep cost "
                    f"{weekend_kb} mAh. Awake for eight hours on all seven "
                    f"days and typed on for five, the keyboard lasts {kb_all_week} months against "
                    f"{kb_m}, on the twin's estimates."
                ),
                technical=(
                    f"Week: keyboard {week_kb} mAh ({week_kb_ua} µA), mouse "
                    f"{week_mouse} mAh ({week_mouse_ua} µA). Keystrokes "
                    f"{week_share}% of the keyboard's. Seven awake days: "
                    f"{kb_all_week} months, not {kb_m}. Estimates."
                ),
                expert=(
                    f"Week {week_kb} / {week_mouse} mAh. 7 awake days: "
                    f"{kb_all_week} vs {kb_m} months."
                ),
            ),
        ),
        (
            "Month 12: the same week, fifty-two times",
            L(
                novice=(
                    "A year of the same week. The keyboard's cells have "
                    f"about {m12_kb}% of their charge left and the mouse's "
                    f"cell about {m12_mouse}%. The two are falling at "
                    "nearly the same rate on this desk, although the mouse "
                    "has more than twice the charge to begin with, because "
                    "it draws more than twice the current. Nothing about "
                    "the devices has changed in the year. An alkaline "
                    "cell's voltage sinks slowly as it empties, and both "
                    "devices keep working through that. The figures here "
                    "are the weekly pattern averaged over the year, and "
                    "they are the twin's estimates."
                ),
                plain=(
                    f"After a year the keyboard's cells have about {m12_kb}% "
                    f"left and the mouse's about {m12_mouse}%. They fall at "
                    "close to the same rate: the mouse has more than twice "
                    "the charge and draws more than twice the current. The "
                    "figures are the weekly pattern averaged over the year "
                    "(estimates)."
                ),
                standard=(
                    f"Month 12: {m12_kb}% left in the keyboard's pair, "
                    f"{m12_mouse}% in the mouse's AA. On this desk the two "
                    "fall almost together, because the mouse's cell is 2.3 "
                    "times the size and gives up about 2.4 times the "
                    "charge a week. Averaged weekly pattern; estimates."
                ),
                technical=(
                    f"Month 12: keyboard {m12_kb}%, mouse {m12_mouse}% "
                    "remaining. Weekly average; estimates."
                ),
                expert=f"M12: {m12_kb}% / {m12_mouse}% left.",
            ),
        ),
        (
            "Month 24: two thirds gone",
            L(
                novice=(
                    "Two years in. The keyboard's cells are at about "
                    f"{m24_kb}% and the mouse's cell at about {m24_mouse}%. "
                    "The mouse has slipped a little further behind. That "
                    "gap is set by one habit: how long the mouse spends "
                    f"moving. On this desk it moves {move_min} minutes a "
                    "day. If it moved two hours a day, its cell would have "
                    f"run out after about {two_hours} months, twice over by "
                    "now. Dell publishes one battery figure for both "
                    "devices, but on this twin's estimates they do not "
                    "wear out for the same reason."
                ),
                plain=(
                    f"After two years the keyboard has about {m24_kb}% left "
                    f"and the mouse about {m24_mouse}%. The mouse's rate "
                    "depends on how long it moves each day: at two hours a "
                    f"day and not {move_min} minutes, its cell would last "
                    f"about {two_hours} months (estimate). One figure from "
                    "Dell covers two devices that run down for different "
                    "reasons."
                ),
                standard=(
                    f"Month 24: {m24_kb}% in the keyboard, {m24_mouse}% in "
                    "the mouse. The mouse's slope is set by movement time: "
                    f"{move_share}% of its cell's weekly charge goes to "
                    f"{move_min} minutes of movement a day, and at two "
                    f"hours a day the AA lasts {two_hours} months on the "
                    "twin's estimates."
                ),
                technical=(
                    f"Month 24: keyboard {m24_kb}%, mouse {m24_mouse}%. "
                    f"Movement is {move_share}% of the mouse's draw; at "
                    f"2 h/day the AA lasts {two_hours} months. Estimates."
                ),
                expert=(
                    f"M24: {m24_kb}% / {m24_mouse}%. 2 h/day of movement: "
                    f"{two_hours} months."
                ),
            ),
        ),
        (
            f"Month {mouse_m}: the mouse's AA is spent",
            L(
                novice=(
                    f"After {mouse_m} months the mouse's cell has given up "
                    "all the charge this twin counts on, and the mouse "
                    "stops. The mouse has a low-battery light that comes "
                    "on some time before this; Dell does not publish when. "
                    f"The keyboard still has about {kb_at_mouse}% left, "
                    f"about {kb_left_m} more months. So the mouse runs out "
                    "first, just short of Dell's 36 months, on a desk "
                    f"where it moves only {move_min} minutes a day. To "
                    "reach the full 36 months on these estimates it would "
                    f"have to move no more than about {claim_min} minutes a "
                    "day. A new AA goes in and the mouse carries on."
                ),
                plain=(
                    f"At {mouse_m} months the mouse's AA is spent. Its "
                    "low-battery light comes on earlier; Dell gives no "
                    f"threshold. The keyboard has about {kb_at_mouse}% "
                    f"left, {kb_left_m} more months. The mouse reaches 36 "
                    f"months only if it moves under about {claim_min} "
                    "minutes a day (estimate). It gets a new AA."
                ),
                standard=(
                    f"Month {mouse_m}: the AA's {mouse_cap} mAh is drawn "
                    "and the mouse stops. Dell lists a low-battery LED and "
                    f"no threshold. The keyboard holds {kb_at_mouse}%, "
                    f"{kb_left_m} months at this week. On the twin's "
                    "estimates the mouse meets 36 months only below "
                    f"{claim_min} minutes of movement a day. The trace "
                    "fits a second AA and follows the first cell's ledger "
                    "no further."
                ),
                technical=(
                    f"Mouse cell spent at {mouse_m} months; keyboard at "
                    f"{kb_at_mouse}%. 36 months needs under {claim_min} "
                    "min/day of movement. Estimates."
                ),
                expert=(
                    f"AA spent at {mouse_m} months. 36 needs < {claim_min} "
                    "min/day moving."
                ),
            ),
        ),
        (
            f"Month {kb_m}: the keyboard's AAA pair is spent",
            L(
                novice=(
                    f"After {kb_m} months the keyboard's two cells are "
                    "spent too, a little past Dell's 36 months. Look at "
                    f"where their {kb_cap} milliamp-hours went. About "
                    f"{kb_awake_total} went on hours awake, about "
                    f"{kb_asleep_total} on hours asleep, and about "
                    f"{kb_keys_total} on every keystroke typed in three "
                    "years. If twice as many keys had been pressed every "
                    f"day, the cells would have lasted {double_keys} "
                    f"months and not {kb_m}. The keyboard reaches 36 "
                    "months on these estimates as long as it is awake no "
                    f"more than about {claim_h} hours each working day. "
                    "The mouse is already a few months into its second "
                    "cell. Every figure for the cells and currents is this "
                    "twin's estimate; the 36 months is Dell's."
                ),
                plain=(
                    f"At {kb_m} months the keyboard's cells are spent. Of "
                    f"their {kb_cap} mAh, about {kb_awake_total} went on "
                    f"hours awake, {kb_asleep_total} on hours asleep and "
                    f"{kb_keys_total} on keystrokes. Twice the typing "
                    f"would have given {double_keys} months. The keyboard "
                    f"meets 36 months if it is awake under about {claim_h} "
                    "hours a working day. The mouse is on its second AA. "
                    "Cell and current figures are estimates."
                ),
                standard=(
                    f"Month {kb_m}: the AAA pair's {kb_cap} mAh is drawn. "
                    f"{kb_awake_total} mAh went to hours awake, "
                    f"{kb_asleep_total} to hours asleep and {kb_keys_total} "
                    "to keystrokes. Doubling the keystrokes gives "
                    f"{double_keys} months. On the twin's estimates the "
                    f"keyboard meets Dell's 36 months up to {claim_h} hours "
                    "awake a working day. The mouse is on its second AA."
                ),
                technical=(
                    f"Keyboard spent at {kb_m} months: {kb_awake_total} "
                    f"awake, {kb_asleep_total} asleep, {kb_keys_total} "
                    f"keystrokes (mAh). 2x keystrokes: {double_keys} "
                    f"months. 36 months holds to {claim_h} h awake. "
                    "Estimates."
                ),
                expert=(
                    f"AAA pair spent at {kb_m} months. 2x keys: "
                    f"{double_keys}. 36 holds to {claim_h} h awake."
                ),
            ),
        ),
    ]


def simulate() -> list[DeskState]:
    """The desk's story as pure data."""
    rows = _run()
    prose = _prose(rows)
    if len(prose) != len(rows):
        raise ValueError("every step needs its prose")
    states: list[DeskState] = []
    for row, (label, description) in zip(rows, prose):
        active, flow = _active(row)
        states.append(
            DeskState(
                label=label,
                description=description,
                active_regions=active,
                flow_regions=flow,
                **row,
            )
        )
    return states


ESTIMATE_NOTE = L(
    novice=(
        "Dell publishes the 36 months and the three batteries in the box, "
        "and nothing about how much charge they hold or how much current "
        "the keyboard and mouse draw. Every milliamp-hour and microamp on "
        "this page comes from this twin's own estimates."
    ),
    standard=(
        "Dell states up to 36 months, two AAA cells and one AA. The "
        "capacities, every current and the usage pattern are the twin's "
        "estimates."
    ),
    expert="36 months and cell counts are Dell's; all else estimated.",
)

AVERAGE_NOTE = L(
    novice=(
        "From the first weekend onward the trace jumps by months. The "
        "figures at those steps take the first week's pattern and repeat "
        "it, averaged over the days."
    ),
    standard=(
        "After week one the trace repeats the weekly pattern, averaged over "
        "the days."
    ),
    expert="Beyond week one: weekly average.",
)
