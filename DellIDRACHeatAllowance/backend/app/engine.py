"""Twelve months of hours at a server's air inlet, and two allowances that are counted from them.

The ledger splits the last 8,760 hours into those below the first line, those
between the lines and those above the second. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import HEAT_WAVE, HOT_LINE, HOT_SHARE, JULY, JUNE, SEPTEMBER, SQUARE_HOURS, WARM_LINE, WARM_SHARE, WARNING_AT, YEAR_HOURS
from .leveling import L

ACT_PHASE = "warm-year"
ACT_TITLE = "Turn the cooling off, and count the warm hours of a year"
INTRO = L(
    novice="A server breathes the air of its room. It can stand hot air, but only for some hours in a year. Nobody feels how many of those hours are already gone. So a small chip in the server writes them down. Watch one "
           "summer go by, in which no single day is too hot and the year is.",
    standard="A PowerEdge server may breathe air above 40 °C for one hour in ten over a year, and above 45 °C for one in a hundred. Its management chip, the iDRAC, adds those hours up over the last twelve months and writes "
             "a warning at eight tenths of the allowance.",
    expert="iDRAC inlet temperature history: bands above 42 and 47 °C, 10% and 1% of a rolling 12 months, events at 8/10% and 0.8/1%.")

WARM_HOURS = WARM_SHARE * YEAR_HOURS
HOT_HOURS = HOT_SHARE * YEAR_HOURS


def counted(warm: int, hot: int) -> tuple[int, int]:
    """Hours for the first allowance and for the second. An hour above the upper line counts for both."""
    return warm + hot, hot


def message(hours: float, allowance: float) -> str:
    """What the chip writes for one allowance."""
    if hours >= allowance:
        return "critical"
    return "warning" if hours >= WARNING_AT * allowance else "quiet"


def add(*spells: tuple[int, int]) -> tuple[int, int]:
    return sum(s[0] for s in spells), sum(s[1] for s in spells)


def book(warm: int, hot: int):
    return ledger("Air at the server's inlet, the last twelve months", "hours",
                  [(f"Below {WARM_LINE} °C", YEAR_HOURS - warm - hot), (f"Between {WARM_LINE} and {HOT_LINE} °C", warm), (f"Above {HOT_LINE} °C", hot)], "Twelve months", "arithmetic")


def squares(warm: int, hot: int):
    """The year, 24 hours to a square: ordinary hours blue, warm yellow, hot orange."""
    w, h = round(warm / SQUARE_HOURS), round(hot / SQUARE_HOURS)
    return [("on", w), ("warn", h), ("second", YEAR_HOURS // SQUARE_HOURS - w - h)]


_TONE = {"quiet": "good", "warning": "warn", "critical": "warn"}
_AIR = {"normal": ("air-normal", "second"), "warm": ("air-warm", "on"), "hot": ("air-hot", "warn")}


def _step(label: str, when: str, spells: list[tuple[int, int]], prose: dict[str, str], *, air: str, street: str, cooler: bool, hold: int = 3) -> dict:
    warm, hot = add(*spells)
    first, second = counted(warm, hot)
    one, two = message(first, WARM_HOURS), message(second, HOT_HOURS)
    worst = max((one, two), key=("quiet", "warning", "critical").index)
    zone, tone = _AIR[air]
    looks = [
        look("cooler", "running" if cooler else "off", tone="second" if cooler else "off"),
        look("street", street, tone="second" if air == "normal" else tone),
        look(zone, "now", tone=tone),
        look("idrac", "nothing to say" if worst == "quiet" else f"writes: {worst}", tone=_TONE[worst]),
        look("warm-glass", f"{first} of {WARM_HOURS:.0f} h", tone=_TONE[one] if first else "off", fill=min(1.0, first / WARM_HOURS)),
        look("hot-glass", f"{second} of {HOT_HOURS:.0f} h", tone=_TONE[two] if second else "off", fill=min(1.0, second / HOT_HOURS)),
        look("year", f"{YEAR_HOURS - first:,} ordinary hours, {first} counted", tone="on" if first else "second", cells=squares(warm, hot)),
    ]
    lines = [line("cooler" if cooler else "street", "inlet", tone=tone), line("inlet", "idrac", tone=tone)]
    if first:
        lines.append(line("idrac", "warm-glass", tone=_TONE[one]))
    if second:
        lines.append(line("idrac", "hot-glass", tone=_TONE[two]))
    lit = ["year", zone, "idrac", "cooler" if cooler else "street", *(["warm-glass"] if first else []), *(["hot-glass"] if second else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(warm, hot),
                readouts=[readout(f"share above {WARM_LINE} °C", f"{100 * first / YEAR_HOURS:.1f}% of 10%"), readout(f"share above {HOT_LINE} °C", f"{100 * second / YEAR_HOURS:.2f}% of 1%")])


def simulate() -> list[IdeaState]:
    summer = [JUNE, JULY, HEAT_WAVE, SEPTEMBER]
    return number([
        step(L, SETUP, "A server breathes the room", dict(
            novice="Fans pull air in at the front of a server and blow it out at the back. At the front sits a small thermometer. Cooling the air costs a lot of electricity, so some halls just open the window and take the "
                   "air from outside. Most of the year that is cold enough.",
            standard="Every server measures the air at its front. A hall can cool that air with a machine, or save the machine and use the air from outside, which is cool enough for most of the year.",
            expert="Inlet sensor at the front. Mechanical cooling against free air."),
             when="any day", lit=["cooler", "street", "inlet"],
             looks=[look("cooler", "running", tone="second"), look("street", "18 °C", tone="second"), look("air-normal", "now", tone="second")], lines=[line("cooler", "inlet", tone="second")]),
        step(L, SETUP, "Two lines and two allowances", dict(
            novice="There are two lines on the thermometer, at 42 and at 47 degrees. The server may spend 876 hours of a year above the first. That is one hour in ten, or 36 and a half days. Above the second it may spend 88, not "
                   "quite four days. The chip fills a bar for each.",
            standard="The lines are 42 and 47 °C, which are the published limits of 40 and 45 plus 2 degrees for the sensor's error. 10% of a year, 876 hours, may lie above the first, and 1%, 88 hours, above the second. The chip "
                     "warns at eight tenths of either.",
            expert="42/47 °C = 40/45 + 2 margin. 876 h and 87.6 h a year; warning at 80% of each."),
             when="in the manual", lit=["idrac", "warm-glass", "hot-glass", "air-warm", "air-hot"],
             looks=[look("air-warm", "876 h", tone="on"), look("air-hot", "88 h", tone="warn"), look("warm-glass", "876 h a year", tone="on", fill=0), look("hot-glass", "88 h a year", tone="warn", fill=0)]),
        _step("A year with the cooling machine", "last May", [], dict(
            novice="The machine cools the hall, and the air at the server never gets near the first line. All the squares are blue. Both bars are empty, and the electricity bill is high.",
            standard="With mechanical cooling all 8,760 hours lie below 42 °C. Nothing is counted.",
            expert="Mechanical cooling: 0% in either band."), air="normal", street="24 °C", cooler=True),
        _step("The machine is off, and June is over", "30 June", summer[:1], dict(
            novice="The hall saves the electricity and opens the window. June is hot. For 500 hours the air at the server was above 42 degrees. Nothing breaks and nobody notices. The first bar is more than half full.",
            standard="On outside air June brings 500 hours above 42 °C, 5.7% of a year. The server runs as always, and the chip says nothing yet.",
            expert="Free air: 500 h, 5.7%. No event."), air="warm", street="43 °C", cooler=False),
        _step("A warning is written", "31 July", summer[:2], dict(
            novice="At the end of July it is 701 hours, eight tenths of what is allowed. The chip writes a warning. Nothing about this last hour was special. It was only the 701st.",
            standard="Hour 701 passes 8% of the year, and the chip writes its first warning. The hour itself was like the 700 before it.",
            expert="701 h, 8.0%: warning event, first band."), air="warm", street="43 °C", cooler=False),
        _step("A heat wave", "12 August", summer[:3], dict(
            novice="For some afternoons the air climbs over the second line, to 48 degrees. Such an hour counts twice, because it is above both lines. The small bar fills quickly: 40 hours are almost half of it.",
            standard="40 hours go above 47 °C and count for both allowances. The first stands at 8.9%, and the second, which has room for only 88 hours, is almost half used.",
            expert="+79 h, 40 of them in the upper band, counted in both: 8.9% and 0.46%."), air="hot", street="48 °C", cooler=False),
        _step("The allowance is used up", "20 September", summer, dict(
            novice="On a warm day in September the first bar is full: 876 hours. The chip calls it critical. No single hour of this summer was forbidden, and the year was. The server goes on running. It has only had more warmth "
                   "than it was made for, and that is written down.",
            standard="Hour 876 is reached and the chip writes a critical event. The server neither stops nor slows. Each hour was allowed, and their sum isn't. The second allowance has passed its own warning too, with 71 of 88 hours.",
            expert="876 h, 10.0%: critical, first band. Upper band 71 h, 0.81%: warning. No shutdown, just events."), air="warm", street="43 °C", cooler=False, hold=5),
        _step("The only cure is time", "30 June, a year later", summer[1:], dict(
            novice="The cooling machine is on again, and the hall pays for it. Last June's hours are now more than a year old and drop out of the count, so 376 are left. The hot days of August are still in the small bar, and its warning stays "
                   "until next August. Nobody can wipe the book.",
            standard="With the machine back on, no hour is added, and the 500 of last June have left the twelve months. The first allowance is back at 4.3%. The second still holds its 71 hours until August. The record can't be cleared by "
                     "the owner.",
            expert="Rolling window sheds June: 376 h, 4.3%. Upper band still 0.81%. History can't be cleared in the field."), air="normal", street="42 °C", cooler=True, hold=4),
    ])


def _answer(warm: int, hot: int):
    first, second = counted(warm, hot)
    one, two = message(first, WARM_HOURS), message(second, HOT_HOURS)
    line_ = f"{first} of 876 hours above {WARM_LINE} °C and {second} of 88 above {HOT_LINE}"
    if "critical" in (one, two):
        which = "Both allowances are" if one == two else "The larger allowance is" if one == "critical" else "The small allowance is"
        return book(warm, hot), f"{which} used up: {line_}.", "warn"
    if "warning" in (one, two):
        return book(warm, hot), f"A warning is written: {line_}.", "on"
    return book(warm, hot), f"The chip has nothing to say: {line_}.", "good"


WHAT_IF = what_if(
    "Make your own summer",
    L(novice="Choose how many hours of the year were warm, and how many were really hot. Try to use up the small allowance while the large one is almost empty.",
      standard="Choose the hours between the lines and above the second. The small allowance can be gone after 88 hours with the large one at a tenth.",
      expert="Hours in each band. Upper-band hours count in both."),
    [("warm", f"Hours between {WARM_LINE} and {HOT_LINE} °C", [(f"{h}", h) for h in (0, 20, 200, 305, 500, 701, 740, 805, 876)], 1),
     ("hot", f"Hours above {HOT_LINE} °C", [(f"{h}", h) for h in (0, 10, 40, 71, 88, 120)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Between 42 and 47 °C",
    second="Below 42 °C",
    good="Well inside the allowance",
    warn="Above 47 °C, or a warning is written",
    ledger={"Below 42 °C": "second", "Between 42 and 47 °C": "on", "Above 47 °C": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
