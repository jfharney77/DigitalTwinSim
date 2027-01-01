"""40 new servers with two cables each, and a switch that opens one of the two.

The ledger splits the servers into those with no way in, those in by one cable
and those in by both. The switch opens the port with the better number once, and
a server gets in only if that is the port it asks by.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CABLES_EACH, SERVERS, SWAPPED, WAIT_SECONDS
from .leveling import L

ACT_PHASE = "first-words"
ACT_TITLE = "Turn on 40 new servers, and see who gets in"
INTRO = L(
    novice="Two cables from a server can be joined so that they work as one. The switch at the other end insists on hearing a kind of password first. A brand new server can't say it, because the "
           "program that knows it is in the very system that the server wants to fetch through the cable. Watch how the switch gets out of this, and whom it leaves standing outside.",
    standard="A switch opens a joined pair of cables only when the server speaks LACP, and a server without a system can't. With fallback the switch waits 15 seconds and then opens one of the two "
             "cables. It chooses once, and not always the right one.",
    expert="LACP fallback for PXE on OS10: one member goes active after 15 s without LACPDUs, elected once per link-down cycle.")


def after_waiting(servers: int, swapped: int, *, waited: int, timer: int = WAIT_SECONDS, rule: str = "fallback") -> tuple[int, int, int]:
    """No way in, in by one cable, in by both, while no server has a system yet.

    ``swapped`` servers ask by the port that fallback doesn't open."""
    if rule == "none" or waited < timer:
        return servers, 0, 0
    reached = servers if rule == "individual" else servers - swapped
    return servers - reached, reached, 0


def after_installing(parts: tuple[int, int, int]) -> tuple[int, int, int]:
    """Whoever was in by one cable has fetched a system and speaks LACP, so both cables open."""
    out, one, both = parts
    return out, 0, both + one


def book(parts: tuple[int, int, int], total: int = SERVERS):
    return ledger("The 40 servers", "servers", [("No way in", parts[0]), ("In by one cable", parts[1]), ("In by both cables", parts[2])], "All servers", "arithmetic")


def carrying(parts: tuple[int, int, int]) -> int:
    return parts[1] + CABLES_EACH * parts[2]


WAITING = after_waiting(SERVERS, SWAPPED, waited=0)
OPENED = after_waiting(SERVERS, SWAPPED, waited=WAIT_SECONDS)
INSTALLED = after_installing(OPENED)
#: The three are started again, cold, and the number now favors the port they ask by.
_AGAIN = after_waiting(INSTALLED[0], 0, waited=WAIT_SECONDS)
RETRIED = (_AGAIN[0], _AGAIN[1], INSTALLED[2])
DONE = after_installing(RETRIED)


