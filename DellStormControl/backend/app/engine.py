"""A hundred honest questions a second, a storm of a million, and a counter that can't tell them apart.

The ledger splits the honest questions into those that get an answer, those that
drown because everybody is shouted down, and those that the counter throws away.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BEARABLE, EXAMPLE_LIMIT, PORTS, QUESTIONS, STORM
from .leveling import L

ACT_PHASE = "count"
ACT_TITLE = "A second in the network, before and after the wrong cable"
#: The port behind which somebody plugs in the wrong cable.
STORM_PORT = PORTS
INTRO = L(
    novice="In a network a computer sometimes has to ask everybody at once, for instance \"who has this address?\". A network switch passes such a question to all. If somebody plugs a cable in wrongly, one question can go round and "
           "round and become a million a second. Storm control counts at each door and lets only so many through. See what that saves, and which honest questions it throws away with the rest.",
    standard="A call to everybody goes out of every port of a switch. In a loop the same call comes round again and again, and nothing else gets through. Storm control counts such calls at each port and drops all above a set number. It "
             "doesn't look for the loop, and it can't tell an honest call from a repeated one.",
    expert="Per-port broadcast rate limiting on OS10: contains a loop's blast radius, blind to what it drops.")


def let_in(honest: int, storm: int, limit: int | None) -> tuple[int, int]:
    """Honest and storm calls that get through one port in one second. The limit takes the same share of both."""
    calls = honest + storm
    if limit is None or calls <= limit:
        return honest, storm
    return int(honest * limit / calls + 0.5), int(storm * limit / calls + 0.5)


def second(limit: int | None, storm: int, honest: int = QUESTIONS) -> tuple[int, int, int, int, int]:
    """One second at ten ports: honest questions answered, drowned and thrown away, then storm calls and all calls in the hall.

    The storm is at one port. If more calls get in than devices can listen to, every honest one among them drowns.
    """
    calm, _ = let_in(honest, 0, limit)
    at_storm, noise = let_in(honest, storm, limit)
    heard = calm * (PORTS - 1) + at_storm
    dropped = honest * PORTS - heard
    drowns = heard + noise > BEARABLE and noise > 0
    return (0, heard, dropped, noise, heard + noise) if drowns else (heard, 0, dropped, noise, heard + noise)


def book(answered: int, drowned: int, dropped: int):
    return ledger("The honest questions of one second", "questions", [("Answered", answered), ("Drowned in the noise", drowned), ("Thrown away by the counter", dropped)], "Honest questions asked", "arithmetic")


def _short(n: int) -> str:
    return "1 million" if n >= 1_000_000 else f"{n:,}"


def _ports(limit: int | None, storm: int) -> list:
    """Each port's ten questions as cells, and how many calls it lets in."""
    drowned = second(limit, storm)[1] > 0
    looks = []
    for p in range(1, PORTS + 1):
        honest, noise = let_in(QUESTIONS, storm if p == STORM_PORT else 0, limit)
        kept = "warn" if drowned else "good"
        tone = "warn" if noise or honest < QUESTIONS else kept
        looks.append(look(f"port-{p}", _short(honest + noise), tone=tone, cells=[(kept, honest), ("off", QUESTIONS - honest)]))
    return looks


