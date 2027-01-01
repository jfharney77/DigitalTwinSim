"""Twenty openings of a lid in ten years, and what is left of them in the log.

The ledger sorts the openings into those noted with the power on, those noted with
it off and those that left no trace. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CELL_YEARS, HALVES, PLUG_OUT, YEARS
from .leveling import L

ACT_PHASE = "watch"
ACT_TITLE = "Open a lid twenty times, and look which times are in the log"
INTRO = L(
    novice="Under the lid of a server, which is a computer in a computer room, sits a small switch. When the lid comes off, the switch springs up, and the server writes that down. Somebody who wants to look inside unseen pulls the plug "
           "first. Watch whether that helps them, and when.",
    standard="A PowerEdge server notes when its lid is opened. It does so even with the plug pulled out, because a coin cell keeps the switch awake. When the cell is flat, only openings with the plug in are noted, and the log looks as good as ever.",
    expert="Intrusion detection on VBAT: AC-off events are logged at the next power-up, as long as the CR2032 lives.")

#: A plan for the cells: the years in which every server gets a new one.
Plan = tuple[int, ...]
NEVER: Plan = ()


def every(years: int) -> Plan:
    return tuple(range(years, YEARS, years))


def cell_alive(half: int, plan: Plan, life: int) -> bool:
    """Whether the cell still works in this half-year, given when it was last changed."""
    newest = max((y for y in (0, *plan) if 2 * y <= half), default=0)
    return half < 2 * (newest + life)


def noted(half: int, plan: Plan, life: int, switch: bool = True) -> str:
    """What the log says about this half-year's opening: ``on``, ``off`` or nothing."""
    if not switch:
        return ""
    if half not in PLUG_OUT:
        return "on"
    return "off" if cell_alive(half, plan, life) else ""


def count(plan: Plan, life: int = CELL_YEARS, switch: bool = True) -> tuple[int, int, int]:
    all_of_them = [noted(h, plan, life, switch) for h in range(HALVES)]
    return all_of_them.count("on"), all_of_them.count("off"), all_of_them.count("")


def book(on: int, off: int, lost: int):
    return ledger("Twenty openings of a lid", "openings", [("Noted, power on", on), ("Noted, power off", off), ("Not noted", lost)], "Every opening in ten years", "arithmetic")


def _log(plan: Plan, life: int, switch: bool = True) -> list[tuple[str, int]]:
    tone = {"on": "on", "off": "second", "": "warn"}
    return [(tone[noted(h, plan, life, switch)], 1) for h in range(HALVES)]


def _cells(plan: Plan, life: int) -> list[tuple[str, int]]:
    return [("good" if cell_alive(h, plan, life) else "off", 1) for h in range(HALVES)]