def _step(label: str, when: str, prose: dict[str, str], parts: tuple[int, int, int], *, timer: tuple[str, float, str], heard: str, planned: str, swapped: str,
          better: int = 1, hold: int = 3) -> dict:
    """``planned`` and ``swapped`` say how one server of each kind stands: waiting, one or both."""
    out, one, both = parts
    looks = [
        look("all-servers", f"{out} outside" if out else "all in", tone="warn" if out else "good", cells=[("good", both), ("on", one), ("warn", out)]),
        look("timer", timer[0], tone=timer[2], fill=timer[1]),
        look("heard", heard, tone="good" if both else "off"),
    ]
    lines = []
    on = ["all-servers", "timer", "heard"]
    # The planned server asks by its socket 1, on port A. The swapped one asks by its socket 1 too, on port B.
    for name, state, asks in (("planned", planned, "a"), ("swapped", swapped, "b")):
        elected = "a" if name == "planned" or better == 1 else "b"
        opened = {"waiting": "", "one": elected, "stuck": elected, "both": "ab"}[state]
        for port in "ab":
            socket, here = f"{name}-{port}", f"{name}-port-{port}"
            asking = port == asks
            is_open = port in opened
            used = is_open and (state == "both" or asking)
            tone = "good" if used and state == "both" else "on" if used else "off" if not is_open else "second"
            looks.append(look(here, "open" if used else "unused" if is_open else "shut", tone=tone))
            looks.append(look(socket, "speaks" if state == "both" else "asks" if asking else "silent",
                              tone="good" if state == "both" else ("on" if state == "one" else "warn") if asking else "off"))
            if asking or state == "both":
                lines.append(line(socket, here, tone="good" if state == "both" else "on" if used else "warn", moving=used, weight=0.35))
            if used and state == "one":
                lines.append(line(here, "shelf", tone="on", weight=0.35))
            on += [socket, here]
    if any(n.target == "shelf" for n in lines):
        on.append("shelf")
    return step(L, ACT_PHASE, label, prose, when=when, lit=on, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("cables carrying traffic", f"{carrying(parts)} of {SERVERS * CABLES_EACH}"), readout("servers outside", str(out))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Two cables that work as one", dict(
            novice="Each of these servers has two cables to the switch, a box that connects computers. Joined together, the two carry twice as much, and if one fails the other goes on. "
                   "Two servers are drawn large here. They stand for the 40 in the room.",
            standard="Every server has two cables to the switch, joined into one group: more room, and one spare if the other fails. Two servers are drawn large and stand for the 40 in the room.",
            expert="Two-member port channels, 40 servers. Two are drawn in detail."),
             when="the plan", lit=["planned", "planned-port-a", "planned-port-b", "all-servers"],
             looks=[look("all-servers", "40 new ones", tone="off", cells=[("off", SERVERS)])],
             lines=[line("planned-a", "planned-port-a", moving=False), line("planned-b", "planned-port-b", moving=False)]),
        step(L, SETUP, "The switch wants to hear a few words", dict(
            novice="The switch opens such a pair only when the server sends short messages that say: these two belong together. The language is called LACP. This keeps out a wrongly plugged cable. "
                   "But a new server has nothing on its disks. The program that speaks LACP is part of the system, and the system is on the shelf behind the switch.",
            standard="The switch opens a group only when it hears LACP from the other end, which keeps out wrong cabling. A new server has no system yet and so no LACP. The system it needs is on "
                     "the shelf behind the switch.",
            expert="No LACPDUs, no active members. A PXE client sends none, and its image is behind the port channel."),
             when="the same day", lit=["heard", "shelf"], looks=[look("heard", "silence", tone="off"), look("shelf", "one for each", tone="second")]),
        _step("All 40 are turned on", "second 0", dict(
            novice="The new servers start and ask for a system through the cable in their first socket. The switch hears no LACP and keeps everything shut. The servers wait for the switch, and the "
                   "switch waits for the servers. A timer starts to run.",
            standard="All 40 ask for a system by their first socket. The switch hears no LACP, so all 80 ports are shut. The timer starts.",
            expert="PXE requests from 40 clients, all members down, fallback timer running."),
              WAITING, timer=("0 s", 0.02, "on"), heard="silence", planned="waiting", swapped="waiting"),
        _step("One of the two is opened", f"second {WAIT_SECONDS}", dict(
            novice="After 15 seconds of silence the switch makes an exception. In each pair it opens one port, the one with the lower number, and leaves the other shut. 37 servers were asking there, and "
                   "they get in without having said a word. Three have their cables the other way round. Their port stands open and unused, and they are still asking at the shut one.",
            standard="After 15 seconds the switch opens the port with the lowest number in each group. That is right for 37 servers. The other three have swapped cables: their open port is unused, "
                     "and they ask at the one that is shut.",
            expert="Timer expires; lowest-priority member of each group goes active. 37 clients reach DHCP, 3 are cabled to the wrong member."),
              OPENED, timer=("15 s", 1, "on"), heard="silence", planned="one", swapped="stuck", hold=5),
        _step("37 speak, and three still wait", "half an hour later", dict(
            novice="The 37 have fetched their system. It speaks LACP, so the switch opens the second cable too, and the exception is over. The three are where they were. The switch chose once, "
                   "and it doesn't try the other port, however long they wait. This is the price: somebody has to come and look.",
            standard="37 servers have a system and speak LACP, and both their cables work. For the other three nothing happens any more. The choice is made once, and waiting doesn't change it.",
            expert="37 bundles up on LACP. The 3 stay stranded: no re-election while member links are up."),
              INSTALLED, timer=("run out", 1, "off"), heard="37 of 40", planned="both", swapped="stuck", hold=4),
        _step("A better number, and a cold start", "after lunch", dict(
            novice="Somebody gives the other port of these three the lower number and turns the three servers fully off and on. Now all their cables went down and came up, so the switch waits another 15 "
                   "seconds and chooses again. This time it opens the port where they ask. Swapping the two cables at the server would have done it too, and that is what Dell advises.",
            standard="For the three, the other port gets the lower priority number, and the servers are started cold. All their links went down, so the switch chooses again and opens the right one. "
                     "Swapping the cables, Dell's own advice in such a case, has the same effect.",
            expert="Lower port priority on the PXE-side member, cold boot, new election. Swapping the cables works as well."),
              RETRIED, timer=("15 s", 1, "on"), heard="37 of 40", planned="both", swapped="one", better=2),
        _step("All 40 speak", "in the evening", dict(
            novice="The last three have their system as well. All 80 cables are in use, and the exception isn't needed any more until the next new server comes.",
            standard="The last three speak LACP too. All 80 cables carry traffic, and fallback is out of the way until the next new server.",
            expert="40 LACP bundles, 80 active members."),
              DONE, timer=("not running", 0, "off"), heard="40 of 40", planned="both", swapped="both", better=2),
    ])