def _step(label: str, when: str, limit: int | None, storm: int, prose: dict[str, str], lit: list[str], cable: str, hold: int = 3) -> dict:
    answered, drowned, dropped, noise, calls = second(limit, storm)
    per_port = [sum(let_in(QUESTIONS, storm if p == STORM_PORT else 0, limit)) for p in range(1, PORTS + 1)]
    gone = QUESTIONS * PORTS + storm - calls
    lines = [line(f"port-{p}", "hall", tone="warn" if n > QUESTIONS else "good" if not drowned else "warn", weight=1 if n > BEARABLE else 0.45 if n > QUESTIONS else 0.1) for p, n in enumerate(per_port, 1)]
    if storm:
        lines += [line("desk-switch", f"port-{STORM_PORT}", tone="warn", weight=1), line("wrong-cable", "desk-switch", tone="warn", weight=0.8)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["hall", "questions", *[f"port-{p}" for p in range(1, PORTS + 1)], *lit], hold=hold, book=book(answered, drowned, dropped), lines=lines,
                looks=[look("hall", f"{calls:,} calls in this second", tone="warn" if drowned else "good", fill=min(1, calls / STORM)), *_ports(limit, storm),
                       look("limit", "off" if limit is None else f"{limit:,} a second", tone="off" if limit is None else "second"),
                       look("dropped", f"{gone:,}" if gone else "none", tone="second" if gone else "off"),
                       look("questions", f"{answered} of {QUESTIONS * PORTS}", tone="good" if answered >= 90 else "warn", fill=answered / (QUESTIONS * PORTS)),
                       look("desk-switch", "shouts" if storm else "quiet", tone="warn" if storm else "off"), look("wrong-cable", cable, tone="warn" if storm else "off"),
                       look("spanning-tree", "didn't see it" if storm else "nothing to do", tone="off")],
                readouts=[readout("storm calls that get through", f"{noise:,}"), readout("calls that everybody has to listen to", f"{calls:,} a second")])


def simulate() -> list[IdeaState]:
    ports = [f"port-{p}" for p in range(1, PORTS + 1)]
    return number([
        step(L, SETUP, "A question to everybody", dict(
            novice="A network switch is like a hall with doors, and behind each door sits a computer. Mostly one computer speaks to one other. But sometimes it has to ask all of them, for instance who has a certain address. Then the switch "
                   "carries the question from that door into the hall, and it is heard at every other door.",
            standard="Ten ports of a switch, with a device behind each. Mostly the switch passes a packet to one port. A question to everybody, a broadcast, goes out of all of them, and each device has to listen to it.",
            expert="Broadcast domain of ten ports: every broadcast is flooded to all the others."),
             when="on an ordinary day", lit=["hall", "port-3"], looks=[look("hall", "who has this address?", tone="good"), look("port-3", "asks", tone="good")], lines=[line("port-3", "hall", tone="good")]),
        step(L, SETUP, "A counter at each door, switched off", dict(
            novice="At each door the switch can count how many such questions come in, and shut the door for the rest of the second when it has been enough. This is called storm control. As delivered it is off, and somebody has to choose the "
                   "number. Each small cell at a door is one honest question.",
            standard="Storm control is a counter at each port. When more broadcasts come in within a second than the set number, it drops the rest. As delivered it is off. The ten cells in each port are its ten honest questions of one second.",
            expert="Per-port pps threshold over a 1 s window, disabled by default."),
             when="when the switch is new", lit=["limit", *ports], looks=[look("limit", "off", tone="off"), *[look(p, tone="good", cells=[("good", QUESTIONS)]) for p in ports]]),
        _step("A quiet second", "Tuesday, 10:14", None, 0, dict(
            novice="An ordinary second. At each of the ten doors ten questions come in, a hundred in all. Everybody hears them, and whoever knows the answer gives it. All hundred are answered, and nobody needs a counter.",
            standard="Ten honest questions at each port, a hundred in this second, and all are answered.", expert="100 broadcasts per second, all served."), [], "in the drawer"),
        _step("Somebody plugs in the wrong cable", "Tuesday, 10:15", None, STORM, dict(
            novice="On a desk behind door 10 stands a small switch. Somebody tidies up and plugs both ends of one cable into it. Now each question runs round in a circle, and more of them come out every time. A million calls a second come in at "
                   "door 10, everybody has to listen to every one, and the hundred honest questions drown.",
            standard="Behind port 10 a small desk switch gets both ends of one cable. Every broadcast now runs in a circle and comes out again and again: a million a second. Every device on the switch has to look at each of them, and all "
                     "hundred honest questions drown.",
            expert="Loop on an unmanaged switch behind port 10: 1 Mpps broadcast flooded to all ports. The whole domain is down."), ["desk-switch", "wrong-cable", "spanning-tree"], "both ends in", hold=4),
        _step("The counter lets a thousand through", "Tuesday, 10:15, with a limit", EXAMPLE_LIMIT, STORM, dict(
            novice="The same second, with the number set to 1,000 at each door. At door 10 the counter lets in a thousand calls and throws away the rest, almost a million. A thousand are easy to bear, so the ninety questions from the other nine doors are "
                   "answered. The ten honest ones from door 10 are gone, because the counter doesn't see who is calling. And the wrong cable is still in.",
            standard="With a limit of 1,000 at each port, a thousand calls come in at port 10 and 999,010 are dropped. The rest of the network carries on: 90 of the 100 questions are answered. The ten from port 10 are lost, since the counter "
                     "can't tell them from the storm. The cable is still in.",
            expert="1,000 pps cap: 999,010 dropped at port 10, nine ports unaffected, port 10's own broadcasts starved. The loop persists."), ["limit", "dropped", "desk-switch", "wrong-cable"], "still in", hold=5),
        _step("No storm, and the number is too low", "Wednesday, 09:00", 5, 0, dict(
            novice="The cable is out, and everybody has had a fright. Somebody sets the number to five, to be on the safe side. There is no storm anywhere. But each door has ten honest questions in a second, and after the fifth the counter shuts it. "
                   "Half of all questions get no answer, on a perfectly quiet day.",
            standard="The loop is gone, and somebody has lowered the limit to five. Without any storm each port now drops five of its ten honest questions. Half the network's questions go unanswered, and nothing looks broken.",
            expert="Threshold below baseline: 50% of legitimate broadcasts dropped with no storm present."), ["limit", "dropped"], "out", hold=4),
        _step("Back at a thousand", "Wednesday, 11:30", EXAMPLE_LIMIT, 0, dict(
            novice="The number is back at a thousand. That is a hundred times what comes in at a door on a normal day, so no honest question is ever thrown away. And it is a thousand times less than a storm. The counter stands almost at zero and waits.",
            standard="At 1,000 the limit is a hundred times a port's normal ten and a thousandth of the storm. Nothing honest is dropped. The right number lies between the two, and one has to measure the normal day to know it.",
            expert="1,000 pps: 100 times baseline, 1/1000 of the storm. No false drops."), ["limit"], "out"),
    ])


