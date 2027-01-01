"""A line of 10 Gb/s copied to a port of the same speed: what is in the copy, what is missing, and what was never there.

A line has two directions. The copy has only one, from the switch to the listener.
The ledger splits the 20 Gb/s that the line could carry, and the line itself never
loses anything.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BUSY, FAST_PORT, HALF, LANES, LINE_GBPS, QUIET, SAME_PORT
from .leveling import L

ACT_PHASE = "copy"
ACT_TITLE = "Copy a busy line, and count what the copy lacks"
ROOM = LINE_GBPS * LANES
INTRO = L(
    novice="Something odd happens on a network line, and somebody wants to see all of it. So the switch is told to send a copy of everything to a second socket, where a computer writes it down. The line has 10 gigabits and the second "
           "socket has 10 gigabits. That sounds right. Watch the recording when the line gets busy.",
    standard="Port mirroring sends a copy of everything that passes one port out of another. A line of 10 Gb/s carries 10 in each direction at the same time. The copy can only go one way. Up to half load nobody notices.",
    expert="SPAN of a full-duplex 10G port to a 10G destination: 2:1 oversubscribed at line rate.")


def copy(there: float, back: float, port: float, direction: str = "both") -> tuple[float, float, float]:
    """Gb/s in the copy, missing from it, and not there or not asked for, out of what the line could carry."""
    wanted = there + (back if direction == "both" else 0)
    sent = min(wanted, port)
    return sent, wanted - sent, ROOM - wanted


def missing_share(parts: tuple[float, float, float]) -> float:
    """The share of the packets asked for that the recording lacks."""
    sent, lost, _ = parts
    return lost / (sent + lost)


def book(parts: tuple[float, float, float]):
    return ledger("What the line can carry both ways", "Gb/s", [("In the copy", parts[0]), ("Missing from the copy", parts[1]), ("Not there, or not asked for", parts[2])], "Both directions of the line", "arithmetic")


def _step(label: str, when: str, load: int, port: int, direction: str, prose: dict[str, str], hold: int = 3) -> dict:
    sent, lost, rest = parts = copy(load, load, port, direction)
    gaps = f"{missing_share(parts):.1%} missing".replace(".0%", "%") if lost else "nothing missing"
    lane = [("second", load), ("off", LINE_GBPS - load)]
    looks = [
        look("office", "gets every packet", tone="second"), look("servers", "get every packet", tone="second"),
        look("lane-in", f"{load} of {LINE_GBPS} Gb/s", tone="second", cells=lane), look("lane-out", f"{load} of {LINE_GBPS} Gb/s", tone="second", cells=lane),
        look("direction", "both" if direction == "both" else "incoming only", tone="on"),
        look("copy-port", f"{sent} of {port} Gb/s", tone="warn" if lost else "on", fill=sent / port),
        look("recording", gaps, tone="warn" if lost else "on", cells=[("on", sent), ("warn", lost), ("off", rest)]),
        look("dropped", f"{lost} Gb/s" if lost else "nothing", tone="warn" if lost else "off"),
    ]
    flow = load / LINE_GBPS * 0.6
    lines = [line("office", "lane-in", tone="second", weight=flow), line("lane-in", "servers", tone="second", weight=flow),
             line("servers", "lane-out", tone="second", weight=flow), line("lane-out", "office", tone="second", weight=flow),
             line("lane-in", "copy-port", tone="on", weight=flow), line("copy-port", "recording", tone="on", weight=sent / ROOM)]
    if direction == "both":
        lines.append(line("lane-out", "copy-port", tone="on", weight=flow))
    if lost:
        lines.append(line("copy-port", "dropped", tone="warn", weight=lost / ROOM))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["lane-in", "lane-out", "copy-port", "recording", "dropped", "direction", "office", "servers"], looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("lost on the line itself", "0 Gb/s"), readout("missing from the recording", f"{missing_share(parts):.1%}".replace(".0%", "%"))])


def simulate() -> list[IdeaState]:
    empty = [("off", LINE_GBPS)]
    return number([
        step(L, SETUP, "One cable, two lanes", dict(
            novice="An office and its servers are joined by one cable that runs through a switch, the box that connects computers. The cable works like a road with two lanes. 10 gigabits a second can go to the servers, and at the same time 10 can "
                   "come back. That makes 20 in all.",
            standard="An office and its servers are joined through a switch by a line of 10 Gb/s. The line works in both directions at once: 10 there and 10 back, 20 in all.",
            expert="Full-duplex 10G link: 10 + 10 Gb/s."),
             when="any day", lit=["office", "servers", "lane-in", "lane-out"], looks=[look("office", tone="second"), look("servers", tone="second"), look("lane-in", "10 Gb/s", tone="second", cells=[("second", LINE_GBPS)]), look("lane-out", "10 Gb/s", tone="second", cells=[("second", LINE_GBPS)])],
             lines=[line("office", "lane-in", tone="second"), line("lane-in", "servers", tone="second"), line("servers", "lane-out", tone="second"), line("lane-out", "office", tone="second")]),
        step(L, SETUP, "A second socket for the copies", dict(
            novice="Somebody wants to see every packet on this road. So a free socket of the switch is set aside, and a computer that writes everything down is plugged into it. The switch will make a double of each packet and send it there. The socket has "
                   "10 gigabits, like the line. Everything on it runs one way, towards the writer.",
            standard="To see every packet, a free port of the same speed is set aside. The switch will send a double of each packet out of it, and a computer there records them. All of that goes one way, from the switch to the recorder.",
            expert="Destination port: 10G, otherwise unconfigured, transmit only."),
             when="Monday, 07:30", lit=["direction", "copy-port", "recording"],
             looks=[look("lane-in", cells=empty, tone="off"), look("lane-out", cells=empty, tone="off"), look("direction", "both"), look("copy-port", "10 Gb/s", fill=0), look("recording", "empty", tone="off", cells=[("off", ROOM)])],
             lines=[line("copy-port", "recording", moving=False)]),
        _step("A quiet morning", "Monday, 08:00", QUIET, SAME_PORT, "both", dict(
            novice="Few people are in. Three gigabits go to the servers and three come back. Their doubles, in yellow, come from both lanes and leave by the one socket in the middle. Six fit easily into ten, and the recording has everything.",
            standard="Three Gb/s go there and three come back. The copies from both lanes leave by the one port: 6 of its 10 Gb/s. The recording is complete.", expert="3 + 3 = 6 of 10. Complete.")),
        _step("Half full, and it just fits", "Monday, 09:00", HALF, SAME_PORT, "both", dict(
            novice="Now each lane is half full, with five gigabits on it. Five and five are ten, and the socket in the middle has ten. It is full to the brim, and everything is still recorded. On the line nobody would call this busy.",
            standard="Five in each direction make ten, and that is all the port has. The recording is still complete, on paper. With real traffic that comes in bursts the first packets go missing a little earlier.",
            expert="5 + 5 = 10 of 10. Microbursts already drop in practice.")),
        _step("The busy hour", "Monday, 10:00", BUSY, SAME_PORT, "both", dict(
            novice="Eight gigabits run in each lane, and the road takes that without trouble. But now sixteen gigabits of doubles want to leave by a socket that lets ten through. Six fall off, in orange. More than a third of the recording is missing, and "
                   "every packet has arrived where it was going. Whoever reads the recording will think that the network is losing packets.",
            standard="Eight there and eight back are 16 Gb/s of copies for a port of 10. Six are dropped, 37.5% of the recording. On the line itself not one packet is lost. In the recording a dropped copy looks just like a lost packet.",
            expert="16 into 10: 6 Gb/s of mirror drops, 37.5%. Zero loss on the source link; the capture says otherwise."), hold=5),
        _step("Copy only one lane", "the same hour, one direction", BUSY, SAME_PORT, "rx", dict(
            novice="One way out is to copy only what goes to the servers. Eight fit into ten, and the recording has no holes. But it has only the questions and none of the answers. If the trouble is in the answers, nobody will see it here.",
            standard="If only the incoming direction is copied, 8 Gb/s fit into 10 and nothing is dropped. The recording then holds one side of the conversation. What came back isn't in it.",
            expert="rx only: 8 of 10, no drops, half the conversation.")),
        _step("A wider way out", "the same hour, a faster port", BUSY, FAST_PORT, "both", dict(
            novice="The other way out is a faster socket, with 25 gigabits. Now all sixteen fit, and even a full line with twenty would. The price is the socket. To watch a line of 10, somebody has to keep a port of 25 free, and a recorder that can write that "
                   "fast. As long as it listens, it can do nothing else.",
            standard="With a port of 25 Gb/s both directions fit, even at full load. The price is that port: to watch a line of 10 a faster one has to be kept free, together with a recorder that can keep up.",
            expert="25G destination: 16 of 25, lossless even at 20. Costs a 25G port and a capture box that keeps up."), hold=4),
    ])


def _answer(load: int, direction: str, port: int):
    parts = copy(load, load, port, direction)
    sent, lost, _ = parts
    if lost:
        said, tone = f"{missing_share(parts):.0%} of the recording is missing. {sent + lost} Gb/s of copies want to leave by a port of {port}. The line itself loses nothing.", "warn"
    elif direction == "rx":
        said, tone = f"The recording has no holes, and only one side of the conversation: {sent} Gb/s of the {2 * load} on the line.", "second"
    elif sent == port:
        said, tone = f"It just fits: {sent} Gb/s of copies for a port of {port}. The next burst won't.", "on"
    else:
        said, tone = f"The recording is complete: {sent} Gb/s of copies for a port of {port}.", "on"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Set up your own copy",
    L(novice="Choose how busy the line is, what is copied, and how fast the socket for the copies is. Look for the load at which a socket as fast as the line begins to lose something.",
      standard="Choose the load in each direction, what is copied and the speed of the port for the copies. With a port as fast as the line, both directions fit up to half load and not beyond.",
      expert="Load, direction and destination speed. The break is at load x 2 = destination rate."),
    [("load", "Busy in each direction", [(f"{n} of {LINE_GBPS} Gb/s", n) for n in (1, 3, 5, 6, 8, 10)], 3),
     ("direction", "What is copied", [("Both directions", "both"), ("Only incoming", "rx")], 0),
     ("port", "Port for the copies", [(f"{n} Gb/s", n) for n in (1, SAME_PORT, FAST_PORT)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Copies that reach the recording",
    second="The line itself, which loses nothing",
    warn="Copies that didn't fit",
    off="Nothing there, or not asked for",
    ledger={"In the copy": "on", "Missing from the copy": "warn", "Not there, or not asked for": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
