"""One rack, one fuse: what is drawn, what is only promised, and what nobody has been promised.

A server is three numbers: what it wants, what it has been promised, and what it
draws, which is the smaller of the two. The rack's 12,000 W are split three ways
from those numbers on every step.
"""

from __future__ import annotations

from itertools import groupby
from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BUSY, BUSY_W, BY_LABEL, BY_LIMIT, FIRST_W, FUSE_W, LABEL_W, PLACES, QUIET_W, USUAL_W
from .leveling import L

ACT_PHASE = "promise"
ACT_TITLE = "Promise each server less, and count what fits"
INTRO = L(
    novice="A rack of servers hangs on one fuse. If the servers together draw more than the fuse can carry, it opens and everything goes dark. So the person who plans "
           "the rack is careful, and half of the power is never used. Watch what happens when every server is made to keep a lower limit.",
    standard="Planned by what a server can draw at most, 13 fit behind this fuse. With a limit of 600 W that each server keeps by itself, 20 fit. The power is "
             "the same, so on a busy day each one gets less than it asks for.",
    expert="Cap-based provisioning: 13 at nameplate, 20 at a 600 W cap. Same 12 kW; contention moves from the breaker to the clocks.")

#: One small square on the map, for one server and for the whole fuse.
SQUARE_W, GLASS_W = 50, 100


class Server(NamedTuple):
    want: int
    promised: int

    @property
    def draws(self) -> int:
        return min(self.want, self.promised)


def promise(*rules: int | None) -> int:
    """What a server may draw under these rules: the lowest wins, and with none it is the label."""
    return min([LABEL_W, *(r for r in rules if r is not None)])


def group(count: int, want: int, *rules: int | None) -> list[Server]:
    return [Server(want, promise(*rules))] * count


def split(servers: list[Server]) -> tuple[int, int, int]:
    """The fuse's watts: drawn, promised and not drawn, promised to nobody."""
    drawn = sum(s.draws for s in servers)
    promised = sum(s.promised for s in servers)
    return drawn, promised - drawn, FUSE_W - promised


def refused(servers: list[Server]) -> int:
    return sum(s.want - s.draws for s in servers)


def book(drawn: int, idle: int, free: int):
    return ledger("What the fuse can carry", "W", [("Drawn now", drawn), ("Promised, not drawn", idle), ("Promised to nobody", free)],
                  "Behind the fuse", "arithmetic")


def _runs(tones: list[str]) -> list[tuple[str, int]]:
    return [(tone, len(list(same))) for tone, same in groupby(tones)]


def bars(servers: list[Server]) -> list[tuple[str, int]]:
    """One column for each place, 50 W to a square, built up from the bottom."""
    tones = []
    for level in range(LABEL_W, 0, -SQUARE_W):
        for i in range(PLACES):
            s = servers[i] if i < len(servers) else None
            tones.append("off" if s is None else "on" if level <= s.draws else "second" if level <= s.promised else "warn" if level <= s.want else "off")
    return _runs(tones)


