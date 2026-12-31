"""A working day of 90 watt-hours, and how much of it a plugged-in laptop takes from its battery.

The ledger splits the day into what came from the wall, what came from the battery and
what is still to come. The total is the day's work and never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import (BATTERY_WH, CHARGE_EFFICIENCY, CHARGE_START, CHEAPER_AT_NIGHT, DAY_END, DAY_START, FLOOR, LAPTOPS, LOAD_W, PEAK_END, PEAK_START, WORK_DAYS)
from .leveling import L

ACT_PHASE = "shift"
ACT_TITLE = "Follow one laptop through its day at the socket"
INTRO = L(
    novice="In the afternoon, when everybody uses electricity, it is dearest and hardest to make. An office is full of laptops, and in each one is a charged battery that nobody needs at that moment. Peak Shift is a setting that uses it: the "
           "laptop ignores the wall socket for a few hours, although the cable is in. Watch what that does for the office, and for the person who wants to go home.",
    standard="Peak Shift runs a laptop from its battery during the dearest hours although it is plugged in, and charges it again at night. In the example a third of the day's energy leaves the afternoon, and the battery is half empty when the "
             "working day ends.",
    expert="BIOS-level load shifting: battery discharge in the peak window, AC without charge until charge start. 30 of 90 Wh moved, SoC 50% at end of day.")


def from_battery(hour: float, load: float = LOAD_W, start: float = PEAK_START, end: float = PEAK_END, floor: float = FLOOR) -> float:
    """Watt-hours the battery has given by ``hour``. It stops at the lowest level allowed."""
    ran = max(0.0, min(hour, end, DAY_END) - max(start, DAY_START))
    return min(load * ran, BATTERY_WH * (1 - floor))


def work_done(hour: float, load: float = LOAD_W) -> float:
    return load * (min(max(hour, DAY_START), DAY_END) - DAY_START)


def day(hour: float, load: float = LOAD_W, start: float = PEAK_START, end: float = PEAK_END, floor: float = FLOOR) -> tuple[float, float, float]:
    """By ``hour``: from the wall, from the battery, still to come."""
    battery = from_battery(hour, load, start, end, floor)
    done = work_done(hour, load)
    return done - battery, battery, work_done(DAY_END, load) - done


def level(hour: float, load: float = LOAD_W, start: float = PEAK_START, end: float = PEAK_END, floor: float = FLOOR) -> float:
    """The battery, 0 to 1, up to the moment when charging starts."""
    return 1 - from_battery(hour, load, start, end, floor) / BATTERY_WH


def to_refill(wh: float) -> float:
    """What the wall has to give to put ``wh`` back."""
    return wh / CHARGE_EFFICIENCY


def saved_a_day(wh: float = 0.0) -> float:
    """Dollars a day for the whole office, before the loss in charging."""
    return (wh or from_battery(DAY_END)) * LAPTOPS / 1000 * CHEAPER_AT_NIGHT


def charges_a_year(wh: float = 0.0) -> float:
    return (wh or from_battery(DAY_END)) / BATTERY_WH * WORK_DAYS


def book(hour: float, load: float = LOAD_W, end: float = PEAK_END, floor: float = FLOOR):
    wall, battery, rest = day(hour, load, end=end, floor=floor)
    return ledger("One laptop's working day", "Wh", [("From the wall", round(wall, 3)), ("From the battery", round(battery, 3)), ("Still to come", round(rest, 3))], "What the day's work needs", "illustrative")


def price(hour: int) -> int:
    """How dear an hour is, in three steps. Invented, like the clock times."""
    return 3 if PEAK_START <= hour < PEAK_END else 2 if 7 <= hour < CHARGE_START else 1


def rule(hour: int) -> str:
    """What Peak Shift does in an hour, as the colour of its column."""
    return "warn" if PEAK_START <= hour < PEAK_END else "on" if PEAK_END <= hour < CHARGE_START else "good"


def _clock():
    return [(rule(h) if price(h) >= 3 - row else "off", 1) for row in range(3) for h in range(24)]


_KEY = "orange: from the battery, yellow: no charging, green: as usual"


def _step(label: str, when: str, hour: int, prose: dict[str, str], *, wall: str, gate: str, battery_gate: str, laptop: str, office: str, leaving: str = "", night: bool = False, sums: bool = False, hold: int = 3) -> dict:
    full = 1.0 if night else level(DAY_END if night else hour)
    on_battery = PEAK_START < hour <= PEAK_END
    looks = [
        look("clock", _KEY, tone="second", cells=_clock()), look("day-so-far", f"{hour:02d}:00", tone="second", fill=hour / 24),
        look("socket", wall, tone="off" if on_battery else "on"), look("mains-gate", gate, tone="warn" if gate == "shut" else "on"),
        look("laptop", laptop, tone="off" if night else "on"), look("battery-gate", battery_gate, tone="good" if battery_gate == "open" else "warn" if battery_gate == "no charging" else "second"),
        look("battery", f"{round(full * 100)}%", tone="good" if full > 0.99 else "second", fill=full),
        look("fleet", office, tone="second" if on_battery else "on", cells=[("second" if on_battery else "good" if night else "on", 100)]),
        look("person", leaving or ("gone home" if night else "at work"), tone="warn" if leaving else "off"),
    ]
    if on_battery:
        lines = [line("socket", "mains-gate", tone="off", moving=False), line("battery", "battery-gate", tone="second"), line("battery-gate", "laptop", tone="second")]
    elif night:
        lines = [line("socket", "mains-gate", tone="good", weight=0.6), line("mains-gate", "laptop", tone="good", weight=0.6), line("laptop", "battery-gate", tone="good", weight=0.6), line("battery-gate", "battery", tone="good", weight=0.6)]
    else:
        lines = [line("socket", "mains-gate"), line("mains-gate", "laptop")]
    lit = ["clock", "day-so-far", "socket", "mains-gate", "laptop", "battery", "fleet"]
    if on_battery or night or battery_gate == "no charging":
        lit.append("battery-gate")
    if leaving:
        lit.append("person")
    if sums:
        lit += ["saved", "wear"]
        looks += [look("saved", f"under ${saved_a_day():.2f} a day", tone="good"), look("wear", f"{charges_a_year():.0f} charges a year", tone="warn")]
    wh = day(hour if not night else DAY_END)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(DAY_END if night else hour),
                readouts=[readout("battery", f"{round(full * 100)}%"), readout("from the wall so far", f"{wh[0] + (to_refill(wh[1]) if night else 0):.0f} Wh"), readout("1,000 laptops take", office)])


def simulate() -> list[IdeaState]:
    back = to_refill(from_battery(DAY_END))
    return number([
        step(L, SETUP, "A laptop at the socket", dict(
            novice="A laptop stands on an office desk and is plugged into the wall. The cable feeds the laptop, and the battery at the right is only there for later. It is full, and on most days in an office nobody touches it. In the same "
                   "building there are 999 more like it.",
            standard="A laptop on a desk, with its charger in the wall all day and a full battery that it does not use. The office has a thousand of them. In the example each draws 10 W on average and holds 60 Wh.",
            expert="AC-attached notebook, 10 W average, 60 Wh pack idle at 100%. Fleet of 1,000."),
             when="any working day", lit=["socket", "laptop", "battery", "fleet"], looks=[look("battery", "100%", tone="good", fill=1.0), look("laptop", f"{LOAD_W:g} W"), look("fleet", "1,000 laptops", cells=[("on", 100)])],
             lines=[line("socket", "mains-gate"), line("mains-gate", "laptop")]),
        step(L, SETUP, "Three times of day", dict(
            novice="The chart at the top is one day, from midnight to midnight. A tall column is an hour in which electricity is dear. The colours show the setting. In the orange hours the laptop lives on its battery. In the yellow hours it uses the wall "
                   "again, but the battery is left as it is. In the green hours everything is as usual, and the battery may be charged.",
            standard="Peak Shift knows three times: start at 13:00, end at 16:00 and charge start at 22:00. Orange hours run on the battery, yellow ones on the wall without charging, green ones as usual. Tall columns are dear hours. The times and prices are examples.",
            expert="Start 13:00, end 16:00, charge start 22:00. Orange: battery. Yellow: AC, no charge. Green: normal. Column height is an example tariff."),
             when="in the settings", lit=["clock", "mains-gate", "battery-gate"], looks=[look("clock", _KEY, tone="second", cells=_clock()), look("mains-gate", "shuts at 13"), look("battery-gate", "opens at 22")]),
        _step("Eight o'clock, plugged in and full", "08:00", 8, dict(
            novice="The working day begins. The cable is in and the battery is full. The day's work will need 90 watt-hours, a small amount, about as much as boiling a litre of water.",
            standard="The day starts with a full battery and the cable in. Nine hours at 10 W will need 90 Wh.", expert="08:00: 100% SoC, AC attached. 90 Wh ahead."),
              wall="10 W", gate="open", battery_gate="idle", laptop="10 W", office="10 kW"),
        _step("One o'clock, and nothing has happened yet", "13:00", 13, dict(
            novice="Five hours have gone by. Everything the laptop used came out of the wall. In this minute the orange hours begin.",
            standard="50 Wh so far, all from the wall, and the battery is untouched. The dear hours start now.", expert="13:00: 50 Wh from AC, SoC 100%. Peak window opens."),
              wall="10 W", gate="open", battery_gate="idle", laptop="10 W", office="10 kW"),
        _step("Three hours without the wall", "16:00", 16, dict(
            novice="Since one o'clock the laptop has taken nothing from the wall, although the cable never left the socket. The battery did the work, and it is half empty now. Nobody at the desk noticed anything. A thousand laptops did the same, and "
                   "the building needed ten kilowatts less, about as much as five kettles.",
            standard="For three hours the socket gave nothing while the plug was in it. The battery supplied 30 Wh, a third of the day's work, and went down to 50%. Across a thousand laptops that took 10 kW off the dearest hours.",
            expert="13:00 to 16:00: 0 W AC, 30 Wh from the pack, SoC 50%. Fleet: 10 kW shed for 3 h."),
              wall="0 W", gate="shut", battery_gate="to laptop", laptop="10 W", office="0 kW", hold=5),
        _step("Five o'clock, and someone wants to leave", "17:00", 17, dict(
            novice="The laptop has been living on the wall again for an hour, but its battery may not be charged before ten in the evening. Now its owner packs up for the train. It was plugged in all day, and it is half empty. The office got the benefit, and this "
                   "person pays for it.",
            standard="After 16:00 the mains feeds the laptop again, but not the battery. Whoever unplugs now leaves with 50% after nine hours at a socket. The benefit is the building's, and the cost falls on somebody else.",
            expert="AC resumed, charge inhibited until 22:00. Leaves at 50% SoC. Benefit and cost fall on different parties."),
              wall="10 W", gate="open", battery_gate="no charging", laptop="10 W", office="10 kW", leaving="leaves with 50%", hold=4),
        _step("Five in the morning, full again, and the bill", "05:00, the next day", 5, dict(
            novice=f"The laptops that stayed at the socket were charged in the cheap hours of the night. To put 30 watt-hours back, {back:.0f} had to come out of the wall, because charging wastes a little. For the whole office the day saved less than $4.50. And every battery has "
                   "been used for half a charge that it would not have needed, which makes 125 full charges in a year.",
            standard=f"Charging began at 22:00 and took {back:.0f} Wh to return 30. At 15 cents less by night a thousand laptops save under $4.50 a day, a little over a dollar a laptop each year. Against that stand 125 extra charges a year on every battery. It pays only where the peak itself has "
                     "a price.",
            expert=f"Recharge {back:.0f} Wh for 30 at 88%. Under $4.50 a day for the fleet against 125 extra cycles a year each. Only a demand charge makes the case."),
              wall=f"{back:.0f} Wh by night", gate="open", battery_gate="open", laptop="asleep", office=f"{back:.0f} kWh by night", night=True, sums=True, hold=4),
    ])


def _answer(load: float, hours: int, floor: float):
    end = PEAK_START + hours
    moved = from_battery(DAY_END, load, end=end, floor=floor)
    left = round(level(DAY_END, load, end=end, floor=floor) * 100)
    idle = moved / load
    share = round(moved / work_done(DAY_END, load) * 100)
    early = f" It reached its lowest level after {idle:.1f} hours and went back to the wall." if idle < hours - 1e-9 else ""
    tone = "warn" if left <= 30 else "on" if left < 75 else "good"
    return book(DAY_END, load, end, floor), f"{share}% of the day came from the battery, and at five o'clock it is at {left}%.{early}", tone


WHAT_IF = what_if(
    "Set it for your office",
    L(novice="Choose how hard the laptops work, how long the dear hours last and how far the battery may go down. Look for a setting that still sends people home with most of a battery, and see how little it then moves.",
      standard="Choose the load, the length of the window and the lowest level. A high level protects whoever leaves early, and it takes the effect away with it.",
      expert="Load, window, SoC floor. The floor trades shifted energy against end-of-day charge."),
    [("load", "Each laptop draws", [("6 W, reading", 6), ("10 W, office work", 10), ("20 W, video calls", 20), ("30 W, heavy work", 30)], 1),
     ("hours", "Dear hours, from 13:00", [("1 hour", 1), ("2 hours", 2), ("3 hours", 3), ("4 hours", 4)], 2),
     ("floor", "Lowest battery level", [("15%", 0.15), ("20%", 0.20), ("50%", 0.50), ("80%", 0.80)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="From the wall, or an hour with no charging",
    second="Power from the battery, and the clock",
    good="An ordinary hour, or charging",
    warn="A dear hour, a shut gate or a cost",
    ledger={"From the wall": "on", "From the battery": "second", "Still to come": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
