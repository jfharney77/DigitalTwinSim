"""A file on its way to a storage box over two switches, and how large a packet each of them lets through.

The ledger splits the file into what arrives in large packets, what arrives in
small ones, and what vanishes. A way is as high as its lowest place.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, bar, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FILE_HEADS, FILE_MB, LARGE, NEW_DEFAULT, OLD_DEFAULT, PING_HEADS, SMALL, WAYS
from .leveling import L

ACT_PHASE = "low-bridge"
ACT_TITLE = "Send a file under two bridges, and test the way with a ping"
#: One square on the array, and the height of the bars on the map in bytes.
SQUARE_MB = 20
AXIS = 10_000
#: The small ping in the story, in bytes, heads included.
SMALL_PING = 60

INTRO = L(
    novice="What goes through a network is cut into parcels called packets. A switch passes them on, and it has a largest size. It works like a low bridge, except that there is no sign in front of it and no wreck behind it. Something "
           "that is too tall is simply gone. See what that looks like to somebody who tests the way with a small packet.",
    standard="For storage, packets of 9,000 bytes are used and not the usual 1,500, because it takes only a sixth as many. Every switch on the way has to allow it. One that doesn't drops the large packets and passes the small ones, so every "
             "quick test says that all is well.",
    expert="Jumbo frames with one hop left at the old default MTU: small ICMP passes, bulk iSCSI blackholes.")


def passes(packet: int, *places: int) -> bool:
    """A packet gets through if it is no larger than the lowest place on its way. Nothing is ever cut."""
    return packet <= min(places)


def journey(packet: int, limits: tuple[int, ...], megabytes: int = FILE_MB) -> tuple[int, int, int]:
    """MB that arrive in large packets, arrive in small ones, and vanish. The file is spread evenly over the switches."""
    there = sum(megabytes // len(limits) for limit in limits if passes(packet, limit))
    return (there, 0, megabytes - there) if packet > SMALL else (0, there, megabytes - there)


def packets(packet: int, megabytes: int = FILE_MB) -> int:
    """How many packets the file takes."""
    return ceil(megabytes * 1_000_000 / (packet - FILE_HEADS))


def ping_size(packet: int) -> int:
    """The number to type after ``ping`` so that the whole packet has this size."""
    return packet - PING_HEADS


def book(parts: tuple[int, int, int]):
    return ledger("The file of 1,000 MB", "MB", [("Arrived in large packets", parts[0]), ("Arrived in small packets", parts[1]), ("Vanished", parts[2])], "What was sent", "arithmetic")


def _step(label: str, when: str, packet: int, limits: tuple[int, int], prose: dict[str, str], *, big_ping: str = "not tried", hold: int = 3) -> dict:
    large, small, gone = parts = journey(packet, limits)
    tone = "on" if packet > SMALL else "second"
    bars, lines = [], []
    for i, limit in enumerate(limits):
        here = f"switch-{i + 1}"
        ok = passes(packet, limit)
        bars.append(bar(here, AXIS, [(tone if ok else "warn", packet, f"{packet:,}")], marks=[(limit, f"up to {limit:,}")]))
        lines.append(line("server", here, tone=tone if ok else "warn", weight=0.5))
        if ok:
            lines.append(line(here, "array", tone=tone, weight=0.5))
    answer = {"not tried": "off", "no answer": "warn", "comes back": "good"}[big_ping]
    assert passes(SMALL_PING, *limits), "the small ping gets through everywhere"
    return step(L, ACT_PHASE, label, prose, when=when, lit=["server", "switch-1", "switch-2", "array", "small-ping", "large-ping", "packets"], bars=bars, lines=lines, hold=hold, book=book(parts),
                looks=[look("server", f"sends {packet:,}", tone=tone), *[look(f"switch-{i + 1}", tone=tone if passes(packet, limit) else "warn") for i, limit in enumerate(limits)],
                       look("array", f"{gone:,} MB missing" if gone else "all there", tone="warn" if gone else tone,
                            cells=[("on", large // SQUARE_MB), ("second", small // SQUARE_MB), ("warn", gone // SQUARE_MB)]),
                       look("small-ping", "comes back", tone="good"), look("large-ping", big_ping, tone=answer), look("packets", f"{packets(packet):,}", tone=tone)],
                readouts=[readout("the way allows", " and ".join(f"{n:,}" for n in limits)), readout("the small ping", "comes back")])


def simulate() -> list[IdeaState]:
    old, set_right = OLD_DEFAULT, NEW_DEFAULT
    return number([
        step(L, SETUP, "A server, a storage box, and two ways", dict(
            novice="On the left is a server. It keeps its files in a storage box, drawn on the right as squares. Between them are two switches, the boxes that pass on what comes through a network. There are two so that one may fail. Half of "
                   "everything goes over each.",
            standard="A server keeps its data in a storage array on the network. Two switches lead there, and each carries half. One square in the array is 20 MB of a file of 1,000.",
            expert="iSCSI host, array, two independent fabrics, traffic split evenly."),
             when="before the file", lit=["server", "switch-1", "switch-2", "array"], looks=[look("array", "waiting", tone="off")],
             lines=[line("server", "switch-1", moving=False), line("server", "switch-2", moving=False), line("switch-1", "array", moving=False), line("switch-2", "array", moving=False)]),
        step(L, SETUP, "Large packets, and a bridge for each way", dict(
            novice="A file is sent in parcels, called packets. Usually each holds 1,500 bytes. For storage people take 9,000, because then it takes only a sixth as many. In each switch somebody has set how large a packet may be. Think of a "
                   "bridge: the line with the number is its height, and the yellow bar is what has to pass under it.",
            standard="The server sends packets of 9,000 bytes, yellow here. Each switch has a largest size that it lets through, the line across the bar. Both were set to 9,216, so the bar stays below the line.",
            expert="9,000-byte IP MTU on the host, 9,216 on the switches."),
             when="before the file", lit=["server", "switch-1", "switch-2"], looks=[look("server", f"sends {LARGE:,}")],
             bars=[bar(f"switch-{i + 1}", AXIS, [("on", LARGE, f"{LARGE:,}")], marks=[(set_right, f"up to {set_right:,}")]) for i in range(WAYS)]),
        _step("Both bridges are high enough", "in June", LARGE, (set_right, set_right), dict(
            novice="The file goes over in large packets, half over each switch, and everything arrives. Somebody also sends a ping. That is a tiny packet that asks the other side to answer. It comes back.",
            standard="All 1,000 MB arrive, in 111,608 packets of 9,000 bytes. A ping, a tiny packet that only asks for an answer, comes back too.",
            expert="1,000 / 0 / 0. ICMP echo fine.")),
        _step("One switch is replaced, and nobody sets it", "in September", LARGE, (set_right, old), dict(
            novice="The second switch has died and is replaced by one from the shelf. Its software is older, and unless somebody sets it, it lets nothing larger than 1,532 bytes through. Nobody sets it. The large packets that go this way are "
                   "gone. Half the file is missing. And the ping comes back, because it is tiny.",
            standard="The second switch failed, and its replacement runs an older release. Unless it is set, it lets 1,532 bytes through and no more. The half of the file that goes this way vanishes. Half works, which is the "
                     "nastiest kind of fault, and the ping comes back.",
            expert="Fabric B at the pre-10.5.4.4 default of 1,532: 500 MB blackholed. Ping fine."), hold=4),
        _step("The ping works, and the file does not", "in October", LARGE, (old, old), dict(
            novice="In October the other switch is replaced in the same way. Now nothing of the file arrives. But the ping still comes back. The server finds the storage box, signs in and sees its disk, with its name and size. All of that is "
                   "small. Only when a file is written does everything stand still, and no message says why.",
            standard="Now both switches stop at 1,532, and nothing of the file arrives. Yet the server finds the array, signs in and sees its disk, and the ping comes back. All of that is small. The first large packet vanishes, and nobody tells "
                     "the server.",
            expert="Both fabrics at 1,532: 0 / 0 / 1,000. Discovery, login and ping succeed."), hold=6),
        _step("A ping as large as the file's packets", "two days later", LARGE, (old, old), dict(
            novice="After two days somebody thinks of sending a large ping. It gets 8,972 bytes, which makes exactly 9,000 with what is packed around it, and an order that it must not be cut. No answer comes. Now it's clear that something "
                   "on the way is too low, and that it wasn't the cable.",
            standard="The test that finds it is a ping of 8,972 bytes, 9,000 with its heads, that must not be cut. It doesn't come back, while the small one does. The pair of answers says that a place on the way is set too low.",
            expert="Ping with DF, payload 8,972: no reply. Small passes, full size fails, so path MTU."), big_ping="no answer", hold=4),
        _step("The server makes itself small", "the same afternoon", SMALL, (old, old), dict(
            novice="The switches belong to another department, and it's Friday. So the server is set to small packets of 1,500 bytes, and the work goes on. Everything arrives, in blue. It takes more than six times as many packets, and each of them "
                   "has to be packed and unpacked.",
            standard="Until somebody can change the switches, the server is set back to 1,500 bytes. Everything arrives. It takes 684,932 packets and not 111,608, 6.1 times as many, and each one is work for both ends.",
            expert="Host MTU 1,500: 0 / 1,000 / 0 at 6.1 times the packet rate."), big_ping="no answer"),
        _step("Every place is set, and then the server", "on Monday", LARGE, (set_right, set_right), dict(
            novice="On Monday both switches are set to 9,216, and only then is the server set back to large packets. The large ping comes back before the first file is sent. This is the price of large packets: every place on the way has to be "
                   "set, and set again whenever something is replaced.",
            standard="Both switches are set to 9,216, then the server goes back to 9,000, and the large ping comes back. What large packets cost is this care: one forgotten place is enough, today or at the next replacement.",
            expert="9,216 end to end, verified with DF ping, then host MTU 9,000."), big_ping="comes back"),
    ])


def _answer(packet: int, first: int, second: int):
    large, small, gone = parts = journey(packet, (first, second))
    if gone == FILE_MB:
        said = f"Nothing of the file arrives, and the small ping still comes back. A ping of {ping_size(packet):,} bytes wouldn't."
    elif gone:
        said = f"{gone} MB vanish at switch {1 if not passes(packet, first) else 2}, and the small ping comes back over both."
    else:
        said = f"Everything arrives, in {packets(packet):,} packets." + (" Both switches would allow larger ones." if packet == SMALL and min(first, second) >= LARGE else "")
    return book(parts), said, "warn" if gone else "good" if large else "second"


_LIMITS = [(f"{OLD_DEFAULT:,}, older and not set", OLD_DEFAULT), ("5,000", 5_000), (f"{NEW_DEFAULT:,}, set or newer", NEW_DEFAULT)]

WHAT_IF = what_if(
    "Set the three places yourself",
    L(novice="Choose how large the server's packets are and how much each switch lets through. Look for the cases where part of the file goes missing, and read what the small ping says to them.",
      standard="Choose the packet size on the server and the limit at each switch. The small ping comes back in every case, and the file arrives only if no place on its way is lower than its packets.",
      expert="Host MTU against two hops. ICMP at default size never fails here."),
    [("packet", "The server's packets", [("1,500 bytes", SMALL), ("4,000 bytes", 4_000), ("9,000 bytes", LARGE)], 2),
     ("first", "Switch 1 lets through", _LIMITS, 2),
     ("second", "Switch 2 lets through", _LIMITS, 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Large packets, over 1,500 bytes",
    second="Small packets of 1,500 bytes",
    good="A ping that comes back",
    warn="Too large, and gone without a message",
    ledger={"Arrived in large packets": "on", "Arrived in small packets": "second", "Vanished": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