def glass(drawn: int, idle: int, free: int) -> list[tuple[str, int]]:
    return [("off", free // GLASS_W), ("second", idle // GLASS_W), ("on", drawn // GLASS_W)]


def _watts(n: int) -> str:
    return f"{n:,} W"


def _step(label: str, when: str, servers: list[Server], prose: dict[str, str], *, first: str = "off", second: str = "off", books: str = "not today",
          hold: int = 3) -> dict:
    drawn, idle, free = split(servers)
    short = refused(servers)
    limits = first != "off" or second != "off"
    lit = ["servers", "fuse", *(["manager", "limiters"] if limits else []), *(["rule-one"] if first != "off" else []),
           *(["rule-two"] if second != "off" else []), *(["books"] if short else [])]
    looks = [
        look("servers", f"{len(servers)} servers", tone="warn" if short else "on", cells=bars(servers)),
        look("fuse", f"{drawn:,} W drawn", tone="on", cells=glass(drawn, idle, free)),
        look("rule-one", "all at 600 W" if first != "off" else "taken away" if limits else "none", tone=first),
        look("rule-two", "750 W and 450 W" if second != "off" else "none", tone=second),
        look("manager", "lowest wins" if limits else "no rules yet", tone="second" if limits else "off"),
        look("limiters", "limits kept" if limits else "no limits", tone="second" if limits else "off"),
        look("books", books, tone="off" if not short else "warn"),
    ]
    lines = [line("fuse", "servers", tone="on", weight=drawn / FUSE_W)]
    if limits:
        lines += [line("manager", "limiters", tone="second", weight=0.3), line("limiters", "servers", tone="second", weight=0.3)]
    if first != "off":
        lines.append(line("rule-one", "manager", tone=first, weight=0.3))
    if second != "off":
        lines.append(line("rule-two", "manager", tone=second, weight=0.3))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(drawn, idle, free),
                readouts=[readout("servers behind the fuse", str(len(servers))), readout("asked for and not given", _watts(short))])


#: The rack on each step of the act, by the step's label.
RACKS = {
    "Planned by the label": group(BY_LABEL, USUAL_W),
    "Held to 600 W, and seven more fit": group(BY_LIMIT, USUAL_W, FIRST_W),
    "The last day of the month": group(BUSY, LABEL_W, FIRST_W) + group(PLACES - BUSY, USUAL_W, FIRST_W),
    "A kinder rule that changes nothing": group(BUSY, LABEL_W, FIRST_W, BUSY_W) + group(PLACES - BUSY, USUAL_W, FIRST_W, QUIET_W),
    "The old rule goes": group(BUSY, LABEL_W, BUSY_W) + group(PLACES - BUSY, USUAL_W, QUIET_W),
}


def simulate() -> list[IdeaState]:
    one = [Server(USUAL_W, LABEL_W)]
    return number([
        step(L, SETUP, "One rack, one fuse", dict(
            novice="All the servers in a rack share one power line, and a fuse guards it. This one carries 12,000 watts. If the servers together ask for more, the fuse "
                   "opens and the whole rack goes dark at once. Nobody wants to be the one who planned that.",
            standard="The rack has twenty places and one feed of 12,000 W. Go over it and the fuse opens, and everything behind it stops together.",
            expert="20 slots, one 12 kW feed, one breaker."),
             when="before anything is bought", lit=["fuse", "servers"], looks=[look("fuse", "12,000 W", cells=[("off", FUSE_W // GLASS_W)]),
                                                                            look("servers", "twenty empty places", tone="off")]),
        step(L, SETUP, "What a server can draw and what it does", dict(
            novice="Here is one server as a column. Each small square is 50 watts. Working flat out it could draw 900 watts, so that much is kept for it. On most days it draws "
                   "500, the yellow part. The blue part is kept for it and lies idle.",
            standard="One server, one column, 50 W to a square. It can draw 900 W and mostly draws 500 W. The blue squares are promised to it and not used.",
            expert="Per server: 900 W peak, 500 W typical. Blue is the provisioning gap."),
             when="the first server", lit=["servers"], looks=[look("servers", "1 server", cells=bars(one)), look("fuse", "500 W drawn", cells=glass(*split(one)))],
             lines=[line("fuse", "servers", tone="on", weight=USUAL_W / FUSE_W)]),
        step(L, SETUP, "A program that hands out limits", dict(
            novice="Power Manager is a program on another computer. You write a rule, such as \"no more than so many watts\". It passes the limit to a small controller "
                   "inside every server, and the server then slows itself down when it would go over.",
            standard="Power Manager is an add-on to Dell's console, OpenManage Enterprise. It turns a rule into a limit for every server and sends it to the iDRAC, the "
                     "controller inside. The server keeps the limit itself by working more slowly.",
            expert="OME plug-in: policy in, per-node cap out to iDRAC, enforced by throttling in the node."),
             when="one evening", lit=["manager", "limiters", "servers"],
             looks=[look("manager", "no rules yet", tone="second"), look("limiters", "ready", tone="second"), look("servers", "1 server", cells=bars(one))],
             lines=[line("manager", "limiters", tone="second", weight=0.3), line("limiters", "servers", tone="second", weight=0.3)]),
        _step("Planned by the label", "January", RACKS["Planned by the label"], dict(
            novice="The careful plan keeps 900 watts for every server. After thirteen of them only 300 watts are left, which is too little for another. Seven places stay empty. Look at "
                   "the fuse, though: little more than half of what it could carry is used.",
            standard="At 900 W each, thirteen servers use up the plan, and 300 W are left over. They draw 6,500 W. Another 5,200 W are promised and idle.",
            expert="Nameplate provisioning: 13 nodes, 6.5 kW drawn, 5.2 kW stranded, 300 W unassigned.")),
        _step("Held to 600 W, and seven more fit", "February", RACKS["Held to 600 W, and seven more fit"], dict(
            novice="Now one rule holds every server to 600 watts. Since none can take more, the plan needs to keep only 600 for each. That makes room for twenty. "
                   "The thirteen that were there don't notice, because they draw 500.",
            standard="With a limit of 600 W, twenty servers fit in the same 12,000 W. They draw 10,000 W, and nobody has slowed down yet. The fuse is the same one.",
            expert="600 W cap: 20 nodes on the same feed, 10 kW drawn, 2 kW margin inside the caps."), first="good", hold=5),
        _step("The last day of the month", "February 28", RACKS["The last day of the month"], dict(
            novice="Ten servers have to close the month's books and want 900 watts each. They get 600. The orange squares are what they asked for and didn't get. "
                   "The fuse doesn't notice, but the books are done later than they could have been.",
            standard="Ten servers want 900 W and are held to 600 W: 3,000 W asked for and not given. The rack draws 11,000 W and the fuse holds. The work takes longer. "
                     "No power was created, it was only shared out more tightly.",
            expert="10 nodes capped 300 W below demand: 3 kW shed as throttling, breaker at 11 of 12 kW."), first="good", books="slower", hold=4),
        _step("A kinder rule that changes nothing", "March 31, morning", RACKS["A kinder rule that changes nothing"], dict(
            novice="So a second rule is written: 750 watts for the ten busy servers, 450 for the others. The busy ten still get 600. The first rule was never taken away, and "
                   "when two rules cover one server, the lower limit wins. The quiet ten did lose something, so now 1,500 watts lie unused.",
            standard="A new rule gives the ten 750 W and the rest 450 W. The old rule is still active, and the lowest limit wins. The ten stay at 600 W, the "
                     "others drop to 450 W, and 1,500 W belong to nobody.",
            expert="Overlapping policies: min() applies. The busy ten stay at 600, the rest fall to 450, 1.5 kW freed and unused."),
              first="warn", second="good", books="still slow"),
        _step("The old rule goes", "March 31, noon", RACKS["The old rule goes"], dict(
            novice="The first rule is taken away, and the ten climb to 750 watts. Every watt behind the fuse is now both promised and used. That is as tight as it gets. A server can "
                   "go over its limit for a moment, so a wise planner would leave a little free.",
            standard="Without the old rule the ten get their 750 W, and the rack draws all 12,000 W. The ten still want more. Dell says that a server can briefly go over its "
                     "limit, so a real rack should not be promised to the last watt.",
            expert="Old policy removed: 750/450, 12 of 12 kW drawn. Caps can be exceeded transiently; keep headroom."), second="good", books="quicker", hold=4),
    ])


def _answer(count: int, first: int | None, second: int | None):
    limit = promise(first, second)
    busy = min(BUSY, count)
    rack = group(busy, LABEL_W, first, second) + group(count - busy, USUAL_W, first, second)
    drawn, idle, free = split(rack)
    promised = drawn + idle
    if drawn > FUSE_W:
        return (book(FUSE_W, 0, 0), f"The fuse opens and the rack goes dark: {count} servers held to {limit} W try to draw {drawn:,} W at the end of the month.", "off")
    if free < 0:
        return (book(drawn, FUSE_W - drawn, 0), f"It holds this month at {drawn:,} W, but {count} servers have been promised {promised:,} W, so a day with all of "
                f"them busy opens the fuse.", "warn")
    short = refused(rack)
    tail = f"the busy ones go short by {short:,} W." if short else "nobody goes short."
    return book(drawn, idle, free), f"It is safe on any day: {count} servers held to {limit} W can never take more than {promised:,} W, and {tail}", "good"


_RULES = [("none", None), ("750 W", 750), ("600 W", 600), ("500 W", 500)]
WHAT_IF = what_if(
    "Fill the rack your way",
    L(novice="Choose how many servers to put in and which limits to give them. It is the end of the month, and ten of them want 900 watts. Look for the most servers that can "
             "never open the fuse, and see what happens when you have two rules at once.",
      standard="Choose the servers and up to two rules, on a day when ten servers want 900 W. With a rule of 600 W the most that is always safe is 20. Two "
               "rules show which one counts.",
      expert="Node count against min(policy A, policy B), 10 nodes at peak demand. Safe if n × cap ≤ 12 kW."),
    [("servers", "Servers in the rack", [(str(n), n) for n in (10, 13, 16, 20, 22, 24)], 3),
     ("first", "First rule", _RULES, 2),
     ("second", "Second rule", _RULES, 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Power drawn now",
    second="Promised by the rules, not drawn",
    good="A rule that is in force",
    warn="Held back by a rule",
    ledger={"Drawn now": "on", "Promised, not drawn": "second", "Promised to nobody": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