def _step(label: str, when: str, plan: Plan, prose: dict[str, str], *, life: int = CELL_YEARS, switch: bool = True, alive: bool = True, flat_years: str = "", hold: int = 3) -> dict:
    """The upper half of the map shows one opening with the plug out, the lower half all twenty."""
    on, off, lost = count(plan, life, switch)
    watching = switch and alive
    looks = [
        look("plug", "pulled out", "off"),
        look("supply", "dark", "off"),
        look("lid", "open", "on"),
        look("switch", ("awake" if alive else "asleep") if switch else "none fitted", "on" if watching else "off"),
        look("cell", ("good" if alive else "flat") if switch else "for the clock only", "good" if alive else "off"),
        look("notice", "all is well" if alive else ("\"may not work\""), "off" if alive else "warn"),
        look("who", "unknown", "off"),
        look("log", f"{on} power on, {off} power off, {lost} missing", "warn" if lost else "good", cells=_log(plan, life, switch)),
        look("years", (flat_years or "good all the time") if switch else "doesn't matter here", "off" if not switch else ("warn" if flat_years else "good"), cells=_cells(plan, life) if switch else [("off", HALVES)]),
    ]
    lines = [line("plug", "supply", tone="off", weight=0.2, moving=False)]
    if switch:
        lines += [line("supply", "switch", tone="off", weight=0.2, moving=False), line("lid", "switch", tone="on" if watching else "off", weight=0.2, moving=watching)]
    if watching:
        lines += [line("cell", "switch", tone="good", weight=0.4), line("switch", "log", tone="second", weight=0.4)]
    if switch and not alive:
        lines.append(line("cell", "notice", tone="warn", weight=0.2))
    lit = ["lid", "log", *(["switch"] if watching else []), *(["cell", "years"] if switch else []), *(["notice"] if not alive else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(on, off, lost),
                readouts=[readout("without the plug the watch is kept by", "the coin cell" if watching else "nothing"), readout("openings that left no trace", str(lost))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A switch under the lid", dict(
            novice="This is a server seen from the side, with a lid on top. Under the edge of the lid is a small switch. When the lid is on, it is pressed down. When the lid comes off, it springs up, and the server writes a line in its log. That goes well as "
                   "long as the server has power.",
            standard="A small switch sits under the lid. When the lid comes off with the power on, the server writes \"The chassis is open while the power is on\" in its log. Changing a fan does that.",
            expert="Lid switch, SEC0031 to the Lifecycle Log on open with AC present."),
             when="an ordinary day", lit=["plug", "supply", "switch", "lid"],
             looks=[look("plug", "plugged in", "on"), look("supply", "running", "on"), look("lid", "open", "on"), look("switch", "springs up", "on")],
             lines=[line("plug", "supply", weight=0.4), line("supply", "switch", weight=0.4), line("lid", "switch", weight=0.2), line("switch", "log", weight=0.4)]),
        step(L, SETUP, "Twenty openings in ten years", dict(
            novice="The upper strip stands for a small row of servers over ten years. Each square is one opening of a lid. Fourteen times the plug was in, in yellow. Six times, in blue, the server had been unplugged first: to change a board, to carry it to "
                   "another rack, or for a reason that nobody gave. Which of them the log knows about comes next. The strip below shows how the coin cells were at that time.",
            standard="The upper strip has a square for each of 20 openings in ten years: 14 with the plug in, in yellow, and six with it out, in blue. What the log says of them comes next. The strip below is the state of the coin cells in the same half-year.",
            expert="20 events over 10 years: 14 AC on, 6 AC off. Lower strip: cell state."),
             when="ten years at a glance", lit=["log", "years"],
             looks=[look("log", "14 plugged in, 6 not", "on", cells=[("second" if h in PLUG_OUT else "on", 1) for h in range(HALVES)]), look("years", "all good", "good", cells=[("good", HALVES)])]),
        _step("The plug was out, and it is in the log", "the plug is back in", every(4), dict(
            novice="Somebody pulls the plug, opens the lid, closes it and plugs the server in again. The server was off the whole time, and still it knows. A coin cell, a flat round battery the size of a coin, had kept the switch awake. As soon as there is power "
                   "again, a line appears: the chassis was open while the power was off. With good cells all twenty openings are in the log.",
            standard="The plug is out and the lid is opened. The coin cell keeps the switch awake, and when power returns the server writes \"The chassis is open while the power is off\". With good cells in every server all six such openings are noted.",
            expert="AC off, lid open: latched on VBAT, SEC0033 at next power-up. 6 of 6 caught."), hold=5),
        _step("The same in servers without a switch", "for comparison", NEVER, dict(
            novice="If the servers had no such switch, nothing would be noted, neither with the plug in nor with it out. Every opening would have to be known from somebody's memory. The coin cell is there all the same, but only for the clock.",
            standard="Without a switch none of the 20 openings leaves a trace. This is what the small part is worth when everything about it works.",
            expert="No detection: 0 of 20."), switch=False, hold=3),
        _step("The cells go flat, and the log looks fine", "the ninth year", NEVER, dict(
            novice=f"Nobody ever changes the cells. In this story they last {CELL_YEARS} years. After that everything still seems in order: the fourteen openings with the plug in are noted as always. The six without it are missing. The server does say that the detection "
                   "may not work, but it files this as information, among hundreds of such lines.",
            standard=f"The cells are never changed and go flat after {CELL_YEARS} years. All 14 openings with the plug in are still noted, so the log looks healthy. All six without it are gone. The server says that detection \"may not work\", as an entry marked "
                     "information.",
            expert=f"CR2032 dead from year {CELL_YEARS}: SEC0031 intact, SEC0033 silent, BAT0022 at informational level."), alive=False, flat_years=f"flat from year {CELL_YEARS + 1} on", hold=5),
        _step("Changed when somebody noticed", "the seventh year", (6,), dict(
            novice="Here somebody reads the line and has the cells changed, a year after they went flat. From then on every opening is noted again. One fell into the year between, and it stays missing. A new cell can't tell what happened before it was "
                   "put in.",
            standard="The cells are changed a year after they went flat. One opening happened in that year, and it left no trace. A new cell brings the watch back and not the missing line.",
            expert="Replaced at year 6: one AC-off event lost for good."), flat_years="flat for one year", hold=3),
        _step("Changed on a date, before they go flat", "every fourth year", every(4), dict(
            novice="The simplest way is a date in the calendar. Every fourth year all servers get a new cell, whether they need it or not. The cell costs next to nothing. The work is that each server has to be switched off for it. All twenty openings are in the log. "
                   "It still doesn't say who it was.",
            standard="Every fourth year all cells are changed before they can fail. All 20 openings are noted. The price is that each server has to be switched off for it, and who opened the lid the log never says.",
            expert="Preventive swap every 4 years, one outage window each: 20 of 20. Attribution still none."), hold=4),
    ])


_PLANS: list[tuple[str, Plan]] = [("Never", NEVER), ("Once, after 4 years", (4,)), ("Once, after 6 years", (6,)), ("Every 4 years", every(4)), ("Every 3 years", every(3))]


def _answer(plan: Plan, life: int, plug: str):
    on, off, lost = count(plan, life)
    if plug == "in":                    # everybody leaves the plug in
        on, off, lost = HALVES, 0, 0
        return book(on, off, lost), "With the plug in, the state of the cell makes no difference. All 20 openings are noted.", "good"
    if lost:
        said = f"{lost} of the 6 openings without the plug {'has' if lost == 1 else 'have'} left no trace. The 14 with it are all there, so the log looks complete."
        return book(on, off, lost), said, "warn"
    return book(on, off, lost), "All 20 openings are noted, the 6 without the plug as well.", "good"


WHAT_IF = what_if(
    "Look after the cells yourself",
    L(novice="Choose when the coin cells are changed, how long one lasts, and whether people pull the plug before they open a lid. Find the longest wait that loses nothing. Watch the first number: it hardly ever shows you that something is wrong.",
      standard="Choose when the cells are changed, how long they last, and whether the plug is pulled. With a cell life of five years, look for the schedules that lose nothing. The first row never warns you.",
      expert="Swap schedule × cell life × AC state. The AC-on row is insensitive to the cell."),
    [("plan", "Cells are changed", _PLANS, 0),
     ("life", "A cell lasts", [(f"{n} years", n) for n in (3, CELL_YEARS, 7, 10)], 1),
     ("plug", "When a lid is opened", [("The plug is out six times", "out"), ("The plug is always in", "in")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Noted with the power on, or an open lid",
    second="Noted with the power off",
    good="The cell is good, or nothing is missing",
    warn="Not noted, or something is wrong",
    off="No power, a flat cell, or nothing to say",
    ledger={"Noted, power on": "on", "Noted, power off": "second", "Not noted": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
