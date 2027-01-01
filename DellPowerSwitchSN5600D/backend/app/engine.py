"""Four switches with supplies of their own, and four that live on the rack's bar.

The ledger follows the 3,760 W that four switches need: from their own supplies,
from the bar, or missing. The total never moves.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import NEED_W, OWN_SUPPLIES, REST_W, SHELF_SUPPLIES, SHELF_SUPPLY_W, SN5600_KG, SN5600D_KG, SWITCH_W, SWITCHES
from .leveling import L

ACT_PHASE = "bar"
ACT_TITLE = "Let the supplies fail, on both sides"
INTRO = L(
    novice="Four network switches stand on the left with power supplies of their own, and four on the right have none. They live on a metal bar that feeds the whole rack. "
           "The same small accidents happen on both sides. Count how many switches go dark each time.",
    standard="The SN5600D is the SN5600 without its two power supplies. It takes 48 volts from the rack's bar. Small failures then stop being the switch's business, and one large one "
             "becomes everybody's.",
    expert="SN5600 with 1+1 PSUs against SN5600D on a 48 V bus bar: independent failures against one shared domain.")

SPARES = SHELF_SUPPLIES - ceil((NEED_W + REST_W) / SHELF_SUPPLY_W)


def dark_on_cords(supplies_left: list[int]) -> int:
    """Switches with no working supply of their own."""
    return sum(1 for n in supplies_left if n == 0)


def bar_live(working: int, rest_w: int = REST_W, switched_on: bool = True) -> bool:
    """Whether the bar holds up: it is on, and the shelf can give what everything on it asks for."""
    return switched_on and working * SHELF_SUPPLY_W >= NEED_W + rest_w


def book(own: int, bar: int):
    return ledger("What four switches need", "W",
                  [("From their own supplies", own), ("From the bar", bar), ("Missing", NEED_W - own - bar)], "Four switches at 940 W", "arithmetic")


def _cords(left: list[int]) -> tuple[list, list]:
    """The left side: each switch and its two supplies, and the lines that carry power."""
    looks, lines = [look("wall-left", "on", tone="second")], []
    for i, n in enumerate(left, 1):
        looks.append(look(f"corded-{i}", "runs" if n else "dark", tone="second" if n else "off"))
        for j, side in enumerate("ab"):
            alive = j >= OWN_SUPPLIES - n
            looks.append(look(f"supply-{i}{side}", "works" if alive else "dead", tone="second" if alive else "warn"))
            lines.append(line("wall-left", f"supply-{i}{side}", tone="second" if alive else "off", weight=0.2, moving=alive))
            lines.append(line(f"supply-{i}{side}", f"corded-{i}", tone="second" if alive else "off", weight=0.2 if n == OWN_SUPPLIES else 0.4, moving=alive))
    return looks, lines


def _bar(working: int, on: bool) -> tuple[list, list]:
    """The right side: the shelf, the bar and everything on it."""
    live = bar_live(working, switched_on=on)
    tone = "on" if live else "off"
    looks = [look("wall-right", "on"), look("shelf", f"{working} of {SHELF_SUPPLIES} work" if on else "switched off", tone="on" if on else "off",
                                              cells=[("on" if on else "off", working), ("warn", SHELF_SUPPLIES - working)]),
             look("bus-bar", "48 V" if live else "0 V", tone="on" if live else "warn"), look("rest", "runs" if live else "dark", tone=tone)]
    looks += [look(f"barred-{i}", "runs" if live else "dark", tone=tone) for i in range(1, SWITCHES + 1)]
    lines = [line("wall-right", "shelf", tone=tone, weight=0.6, moving=live), line("shelf", "bus-bar", tone=tone, weight=0.9, moving=live),
             line("bus-bar", "rest", tone=tone, weight=0.7, moving=live)]
    lines += [line("bus-bar", f"barred-{i}", tone=tone, weight=0.3, moving=live) for i in range(1, SWITCHES + 1)]
    return looks, lines


def _step(label: str, when: str, prose: dict[str, str], lit: list[str], *, cords: list[int] | None = None, working: int | None = None, on: bool = True,
          hold: int = 3) -> dict:
    """The ledger counts the switches on the bar when the step shows the bar, and the corded ones otherwise."""
    looks, lines = _cords(cords) if cords else ([], [])
    if working is None:
        dark, own, fed = dark_on_cords(cords), (SWITCHES - dark_on_cords(cords)) * SWITCH_W, 0
        whose = "with supplies of their own"
    else:
        more_looks, more_lines = _bar(working, on)
        looks, lines = looks + more_looks, lines + more_lines
        live = bar_live(working, switched_on=on)
        dark, own, fed, whose = 0 if live else SWITCHES, 0, NEED_W if live else 0, "on the bar"
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(own, fed),
                readouts=[readout("switches the ledger counts", f"the four {whose}"), readout("of those, dark", str(dark))])


def simulate() -> list[IdeaState]:
    corded = [f"corded-{i}" for i in range(1, SWITCHES + 1)]
    barred = [f"barred-{i}" for i in range(1, SWITCHES + 1)]
    return number([
        step(L, SETUP, "The same switch, twice", dict(
            novice="A network switch is a box that many computers plug into so that they can talk to each other. On the left are four of the ordinary model, the SN5600, in blue. On the right, in yellow, are "
                   "four SN5600Ds. Inside they are the same: 64 sockets, the same speed, the same hunger for power.",
            standard=f"Four SN5600s on the left, four SN5600Ds on the right. Both have 64 cages of 800 Gb/s, move 51.2 Tb/s and typically draw {SWITCH_W} W with copper cables.",
            expert="SN5600 left, SN5600D right. Same 64 × 800G, same 51.2 Tb/s, 940 W typical."),
             when="before anything fails", lit=[*corded, *barred],
             looks=[*(look(i, f"{SN5600_KG} kg", tone="second") for i in corded), *(look(i, f"{SN5600D_KG} kg") for i in barred)]),
        step(L, SETUP, "Where the power comes from", dict(
            novice="Each switch on the left has two power supplies, small boxes that turn wall power into what the switch can use. The switches on the right have none. Their rack already "
                   "does that job in one place, a shelf with six big supplies, and hands the power out along a metal bar at the back.",
            standard="An SN5600 has two supplies of its own, either of which is enough. An SN5600D plugs straight into the rack's bar at 48 volts. A shelf of six 5,500 W supplies feeds that bar, "
                     "and with it the rest of the rack.",
            expert="Left: 1+1 PSUs per switch. Right: 48 V bus bar behind one 33 kW shelf, 6 × 5.5 kW."),
             when="before anything fails", lit=[f"supply-{i}{s}" for i in range(1, 5) for s in "ab"] + ["wall-left", "wall-right", "shelf", "bus-bar", "rest"],
             looks=[*_cords([OWN_SUPPLIES] * SWITCHES)[0], *(k for k in _bar(SHELF_SUPPLIES, True)[0] if k.region_id not in ("shelf", "rest")),
                    look("shelf", f"{SHELF_SUPPLIES} supplies", cells=[("on", SHELF_SUPPLIES)]), look("rest", f"{REST_W / 1000:.0f} kW")],
             lines=[*_cords([OWN_SUPPLIES] * SWITCHES)[1], *_bar(SHELF_SUPPLIES, True)[1]]),
        _step("A supply of its own dies", "Monday", dict(
            novice="On the left, one supply in the top switch dies, in orange. The other one in that switch is enough, and it carries on. Nobody notices. This is why there are two.",
            standard="One of the eight supplies on the left fails. Its partner takes the whole 940 W. No switch goes dark, and somebody has a part to change.",
            expert="One PSU lost in switch 1; its partner carries 940 W. No outage."),
              ["supply-1a", "supply-1b", "corded-1"], cords=[1, 2, 2, 2]),
        _step("The second one dies too", "Tuesday, before the spare arrives", dict(
            novice="The new part hasn't come yet, and the second supply in the same switch dies. That switch is dark. The other three have supplies of their own and never notice. Trouble on "
                   "this side stays in one box.",
            standard="Its partner fails as well. One switch is dark and 940 W is missing. The other three are not touched: on this side switches fail one at a time.",
            expert="Both PSUs of switch 1 gone: one dark, 940 W missing. Failure contained to one box."),
              ["supply-1a", "supply-1b", "corded-1"], cords=[0, 2, 2, 2]),
        _step("Two supplies die in the shelf", "Wednesday, in the other rack", dict(
            novice="Now the right side, and the same bad luck: two supplies die, this time in the shelf. The four that are left share the work, because the shelf was built with two to spare. "
                   "All four switches run on. They own nothing that could have failed, and none of them can tell that anything did.",
            standard=f"Two of the shelf's six supplies fail. The remaining four give 22,000 W, and everything on the bar needs {NEED_W + REST_W:,} W. Nothing goes dark. "
                     "Two failures that cost the left side a switch cost nothing here.",
            expert="Shelf at 4 of 6: 22 kW against 21.76 kW of load. Spares are pooled, so two failures cost no switch."),
              ["shelf", "bus-bar", *barred], working=SHELF_SUPPLIES - 2, hold=5),
        _step("The bar itself goes off", "a Saturday, two weeks later", dict(
            novice="All six supplies are fine again. Then somebody needs the bar switched off, to repair something else in the rack. All four switches on the right go dark at once, together with "
                   "everything else on the bar. They have no second cable to plug in somewhere else. The four on the left don't notice.",
            standard="The bar is switched off for a repair elsewhere in the rack, or a fault takes it down. Four switches go dark in the same moment, and 3,760 W is missing. There is no cord to "
                     "move to another outlet. The switches with cords run on.",
            expert="Bus bar down: all four dark, no alternate feed. The corded four are unaffected."),
              ["bus-bar", *barred, *corded], cords=[2, 2, 2, 2], working=SHELF_SUPPLIES, on=False, hold=4),
    ])


def _answer(on_bar: bool, failed: int, rest: int):
    if not on_bar:
        left = [OWN_SUPPLIES - min(OWN_SUPPLIES, max(0, failed - OWN_SUPPLIES * i)) for i in range(SWITCHES)]
        dark = dark_on_cords(left)
        said = "No switch goes dark." if not dark else f"{dark} of 4 switches {'is' if dark == 1 else 'are'} dark, one for each pair of supplies that failed."
        return book((SWITCHES - dark) * SWITCH_W, 0), said, "off" if dark else "good"
    working = SHELF_SUPPLIES - failed
    give, need = working * SHELF_SUPPLY_W / 1000, (NEED_W + rest) / 1000
    if bar_live(working, rest):
        return book(0, NEED_W), f"No switch goes dark. The shelf can still give {give:g} kW, and the bar needs {need:g} kW.", "good"
    return book(0, 0), f"All 4 switches go dark together. The bar needs {need:g} kW, and the shelf can give {f'only {give:g} kW' if working else 'nothing'}.", "off"


WHAT_IF = what_if(
    "Break more supplies",
    L(novice="Choose where the switches get their power and how many supplies fail. On the bar, look for the one failure too many: nothing happens, nothing happens, and then all four are gone. "
             "With supplies of their own, the failures are taken two from the same switch, which is the worst luck.",
      standard="Choose the kind of switch, how many supplies fail, and what else hangs on the bar. On the bar it is none or all four. With supplies of their own, taken as the worst luck, two failures "
               "cost one switch.",
      expert="Pooled N+x against per-box 1+1, worst-case placement. The bar's load sets x."),
    [("kind", "The switches", [("on the bar, SN5600D", True), ("own supplies, SN5600", False)], 0),
     ("failed", "Supplies that fail", [(str(n), n) for n in range(7)], 2),
     ("rest", "Everything else on the bar", [("nothing", 0), ("10 kW", 10_000), ("18 kW", 18_000), ("23 kW", 23_000), ("29 kW", 29_000)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Fed from the rack's bar",
    second="Fed from supplies of their own",
    warn="Dead, or no voltage",
    ledger={"From their own supplies": "second", "From the bar": "on", "Missing": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert NEED_W == 3760 and SPARES == 2
