"""An old array leaves at noon, because the servers only know the machine in between.

The ledger says where the data lie: only on the old array, on both, or only on
the new one. The old one may go when nothing lies on it alone.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DATA_TB, HALFWAY, MACHINES, RACK_UNITS, SERVERS
from .leveling import L

ACT_PHASE = "swap"
ACT_TITLE = "Swap a whole storage array while the servers work"
INTRO = L(
    novice="Companies keep their data in large boxes full of drives, called storage arrays. After some years a new one is bought, and everything has to move across. Usually the servers that use the data have to stop for that. The metro "
           "node is a pair of machines that stands in between and makes the move invisible. Watch what it saves, and when it is paid for.",
    standard="The metro node stands between the servers and their storage and shows the servers a disk of its own. Behind it a new array can take over from an old one while the servers work. Getting it in between costs one last "
             "interruption, and every request goes through it from then on.",
    expert="Storage virtualization in the data path: a stable virtual volume in front, RAID-1 device migration behind. One outage to insert it, in-band for good.")


def mirror(copied: float) -> tuple[float, float, float]:
    """Data only on the old array, on both, and only on the new one, while the mirror grows."""
    both = round(DATA_TB * copied, 2)
    return DATA_TB - both, both, 0


def let_go(old: float, both: float, new: float) -> tuple[float, float, float]:
    """The old array is let go. That is refused as long as anything lies on it alone."""
    return (old, both, new) if old else (0, 0, both + new)


def interruptions(renewals: int, servers: int, metro_node: bool) -> int:
    """How often a server has to stop: once at each renewal, or once in all."""
    return servers if metro_node else servers * renewals


def book(old: float, both: float, new: float):
    return ledger("Where the data are", "TB", [("Only on the old array", old), ("On both arrays", both), ("Only on the new array", new)], "All the data", "illustrative")


def _array(id: str, alone: float, both: float, text: str, gone: str = ""):
    if gone:
        return look(id, gone, tone="off")
    cells = [("good", round(both)), ("on", round(alone))]
    return look(id, text, tone="on" if alone else "good" if both else "second", cells=cells)


def _step(label: str, when: str, data: tuple[float, float, float], stops: int, without: int, prose: dict[str, str], *, inside: bool = True, stopped: bool = False, connected: bool = True, gone: bool = False,
          hold: int = 3) -> dict:
    old, both, new = data
    looks = [
        *[look(f"server-{i + 1}", "stopped" if stopped else "working", tone="warn" if stopped else "good") for i in range(SERVERS)],
        look("stops-with", str(stops), tone="warn" if stops else "good"),
        look("stops-without", str(without), tone="warn" if without else "good"),
        _array("old-array", old, both, f"{old + both:g} TB", "carried out" if gone else ""),
        _array("new-array", new, both, f"{both + new:g} TB" if both + new else "empty", "" if connected else "not here yet"),
    ]
    if inside:
        looks += [look("virtual-disk", f"{DATA_TB} TB", tone="second"), look("machine-a"), look("machine-b"),
                  look("leg-old", "let go" if gone else "whole", tone="off" if gone else "good" if both and not old else "on", fill=0 if gone else 1),
                  look("leg-new", f"{100 * (both + new) / DATA_TB:.0f}%" if connected else "none", tone="off" if not connected else "good" if both else "on", fill=(both + new) / DATA_TB)]
        lines = [line("servers", "virtual-disk", tone="warn" if stopped else "second", weight=0.6, moving=not stopped)]
        if not gone:
            lines.append(line("leg-old", "old-array", tone="good" if both and not old else "on", weight=0.6, moving=not stopped))
        if connected:
            lines.append(line("leg-new", "new-array", tone="on" if gone else "good", weight=0.6 * (both + new) / DATA_TB))
    else:
        looks += [look(r, tone="off") for r in ("metro-node", "virtual-disk", "machine-a", "machine-b", "leg-old", "leg-new")]
        lines = [line("servers", "old-array", "straight to the old array", tone="on", weight=0.6)]
    lit = ["servers", *[f"server-{i + 1}" for i in range(SERVERS)], "stops-with", *([] if gone else ["old-array"]), *(["new-array"] if connected else []),
           *(["metro-node", "virtual-disk", "machine-a", "machine-b", *([] if gone else ["leg-old"]), *(["leg-new"] if connected else [])] if inside else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(old, both, new),
                readouts=[readout("times the servers stopped", str(stops)), readout("goes through the metro node", "every request" if inside else "nothing")])


def simulate() -> list[IdeaState]:
    start, equal = mirror(0), mirror(1)
    return number([
        step(L, SETUP, "Servers, and the box with their data", dict(
            novice="On the left are three servers, the computers that do a company's work. Their data lie on the right, in a storage array: a big box of drives that many servers share. One square is one terabyte. This array is old, and a "
                   "new one has been ordered, perhaps from another maker.",
            standard="Three servers on the left, and their 100 TB on a shared storage array on the right, one square a terabyte. The array has reached the end of its years. Its successor may come from another maker, so the two know "
                     "nothing of each other.",
            expert="Three hosts, 100 TB on a legacy array. Replacement is heterogeneous, so no native replication."),
             when="Thursday", lit=["servers", "old-array"], looks=[look("old-array", "100 TB", tone="on", cells=[("on", DATA_TB)]), look("new-array", "ordered", tone="off")]),
        step(L, SETUP, "The machines that go in between", dict(
            novice="In the middle is the metro node, two machines side by side. The servers will talk to it and no longer to the array. It shows them a disk of its own, and only it knows where the data really are. If one of its two machines "
                   "fails, the other carries on.",
            standard="The metro node is a pair of machines in 6U. To the servers it shows a disk of its own, and behind that it can point to any array, or to two at once. Either machine carries on alone if the other fails.",
            expert="mn-216, two directors, 6U. Presents virtual volumes; back-end devices can be RAID-1 across arrays."),
             when="still in its boxes", lit=["metro-node", "virtual-disk", "machine-a", "machine-b", "leg-old", "leg-new"], looks=[look("new-array", "ordered", tone="off")]),
        _step("Straight to the old array", "Friday", start, 0, 0, dict(
            novice="This is how it is today. The servers go straight to the old array and know it by name. If the array were taken away now, all of them would stand still.",
            standard="The servers address the old array directly. Its name is written into each of them, and that is why replacing it means stopping them.",
            expert="Hosts log in to the array itself; LUN identity ties them to it."), inside=False, connected=False),
        _step("The metro node goes in between", "Saturday, 23:00", start, 1, 0, dict(
            novice="On Saturday night the servers are stopped. The metro node is put in between, and each server is shown the new disk in place of the old one. Not one byte has been moved. This is the last interruption, and it is paid before there is "
                   "any gain.",
            standard="The servers are stopped, the old array is connected to the metro node, and the servers are given its disk. The data stay where they are. Dell says of a database that putting it in later causes an outage.",
            expert="Cutover: hosts down, LUNs claimed and encapsulated 1:1, new identity presented. Zero data moved, one outage taken."), stopped=True, connected=False),
        _step("A new array, and a mirror that grows", "Monday", mirror(HALFWAY), 1, 0, dict(
            novice="The servers are working again. The new array is connected behind the metro node, which now copies everything across. Green squares lie on both arrays. What the servers write in the meantime goes to both.",
            standard="The new array is connected behind the metro node, and the data are mirrored onto it while the servers work. 40 TB are on both arrays, in green. 60 TB are still on the old one alone, in yellow.",
            expert="Migration started: temporary RAID-1, new leg at 40%. Writes go to both legs.")),
        _step("Both arrays hold everything", "Tuesday, 11:00", equal, 1, 0, dict(
            novice="Now every square is green on both sides. Nothing lies on the old array alone any more. From this moment it may go, and not one moment earlier.",
            standard="The mirror is complete. All 100 TB are on both arrays, so either could be taken away.",
            expert="Legs in sync; the source is now disposable.")),
        _step("At noon the old array is let go", "Tuesday, 12:00", let_go(*equal), 1, 1, dict(
            novice="The metro node lets go of the old array, and two people carry it out in the middle of the working day. Look at the servers: they are still working. The disk they see has the same name and the same size as before. "
                   "Without the metro node this day would have been a weekend with everything switched off.",
            standard="The old array is taken out of the mirror and carried away at noon. The servers go on working, because the disk they see hasn't changed. Without the metro node this is the step at which they would have stopped.",
            expert="Commit detaches the source leg. Virtual volume unchanged, no host action, no outage."), gone=True, hold=5),
        _step("The day after, the counter stays", "Wednesday", let_go(*equal), 1, 1, dict(
            novice="The renewal is done and the metro node is still there. Every request goes through its two machines, today and for as long as they stand. The count is one interruption with it and one without. Someone who renews once has "
                   "gained nothing. The gain begins with the next array.",
            standard="Both ways stand at one interruption, so the first renewal has gained nothing but the freedom to choose the hour. The second one is where it pays. Until then two more machines in 6U need power, updates and a contract, and "
                     "every request goes through them.",
            expert="Break-even at one renewal, gain from the second. The cost is permanent: in-band latency, 6U, firmware and support."), gone=True, hold=4),
    ])


def _answer(copied: float, leaves: bool, renewals: int):
    data = mirror(copied)
    alone = data[0]
    after = let_go(*data) if leaves else data
    with_it, without = interruptions(renewals, 1, True), interruptions(renewals, 1, False)
    if renewals == 1:
        count = f"Each server stops once, as it would without the metro node, and {MACHINES} more machines in {RACK_UNITS}U stay in the way."
    else:
        count = f"Over {renewals} renewals each server stops {with_it} {'time' if with_it == 1 else 'times'}, in place of {without} times without the metro node."
    if leaves and alone:
        said, tone = f"The old array can't be let go, because {alone:g} TB lie on it alone.", "warn"
    elif leaves:
        said, tone = "The old array is carried out, and no server notices.", "good"
    elif alone:
        said, tone = f"{alone:g} TB lie on the old array alone, so it has to stay for now.", "on"
    else:
        said, tone = "Everything is on both arrays, so either of them could go.", "good"
    return book(*after), f"{said} {count}", tone


WHAT_IF = what_if(
    "When may the old array go?",
    L(novice="Choose how much has been copied, whether somebody lets the old array go, and how many times the storage will be replaced in all. Look for the moment from which it may go, and for the renewal from which the metro node "
             "saves something.",
      standard="The metro node is in place. Choose how far the mirror is, whether the old array is let go, and how many renewals there will be. Letting go works only when nothing lies on the old array alone. One renewal saves no interruption; "
               "the gain begins with the second.",
      expert="Mirror state × commit × refresh count. Commit needs the legs in sync; break-even is one refresh."),
    [("copied", "Copied to the new array", [("nothing yet", 0.0), (f"{round(DATA_TB * HALFWAY)} of {DATA_TB} TB", HALFWAY), ("everything", 1.0)], 2),
     ("leaves", "The old array", [("stays", False), ("is let go", True)], 1),
     ("renewals", "Renewals of the storage in all", [(str(n), n) for n in (1, 2, 3, 4, 6)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Data on one array only, or a machine at work",
    second="The disk that the servers see",
    good="Data on both arrays, or servers at work",
    warn="Servers stopped, and each interruption",
    off="Not here yet, let go or carried out",
    ledger={"Only on the old array": "on", "On both arrays": "good", "Only on the new array": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
