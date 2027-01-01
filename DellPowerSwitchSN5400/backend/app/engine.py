"""Two switches with the same 64 ports, and packets that get smaller: which limit comes first?

The ledger splits the 25,600 Gb/s of the 64 cables into what carries packets and
what stays empty. The load is the smaller of two limits: what the cables hold, and
how many packets the switch can look at.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CABLES_GBPS, GAP, MIXTURE, SMALLEST, SN_BPPS, Z_BPPS
from .leveling import L

ACT_PHASE = "packets"
ACT_TITLE = "Send smaller and smaller packets, and see who keeps up"
INTRO = L(
    novice="A network switch passes parcels of data, called packets, from one cable to another. It has two limits. One is how much its cables hold. The other is how many parcels it can read the address of in a second. The "
           "second one is hardly ever mentioned. Here are two switches with the same cables. Watch what happens when the parcels get small.",
    standard="Two switches, each with 64 ports of 400 Gb/s. One can look at 33.3 billion packets a second, the other at 10.2. With large packets nobody can tell them apart. With small ones the second runs out of breath with "
             "half its cables empty.",
    expert="SN5400 against Z9664F-ON: same 25.6 Tb/s, 33.3 against 10.2 Bpps. Line rate from 76 and 294 bytes.")

SN, Z = "SN5400", "Z9664F-ON"
RATE = {SN: SN_BPPS, Z: Z_BPPS}


def on_the_cable(size: float) -> float:
    """Bits that one packet takes up on a cable, with the gap behind it."""
    return (size + GAP) * 8


def wanted(size: float, busy: float = 1.0) -> float:
    """Billions of packets a second that would fill the cables this far."""
    return CABLES_GBPS * busy / on_the_cable(size)


def looked_at(size: float, switch: str, busy: float = 1.0) -> float:
    return min(wanted(size, busy), RATE[switch])


def carried(size: float, switch: str, busy: float = 1.0) -> int:
    """Gb/s of the cables that carry packets and their gaps."""
    return round(looked_at(size, switch, busy) * on_the_cable(size))


def limit(size: float, switch: str) -> str:
    """Which of the two limits is met first."""
    return "cables" if wanted(size) <= RATE[switch] else "packets"


def smallest_full(switch: str) -> float:
    """The packet size from which the cables can be kept full."""
    return CABLES_GBPS / RATE[switch] / 8 - GAP


AVERAGE = sum(size * n for size, n in MIXTURE) / sum(n for _, n in MIXTURE)

PIPES, PIPE_CELLS = 8, 32
SQUARE = 4
PACKET_COLS, PACKET_ROWS = 16, 25


def book(size: float, switch: str, busy: float = 1.0):
    used = carried(size, switch, busy)
    return ledger("What the 64 cables hold", "Gb/s", [("Carrying packets", used), ("Empty", CABLES_GBPS - used)], "64 ports of 400 Gb/s", "arithmetic")


def pipes(size: float, switch: str) -> list[tuple[str, int]]:
    full = round(carried(size, switch) / CABLES_GBPS * PIPE_CELLS)
    return [("good", full), ("off", PIPE_CELLS - full)] * PIPES


def one_packet(size: float) -> list[tuple[str, int]]:
    return [("on", round(size / SQUARE)), ("second", GAP // SQUARE)]


def _switch(switch: str, size: float) -> list:
    who = "sn" if switch == SN else "z"
    share, tight = carried(size, switch) / CABLES_GBPS, limit(size, switch) == "packets"
    rate = looked_at(size, switch)
    return [look(f"{who}-ports", "all full" if not tight else f"{round(100 * share)}% full", "warn" if tight else "good", cells=pipes(size, switch)),
            look(f"{who}-chip", f"{rate:.1f} billion", "warn" if tight else "on", fill=rate / RATE[switch])]


def _step(label: str, when: str, size: float, switch: str, prose: dict[str, str], *, both: bool = False, said: str = "", hold: int = 3) -> dict:
    who = "sn" if switch == SN else "z"
    shown = [SN, Z] if both or switch == Z else [SN]
    looks = [look("packet", said or f"{round(size):,} bytes", "on", cells=one_packet(size)),
             look("needed", f"{wanted(size):.1f} billion", "second")]
    lines = []
    for s in shown:
        w = "sn" if s == SN else "z"
        looks += _switch(s, size)
        if both or s == switch:
            lines.append(line("packet", f"{w}-ports", tone="on", weight=0.4))
            lines.append(line(f"{w}-ports", f"{w}-chip", tone="on", weight=max(0.2, 0.6 * looked_at(size, s) / SN_BPPS)))
    lit = ["packet", "needed", *(["sn-ports", "sn-chip", "z-ports", "z-chip"] if both else [f"{who}-ports", f"{who}-chip"])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(size, switch),
                readouts=[readout("packets a second, in billions", f"{looked_at(size, switch):.1f}"), readout("cables full", f"{round(100 * carried(size, switch) / CABLES_GBPS)}%")])


def simulate() -> list[IdeaState]:
    def pct(size: float, switch: str) -> int:
        return round(100 * carried(size, switch) / CABLES_GBPS)

    return number([
        step(L, SETUP, "Two switches with the same ports", dict(
            novice="Dell sells both of these. Each is a flat box with 64 sockets, and each socket takes a cable that carries 400 gigabits a second. In the drawing each row of the grid stands for eight cables. On paper the two are "
                   "equally fast.",
            standard="The SN5400 at the top and the Z9664F-ON below both have 64 ports of 400 Gb/s, 25,600 Gb/s in all. A row of the grid stands for eight cables.",
            expert="SN5400 and Z9664F-ON: 64 × 400G each, 25.6 Tb/s."),
             when="unpacked", lit=["sn-ports", "sn-power", "z-ports", "z-power"],
             looks=[look("sn-ports", "64 × 400G", "second", cells=[("second", PIPES * PIPE_CELLS)]), look("z-ports", "64 × 400G", "second", cells=[("second", PIPES * PIPE_CELLS)])]),
        step(L, SETUP, "The second number on the sheet", dict(
            novice="Data travels in packets, and the switch has to read the address on every one. A small packet has an address too, and reading it is just as much work as for a large one. So there is a second limit: how many packets it can "
                   "read in a second. Here the two switches are not alike at all.",
            standard=f"Every packet has to be read, looked up and sent on, and a small one is as much work as a large one. The SN5400 manages {SN_BPPS} billion a second and the Z9664F-ON {Z_BPPS}.",
            expert=f"Forwarding rate: {SN_BPPS} against {Z_BPPS} Bpps."),
             when="reading the sheet", lit=["packet", "sn-chip", "z-chip"],
             looks=[look("packet", "4 bytes a square", "on", cells=one_packet(SMALLEST)), look("sn-chip", f"{SN_BPPS} billion", "second", fill=1), look("z-chip", f"{Z_BPPS} billion", "second", fill=1)]),
        _step("Large packets: no difference", "copying files", 1500, SN, dict(
            novice=f"Somebody copies large files. Each packet has 1,500 bytes, the usual largest size, and fills most of the grid on the left. Only {wanted(1500):.1f} billion of them fit through the cables in a second. Both switches read those "
                   "easily, and all cables are full.",
            standard=f"Files are copied in packets of 1,500 bytes. The cables are full with {wanted(1500):.1f} billion packets a second, and either switch hardly works for it.",
            expert=f"1,500 bytes: {wanted(1500):.1f} Bpps fills 25.6 Tb/s. Both at line rate."), both=True),
        _step("Short messages on the SN5400", "short messages", 128, SN, dict(
            novice=f"Now the packets are short messages of 128 bytes. To fill the same cables it takes ten times as many: {wanted(128):.1f} billion a second. The SN5400 can read {SN_BPPS}, so all its cables stay full.",
            standard=f"With packets of 128 bytes it takes {wanted(128):.1f} billion a second to fill the cables. The SN5400 can look at {SN_BPPS}, and stays full.",
            expert=f"128 bytes: {wanted(128):.1f} Bpps needed, {SN_BPPS} available. Line rate.")),
        _step("The same messages on the Z9664F-ON", "short messages", 128, Z, dict(
            novice=f"The same messages, and the same cables, on the other switch. It reads {Z_BPPS} billion packets a second and can't do more. That fills {pct(128, Z)}% of the cables. The rest of each pipe is empty, although there is plenty "
                   "waiting to be sent.",
            standard=f"The Z9664F-ON stops at {Z_BPPS} billion packets a second. At 128 bytes that is {carried(128, Z):,} Gb/s, {pct(128, Z)}% of its cables. {CABLES_GBPS - carried(128, Z):,} Gb/s stay empty with traffic waiting.",
            expert=f"128 bytes: capped at {Z_BPPS} Bpps, {carried(128, Z) / 1000:.1f} of 25.6 Tb/s."), hold=5),
        _step("The smallest packets on the SN5400", "the smallest there are", SMALLEST, SN, dict(
            novice=f"Packets can't be smaller than {SMALLEST} bytes. Now the SN5400 meets its limit too. It reads {SN_BPPS} billion a second, and that fills {pct(SMALLEST, SN)}% of the cables. Below 76 bytes a packet, no speed of cable helps it.",
            standard=f"With the smallest packets, {SMALLEST} bytes, it would take {wanted(SMALLEST):.1f} billion a second. The SN5400 stops at {SN_BPPS} and fills {pct(SMALLEST, SN)}%. Its limit lies at packets of about {smallest_full(SN):.0f} bytes.",
            expert=f"{SMALLEST} bytes: {wanted(SMALLEST):.1f} Bpps needed, {SN_BPPS} available, {pct(SMALLEST, SN)}% of line rate.")),
        _step("The smallest packets on the Z9664F-ON", "the smallest there are", SMALLEST, Z, dict(
            novice=f"The same on the other switch: {pct(SMALLEST, Z)}%. Almost three quarters of what its cables could carry is lost, without a single fault.",
            standard=f"On the Z9664F-ON the smallest packets fill {pct(SMALLEST, Z)}% of the cables: {carried(SMALLEST, Z):,} of {CABLES_GBPS:,} Gb/s.",
            expert=f"{SMALLEST} bytes: {carried(SMALLEST, Z) / 1000:.1f} Tb/s, {pct(SMALLEST, Z)}%.")),
        _step("An ordinary mixture: no difference again", "an ordinary day", AVERAGE, Z, dict(
            novice=f"Real traffic is a mixture, many small packets and some large ones. A mixture that testers often use has {AVERAGE:.0f} bytes on average. That is more than the {smallest_full(Z):.0f} the second switch needs, so both are full again. "
                   "Most buyers live here, or in the first picture. They would pay for a number that they never see.",
            standard=f"A common test mixture averages {AVERAGE:.0f} bytes a packet. The Z9664F-ON needs {smallest_full(Z):.0f} to stay full, so both switches are full again. Whoever moves files, backups or models has no use for the larger number.",
            expert=f"IMIX, {AVERAGE:.0f} bytes average: {wanted(AVERAGE):.1f} Bpps, both at line rate. The extra Bpps is idle."), both=True, said=f"{AVERAGE:.0f} on average", hold=4),
    ])


def _answer(size: int, switch: str, busy: float):
    used, asked = carried(size, switch, busy), round(CABLES_GBPS * busy)
    if used < asked:
        said = f"The {switch} runs out of packets it can look at: {used:,} of the {asked:,} Gb/s offered get through."
        tone = "warn"
    else:
        said = f"Everything gets through. It takes {wanted(size, busy):.1f} of the {RATE[switch]} billion packets a second that the {switch} can look at."
        tone = "good"
    return book(size, switch, busy), said, tone


WHAT_IF = what_if(
    "Send your own packets",
    L(novice="Choose how large the packets are, which switch they go through, and how busy the cables should be. Look for the smallest packet with which each switch still keeps up.",
      standard="Choose the packet size, the switch and how much of the cables' speed is offered. At full load the SN5400 keeps up from 76 bytes and the Z9664F-ON from about 294. At half load both limits fall.",
      expert="Load is min(offered, Bpps limit). Crossovers at 76 and 294 bytes for full load."),
    [("size", "Bytes in a packet", [(f"{n:,}", n) for n in (64, 80, 100, 128, 200, 256, 300, 512, 1500)], 3),
     ("switch", "Switch", [(SN, SN), (Z, Z)], 1),
     ("busy", "How busy the cables should be", [("25%", 0.25), ("50%", 0.5), ("75%", 0.75), ("100%", 1.0)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Packets, and how many of them are read",
    second="The gap between packets, or a figure to compare",
    good="Cables that carry packets",
    warn="The switch can read no more packets",
    off="The empty part of the cables",
    ledger={"Carrying packets": "good", "Empty": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