def _answer(rule: str, patience: int, swapped: int):
    parts = after_installing(after_waiting(SERVERS, swapped, waited=patience, rule=rule))
    out = parts[0]
    if rule == "none":
        said = "Nobody gets in: without an exception the switch waits for words that a new server can't say."
    elif patience < WAIT_SECONDS:
        said = f"Nobody gets in: the servers gave up after {patience} seconds, and the switch opens nothing before {WAIT_SECONDS}."
    elif out == SERVERS:
        said = "Nobody gets in: all 40 ask at the shut port, and the switch doesn't try the other one."
    elif out:
        said = f"{SERVERS - out} servers install themselves, and {out} {'asks' if out == 1 else 'ask'} at the shut port until somebody comes."
    elif swapped:
        said = "All 40 install themselves, the ones with swapped cables too, because each port that hears nothing opens by itself."
    else:
        said = "All 40 install themselves, since every one of them asks at a port that opens."
    return book(parts), said, "good" if not out else "warn"


WHAT_IF = what_if(
    "Plug in your own 40 servers",
    L(novice="Choose the rule on the switch, how long a new server goes on asking, and how many servers have their cables swapped. The answer shows who is in at the end if nobody lends a hand.",
      standard="Choose the rule, the servers' patience and the number of swapped pairs. The ledger shows the end state with no help from anybody. The turning point for patience is 15 seconds.",
      expert="End state without intervention, by mode, PXE timeout and mis-cabled count. Default 15 s fallback timer."),
    [("rule", "Rule on the switch", [("no exception", "none"), ("LACP fallback", "fallback"), ("LACP individual", "individual")], 1),
     ("patience", "A server keeps asking for", [("5 seconds", 5), ("10 seconds", 10), ("15 seconds", 15), ("30 seconds", 30), ("60 seconds", 60)], 4),
     ("swapped", "Servers with swapped cables", [(str(n), n) for n in (0, 1, 3, 10, 40)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In by one cable, or the timer",
    second="Open and unused, or the shelf of systems",
    good="In by both cables",
    warn="Outside, and asking at a shut port",
    off="Shut, silent or not running",
    ledger={"No way in": "warn", "In by one cable": "on", "In by both cables": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