def _answer(limit: int, storm: int, honest: int):
    rate = limit or None
    answered, drowned, dropped, noise, calls = second(rate, storm, honest)
    asked = honest * PORTS
    if drowned:
        said, tone = f"{calls:,} calls get in during one second, and every honest question among them drowns.", "warn"
    elif not dropped:
        said, tone = f"All {asked:,} honest questions are answered." + (" There is no counter, and today there is no need for one." if rate is None else ""), "good"
    elif storm and limit >= honest:
        said, tone = f"{answered:,} of {asked:,} honest questions are answered. Only the port with the storm loses its own, and the wrong cable is still in.", "good"
    else:
        said, tone = f"The number is lower than what honest devices need. {dropped:,} of {asked:,} honest questions are thrown away" + (", storm or no storm." if storm else ", and there is no storm at all."), "warn"
    return book(answered, drowned, dropped), said, tone


WHAT_IF = what_if(
    "Set the number yourself",
    L(novice="Choose the number, whether the wrong cable is in, and how much is asked on a normal day. Look for a number that is right in both cases. On a busy network, Dell's example is not.",
      standard="Choose the limit at each port, whether there is a loop, and how many honest broadcasts a port has in a second. The right limit is above the normal day and below what devices can bear, which is taken as 50,000 a second here.",
      expert="Threshold against baseline and loop. Collapse assumed above 50,000 pps."),
    [("limit", "Limit at each port", [("Off, as delivered", 0), ("5 a second", 5), ("100 a second", 100), ("1,000 a second", 1000), ("10,000 a second", 10_000), ("100,000 a second", 100_000)], 3),
     ("storm", "The wrong cable", [("Out", 0), ("In", STORM)], 1),
     ("honest", "Honest questions at each port", [("10 a second", 10), ("100 a second", 100), ("2,000 a second", 2000)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    second="The counter, and how much it drops",
    good="Honest questions that are answered",
    warn="The storm, or questions that get no answer",
    off="Questions thrown away, or nothing there",
    ledger={"Answered": "good", "Drowned in the noise": "warn", "Thrown away by the counter": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
