"""One packet in 32,768, and how much of the traffic that explains.

The ledger splits 100 percent of the traffic into what is surely backup, what is
surely something else and what can't yet be said. The total never moves.
"""

from __future__ import annotations

from math import sqrt

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BACKUP, HEADER_BYTES, LINE_GBPS, PACKET_BYTES, RATE, STRANGER, TOO_FEW
from .leveling import L

ACT_PHASE = "ask-a-few"
ACT_TITLE = "Look at a few packets, and say whose traffic it is"
INTRO = L(
    novice="A network switch passes on more than a million packets every second. Suppose you want to know who fills the line. Writing everything down is out of the question. So the switch does what is done before an "
           "election: it asks a few. Watch how little it has to look at before the answer is good, and what it will never see.",
    standard="With sFlow a switch takes one packet in 32,768, cuts off its first 128 bytes and sends them to a collecting computer. After 1,000 such samples it is known to within 3 points how much of the traffic is backup. A visitor "
             "with 20 packets is almost never seen.",
    expert="sFlow at 1:32,768. Error scales with 1/√samples, whatever the line rate. Rare flows go unseen.")


def packets_a_second(load: float = 1.0) -> float:
    return load * LINE_GBPS * 1e9 / (PACKET_BYTES * 8)


def error(samples: float) -> float:
    """Points by which the backup's share may be wrong, 19 times out of 20."""
    return round(196 * sqrt(BACKUP * (1 - BACKUP) / samples), 1)


def known(samples: float) -> tuple[float, float, float]:
    """Surely backup, surely something else, can't be said: percent of the traffic."""
    if samples < TOO_FEW:
        return 0.0, 0.0, 100.0
    off = error(samples)
    backup, other = round(100 * BACKUP - off, 1), round(100 * (1 - BACKUP) - off, 1)
    return backup, other, round(100 - backup - other, 1)


def seen(visitor: int, rate: int = RATE) -> float:
    """The chance that at least one of a visitor's packets is looked at. Nobody else's packets matter."""
    return 1 - (1 - 1 / rate) ** visitor


def book(samples: float):
    backup, other, unsaid = known(samples)
    return ledger("What can be said about the traffic", "percent", [("Surely backup", backup), ("Surely something else", other), ("Can't be said yet", unsaid)], "All the traffic", "arithmetic")


def answer_cells(samples: float):
    """100 squares, one for each percent."""
    backup, other, _ = known(samples)
    b, o = round(backup), round(other)
    return [("on", b), ("off", 100 - b - o), ("second", o)]


COLUMNS, ROWS = 40, 8


