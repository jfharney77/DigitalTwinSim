"""A leak, a clock and 36 servers: what is stopped cleanly, and how much water that costs.

The ledger splits the servers into working, shut down in good order and stopped
in the middle of their work. Liters are always time multiplied by the leak.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CLOCK_S, LITERS_PER_MINUTE, LONGEST_S, SERVERS, SHUTDOWN_S
from .leveling import L

ACT_PHASE = "drip"
ACT_TITLE = "A wet rope, and a clock that decides who goes first"
INTRO = L(
    novice="Some racks of computers are cooled with water, and one day a pipe drips. Close the water at once, and the floor stays dry, but every computer stops in the middle of its work. Let it drip for a minute or two, "
           "and they can save what they are doing first. This controller has a clock that decides how long it may drip.",
    standard="In a water-cooled rack a leak asks for two things that exclude each other: a dry floor and a clean stop. The controller settles it with a clock of 0 to 300 seconds. Nothing is closed until it "
             "ends or a console says that all servers are off.",
    expert="Leak response with a 0 to 300 s watchdog: trade liters on the floor for a clean shutdown.")

GRID = 32


def closes_at(clock: int, needs: int, console: str) -> int:
    """Seconds until the valves close. ``console`` is "reports", "silent" or "asks" for more time."""
    if clock == 0 or console == "silent":
        return clock
    return needs if console == "asks" else min(clock, needs)


def off_cleanly(seconds: int, needs: int, console: str = "reports") -> int:
    """Servers that have shut down in good order after ``seconds``, if a console has told them to."""
    return 0 if console == "silent" else min(SERVERS, SERVERS * seconds // needs)


def liters(seconds: int) -> float:
    return round(seconds / 60 * LITERS_PER_MINUTE, 2)


def book(working: int, clean: int, hard: int):
    return ledger("What the servers are doing", "servers", [("Working", working), ("Shut down in good order", clean), ("Stopped in the middle of work", hard)], "Servers in the rack", "illustrative")


def _wet(l: float) -> list[tuple]:
    n = 1 + round(l * 8)
    left = 12
    return [("good", left), ("second", n), ("good", GRID - left - n)]


def _step(label: str, when: str, *, wet: bool, clock: int | None, seconds: int, console: str, closed: bool, prose: dict[str, str], hold: int = 3) -> dict:
    clean = off_cleanly(seconds, SHUTDOWN_S, console) if wet else 0
    hard = SERVERS - clean if closed else 0
    working = SERVERS - clean - hard
    l = liters(seconds) if wet else 0
    stopped = "stopped at work" if hard else "all off, work saved" if clean == SERVERS else f"{clean} off, {working} at work" if clean else "all at work"
    clock_text = "waiting" if not wet else "set to 0" if clock == 0 else f"{seconds} of {clock} s"
    says = {"silent": "no answer", "reports": "says: all off" if closed else "shuts them down"}[console] if wet and clock else "has no time" if wet else "nothing to do"
    looks = [
        look("servers", stopped, tone="warn" if hard else "good" if clean == SERVERS else "on", cells=[("on", working), ("good", clean), ("warn", hard)]),
        look("valves", "closed" if closed else "open", tone="off" if closed else "second"),
        look("pipes", "no water" if closed else "flowing", tone="off" if closed else "second"),
        look("controller", "closes the valves" if closed else "holds back" if wet else "watching", tone="on"),
        look("clock", clock_text, tone="on" if wet else "off", fill=seconds / clock if wet and clock else 0),
        look("console", says, tone="warn" if says == "no answer" else "on" if wet and clock else "off"),
        look("rope", f"{l:g} {'liter' if l == 1 else 'liters'} on the floor" if l else "just wet" if wet else "dry", tone="warn" if l else "second" if wet else "good", cells=_wet(l) if wet else [("good", GRID)]),
    ]
    lines = []
    if not closed:
        lines += [line("valves", "pipes", tone="second", weight=0.6), line("pipes", "servers", tone="second", weight=0.6)]
    if wet:
        lines.append(line("rope", "clock", "wet", tone="second", weight=0.2))
    if closed:
        lines += [line("clock", "controller", tone="on", weight=0.2), line("controller", "valves", tone="on", weight=0.2)]
    if wet and clock and console == "reports":
        lines.append(line("console", "clock", "all off", tone="good", weight=0.2) if closed else line("console", "servers", tone="on", weight=0.2))
    lit = ["servers", "valves", "rope", "controller", *(["clock"] if wet else []), *(["console"] if wet and clock else []), *([] if closed else ["pipes"])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(working, clean, hard),
                readouts=[readout("on the floor", f"{l:g} {'liter' if l == 1 else 'liters'}"), readout("since the leak", f"{seconds} s" if wet else "no leak"), readout("valves", "closed" if closed else "open")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Water instead of fans", dict(
            novice="This is a rack with 36 computers for heavy work. They get so hot that water has to carry the heat away. It comes in through two valves on the left and runs through pipes into every one of them. "
                   "Without water they can't go on for long.",
            standard="A rack of 36 servers is cooled with water, through two valves and the pipes behind them. When the valves close, the servers lose their cooling.",
            expert="DLC rack, 36 nodes, two rack isolation valves."),
             when="an ordinary day", lit=["servers", "valves", "pipes"], looks=[look("servers", "36 at work", tone="on", cells=[("on", SERVERS)]), look("valves", "open", tone="second"), look("pipes", "flowing", tone="second")],
             lines=[line("valves", "pipes", tone="second", weight=0.6), line("pipes", "servers", tone="second", weight=0.6)]),
        step(L, SETUP, "A rope that feels water", dict(
            novice="Along the floor lies a rope that notices when it gets wet. It knows wet and dry and nothing in between. The controller in the middle listens to it. It can close the valves, and it has a clock that somebody "
                   "has set beforehand.",
            standard="Rope sensors report wet or dry to the controller, which can close the two valves. Before it does, it lets a clock run down that is set to between 0 and 300 seconds.",
            expert="Rope sensors, binary. IRC drives the isolation valves after a 0 to 300 s watchdog."),
             when="the same day", lit=["rope", "tray", "controller", "power", "clock"], looks=[look("rope", "dry", tone="good", cells=[("good", GRID)]), look("clock", f"0 to {LONGEST_S} s", tone="on"), look("controller", "watching", tone="on")]),
        _step("A dry floor", "Monday, 14:00", wet=False, clock=CLOCK_S, seconds=0, console="reports", closed=False, prose=dict(
            novice="All 36 computers are at work, drawn in yellow. The floor is dry and the water flows.",
            standard="36 servers at work, water flowing, rope dry.", expert="Baseline: 36 up, no leak.")),
        _step("Clock at zero: the water stops at once", "a leak, first way", wet=True, clock=0, seconds=0, console="silent", closed=True, prose=dict(
            novice="A pipe drips on the rope. Here the clock was set to zero, so the controller closes the valves in the same moment. The floor stays as good as dry. But all 36 computers lose their water in the middle of a "
                   "job, and whatever they hadn't saved is gone.",
            standard="With the clock at 0 the valves close as soon as the rope is wet. No water to speak of reaches the floor, and all 36 servers are stopped in the middle of their work.",
            expert="Watchdog 0: valves close at t = 0. 0 l, 36 unclean stops.")),
        _step("Clock at 120: it drips, and nothing closes", "a leak, second way", wet=True, clock=CLOCK_S, seconds=30, console="reports", closed=False, prose=dict(
            novice="The same leak, but now the clock is set to 120 seconds. Thirty have passed. The valves are open, and it drips. A console, which is a program on another computer, uses the time: it tells the servers "
                   "one after another to save their work and switch off. Twelve are done, drawn in green.",
            standard="The same leak with the clock at 120 seconds. After 30 nothing has been closed, and a quarter of a liter is on the floor. The console shuts the servers down in good order, and 12 are off.",
            expert="Watchdog 120 s, t = 30: valves open, 0.25 l, 12 of 36 cleanly off.")),
        _step("All off after 90 seconds, and then it closes", "90 seconds after the leak", wet=True, clock=CLOCK_S, seconds=SHUTDOWN_S, console="reports", closed=True, prose=dict(
            novice="After 90 seconds the last computer is off, and all the work is saved. The console says so, and the controller closes the valves straight away. It doesn't wait for the last 30 seconds. The price is three "
                   "quarters of a liter under a rack full of electricity, and it was paid on purpose.",
            standard="After 90 seconds all 36 servers are off in good order. The console reports it, and the valves close then and not at 120. The price is 0.75 liters on the floor, taken on purpose.",
            expert="End-watchdog at t = 90: valves close early. 36 clean stops for 0.75 l."), hold=5),
        _step("Nobody answers, and it closes anyway", "a leak at night", wet=True, clock=CLOCK_S, seconds=CLOCK_S, console="silent", closed=True, prose=dict(
            novice="The same leak on a night when the console is down. The clock runs, the water drips, and nobody tells the computers anything. At 120 seconds the controller closes the valves without being asked. That is the "
                   "worst of both: a liter on the floor, and all 36 stopped in the middle of their work. But it ends by itself, and that is what the clock is for.",
            standard="The console is down. Nobody uses the 120 seconds, and at the end of them the valves close by themselves: one liter on the floor and 36 servers stopped at work. Without a console the clock should be "
                     "at 0. With one, it makes sure that the leak ends even when nobody speaks.",
            expert="No console: valves close on expiry at t = 120. 1 l and 36 unclean stops. Set 0 if nothing drives the watchdog."), hold=4),
    ])


def _answer(clock: int, needs: int, console: str):
    seconds = closes_at(clock, needs, console)
    clean = off_cleanly(seconds, needs, console)
    made, l = book(0, clean, SERVERS - clean), liters(seconds)
    water = f"{l:g} {'liter' if l == 1 else 'liters'}"
    if clock == 0:
        return made, "The valves close at once. The floor stays dry, and all 36 servers stop in the middle of their work.", "warn"
    if console == "silent":
        return made, f"Nobody uses the time. After {seconds} seconds the valves close, with {water} on the floor and all 36 servers stopped at work.", "warn"
    if clean == SERVERS:
        past = f" That is past the {clock} seconds on the clock, because the console kept starting the count again." if seconds > clock else ""
        return made, f"All 36 stop cleanly. The valves close after {seconds} seconds, with {water} on the floor.{past}", "good"
    return made, f"Too short: the valves close after {seconds} seconds, with {water} on the floor, and {SERVERS - clean} of the 36 servers are still at work.", "warn"


WHAT_IF = what_if(
    "Set the clock yourself",
    L(novice="Choose what the clock is set to, how long the last server needs to finish, and what the console does. Look for the shortest clock that stops everything cleanly. Then take the console away and see what is left "
             "of it.",
      standard="Choose the clock, the time the servers need and what the console does. The clock has to be as long as the slowest server needs. Longer costs nothing while the console works, and water when it doesn't.",
      expert="Watchdog sizing: at least the slowest clean shutdown; the overshoot costs liters only when the console is mute."),
    [("clock", "The clock is set to", [(f"{s} seconds", s) for s in (0, 30, 60, 90, 120, 180, 300)], 4),
     ("needs", "The last server needs", [(f"{s} seconds", s) for s in (30, 60, 90, 150, 240)], 2),
     ("console", "The console", [("reports when all are off", "reports"), ("also asks for more time", "asks"), ("is down", "silent")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="At work, or the controller deciding",
    second="Water, in the pipes or on the rope",
    good="Dry, or shut down in good order",
    warn="Stopped at work, or water on the floor",
    ledger={"Working": "on", "Shut down in good order": "good", "Stopped in the middle of work": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