def stream(looking: bool = False, stranger: bool = False):
    """The packets on the line: seven in ten yellow. The one the switch takes is green, the stranger's is orange."""
    beat = ["on", "on", "second", "on", "on", "on", "second", "on", "second", "on"]
    tones = [beat[(3 * (i // COLUMNS) + i % COLUMNS) % len(beat)] for i in range(COLUMNS * ROWS)]
    if looking:
        tones[8] = "good"
    if stranger:
        tones[COLUMNS * 5 + 31] = "warn"
    return [(t, 1) for t in tones]


def _count(n: float) -> str:
    return f"{n / 1e6:.1f} million" if n < 1e7 else f"{n / 1e6:.0f} million"


def _time(seconds: float) -> str:
    if seconds < 10:
        return f"{seconds:.1f} seconds"
    return f"{seconds:.0f} seconds" if seconds < 120 else f"{seconds / 60:.1f} minutes"


def _step(label: str, when: str, samples: int, prose: dict[str, str], *, stranger: bool = False, hold: int = 3) -> dict:
    gone = samples * RATE
    off = error(samples) if samples else 0
    good = samples and off <= 3
    looks = [
        look("stream", tone="on", cells=stream(bool(samples), stranger)),
        look("counter", _count(gone) if samples else "nobody counts", tone="on" if samples else "off"),
        look("taker", "1 in 32,768" if samples else "off", tone="good" if samples else "off"),
        look("strip", "128 bytes" if samples else "none", tone="good" if samples else "off"),
        look("collector", f"{samples:,} samples" if samples else "no samples", tone="good" if samples else "off"),
        look("answer", f"70%, give or take {off:g}" if samples else "no idea", tone="on" if good else "warn" if samples else "off", cells=answer_cells(samples)),
        look("full-copy", "10,000 Mb/s", tone="off"),
        look("stranger", f"{STRANGER} packets" if stranger else "nobody", tone="warn" if stranger else "off"),
        look("senders", "full line", tone="on"), look("receivers", "everything", tone="on"),
    ]
    lines = [line("senders", "stream", weight=1), line("stream", "receivers", weight=1)]
    if samples:
        lines += [line("stream", "taker", tone="good", weight=0.1), line("taker", "strip", tone="good", weight=0.1), line("strip", "collector", tone="good", weight=0.1), line("collector", "answer", tone="good", weight=0.1)]
    if stranger:
        lines.append(line("stranger", "stream", tone="warn", weight=0.05))
    lit = ["stream", "senders", "receivers", *(["taker", "strip", "collector", "answer", "counter"] if samples else ["answer"]), *(["stranger"] if stranger else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(samples),
                readouts=[readout("packets looked at", f"{samples:,}"), readout("time on a full line", _time(gone / packets_a_second()) if samples else "none"),
                          *([readout("chance that the stranger was seen", f"{100 * seen(STRANGER):.2f}%")] if stranger else [])])


def simulate() -> list[IdeaState]:
    each = packets_a_second() / RATE
    return number([
        step(L, SETUP, "A line full of other people's packets", dict(
            novice="Everything that is sent over a network is cut into packets. Here a switch passes on 1.25 million of them each second. The yellow ones belong to the nightly backup, the blue ones to everything else. The switch "
                   "doesn't know that. It only passes them on.",
            standard="A line of 10 Gb/s is full. That is 1.25 million packets of 1,000 bytes a second. Yellow is backup, blue is the rest, and nobody has written down which is which.",
            expert="10G at line rate, 1,000-byte packets: 1.25 Mpps, unclassified."),
             when="02:00", lit=["senders", "stream", "receivers"],
             looks=[look("stream", tone="on", cells=stream()), look("senders", "full line"), look("receivers", "everything")],
             lines=[line("senders", "stream", weight=1), line("stream", "receivers", weight=1)]),
        step(L, SETUP, "Two ways to find out", dict(
            novice="You could copy everything. For that you would need a second line as thick as the first and a computer that can swallow it. Or the switch takes one packet out of 32,768, cuts off a strip from its front and sends "
                   "only that. The strip says who is writing to whom. The packet itself goes on its way.",
            standard="A full copy needs another 10,000 Mb/s. sFlow takes one packet in 32,768 and sends its first 128 bytes, which say who sent it to whom. That is about 0.04 Mb/s. The packet is passed on like all the others.",
            expert=f"Mirror: 10 Gb/s. sFlow 1:32,768, 128-byte headers: {each:.0f} samples/s, about 0.04 Mb/s before encapsulation."),
             when="before it starts", lit=["full-copy", "taker", "strip", "collector"],
             looks=[look("full-copy", "10,000 Mb/s", tone="warn"), look("taker", "1 in 32,768", tone="good"), look("strip", "128 bytes", tone="good"), look("collector", "0.04 Mb/s", tone="good")],
             lines=[line("taker", "strip", tone="good", weight=0.1), line("strip", "collector", tone="good", weight=0.1)]),
        _step("Nobody looks", "02:00", 0, dict(
            novice="At first sFlow is off. The line is full, the nightly work is slow, and nobody can say why. All the squares of the answer are dark.",
            standard="sFlow is off until somebody turns it on. The line is full and all 100 percent of it are unknown.",
            expert="Disabled by default: no visibility.")),
        _step("100 samples", "2.6 seconds later", 100, dict(
            novice="It is on. After not quite three seconds, 3.3 million packets have gone by and 100 were looked at. About 70 of them were backup. With so few the true number may be 9 points higher or lower. The dark "
                   "squares in the middle are what can't be said yet.",
            standard="100 samples put the backup at 70%, give or take 9 points. So 61% are surely backup, 21% are surely something else, and 18% can't be told yet.",
            expert="n = 100: ±9.0 points at 95%.")),
        _step("1,000 samples, and it is good enough", "26 seconds later", 1_000, dict(
            novice="After 26 seconds 1,000 packets have been looked at. 33 million went by. Now it is known to within 3 points: the backup fills about 70 percent of the line. That is enough to go and move the backup to another "
                   "hour, and nobody ever saw the other 32.8 million.",
            standard="With 1,000 samples the error is 2.8 points, and only 5.6% of the traffic stays unsaid. It took 26 seconds and one packet in 32,768. That is good enough to act on.",
            expert="n = 1,000 in 26 s: ±2.8 points. Actionable at a 0.003% sampling rate."), hold=5),
        _step("10,000 samples", "4.4 minutes later", 10_000, dict(
            novice="Ten times as many samples take ten times as long and make the dark part three times smaller. After four minutes it is less than two squares wide. Waiting longer hardly helps.",
            standard="Ten times the samples cut the error to a third, 0.9 points. To halve it again takes four times as long.",
            expert="n = 10,000: ±0.9. Square-root returns.")),
        _step("A stranger sends 20 packets", "04:13", 10_000, dict(
            novice="At 04:13 somebody tries a door. It takes them 20 packets, one of which is the orange square. The chance that the switch looked at even one of the 20 is 1 in about 1,640. The answer looks as it did before. It doesn't "
                   "say that anything is missing.",
            standard="Somebody knocks with 20 packets among millions. The chance that one of them was taken is 0.06%. The picture stays the same, and nothing in it hints at what it doesn't show.",
            expert="20-packet flow at 1:32,768: 0.06% detection. sFlow is accounting and no audit trail."), stranger=True, hold=4),
    ])


def _answer(rate: int, seconds: float, load: float):
    samples = packets_a_second(load) * seconds / rate
    n = f"{samples:,.0f}"
    if samples < TOO_FEW:
        few = "Not one sample is" if round(samples) == 0 else "Only 1 sample is" if round(samples) == 1 else f"Only {n} samples are"
        return book(samples), f"{few} expected, and that is too few to say anything.", "off"
    off = error(samples)
    said = f"About {n} samples: the backup's share is known to within {off:.1f} points."
    if off <= 3:
        return book(samples), said[:-1] + ", which is good enough to act on.", "good"
    return book(samples), said, "on"


def _lasts(samples: int) -> float:
    """Seconds until a full line has given this many samples at the usual rate, as in the story."""
    return samples * RATE / packets_a_second()


WHAT_IF = what_if(
    "Choose how often and how long to look",
    L(novice="Choose how many packets go by for each one that is looked at, how long you wait, and how full the line is. Look for the moment when a quiet line is known as well as a busy one.",
      standard="Choose the rate, the time and the load of the 10 Gb/s line. Different choices with the same number of samples give the same error.",
      expert="Rate, window and load. Only n = pps × t / rate matters."),
    [("rate", "One packet in", [("4,096 (OS10, lowest)", 4_096), ("10,000 (SONiC at 10G)", 10_000), ("32,768 (OS10, usual)", RATE), ("65,535 (OS10, highest)", 65_535)], 2),
     ("seconds", "Time", [(_time(_lasts(n)), _lasts(n)) for n in (100, 1_000, 10_000)] + [ ("1 hour", 3_600), ("8 hours", 28_800)], 1),
     ("load", "The line is", [("full", 1.0), ("a tenth full", 0.1), ("a hundredth full", 0.01), ("almost idle, 0.01%", 0.0001)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Backup, and a full line",
    second="Everything else on the line",
    good="Looked at, and on its way to be counted",
    warn="The stranger, or too rough or too much",
    off="Not known, or nobody looks",
    ledger={"Surely backup": "on", "Surely something else": "second", "Can't be said yet": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert HEADER_BYTES == 128
