"""1,000 writes, two drives, and a program that believes what it is told.

The ledger splits the writes into those on both drives, on one drive only and on
neither. Beside it stands what the program believes, which is a promise and not a
place, and so has no row.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import SHOWN, UNDER_WAY, WAITING, WRITES
from .leveling import L

ACT_PHASE = "mirror"
ACT_TITLE = "Write a thousand things twice, and pull the plug"
INTRO = L(
    novice="The simplest insurance for a computer is to keep everything on two drives. Usually one buys a card for that. The PERC S160 does it with a program, on the server's own "
           "processor. That works well, but the program has no memory that survives a power cut. Follow a thousand writes through two power cuts and see what that changes.",
    standard="The PERC S160 mirrors two drives in software. Its only memory is the server's, which forgets when the power goes. So as delivered it says \"done\" when the drives have a "
             "write, and not before. It can be told to say it earlier, and then a power cut costs more.",
    expert="PERC S160: software RAID 1, write-through by default because its cache is volatile host DRAM.")


def places(under_way: int, *, early: bool, cut: bool, battery_supply: bool) -> tuple[int, int, int]:
    """Where the thousand writes lie at the moment of asking: on both drives, on one, on neither.

    ``under_way`` writes were not finished. Said late, a cut catches them between the
    two drives at worst. Said early, they lie only in the server's memory. A battery
    supply, or no cut, gives them the time to finish.
    """
    if not cut or battery_supply:
        return WRITES, 0, 0
    return (WRITES - under_way, 0, under_way) if early else (WRITES - under_way, under_way, 0)


def believed(under_way: int, *, early: bool, cut: bool, battery_supply: bool) -> int:
    """How many writes the program was told are done."""
    return WRITES if early or not cut or battery_supply else WRITES - under_way


def lost(both: int, one: int, told: int) -> int:
    """Writes that the program believes to be done and that lie on no drive."""
    return max(0, told - both - one)


def book(both: int, one: int, none: int):
    return ledger("Where the thousand writes lie", "writes", [("On both drives", both), ("On one drive only", one), ("On neither", none)], "Writes that the program sent",
                  "arithmetic")


def _cells(both: int, extra: int) -> list:
    """The last hundred writes on one drive: those on both, those only here, and those that aren't here."""
    tail = SHOWN - (WRITES - both)
    return [("on", tail), ("second", extra), ("warn", SHOWN - tail - extra)]


def _step(label: str, when: str, prose: dict[str, str], *, both: int, one: int, none: int, told: int, early: bool, power: str = "on", supply: str = "none", memory: str = "",
          memory_tone="off", lit, lines=(), extra=(), hold: int = 3) -> dict:
    fell = lost(both, one, told) if power != "on" else 0
    looks = [
        look("program", f"{told:,} done", tone="warn" if fell else "good"),
        look("done-rule", "after the memory" if early else "after the drives", tone="on"),
        look("drive-1", f"{both + one:,} writes", tone="warn" if none and power != "on" else "on", cells=_cells(both, one)),
        look("drive-2", f"{both:,} writes", tone="warn" if (none or one) and power != "on" else "on", cells=_cells(both, 0)),
        look("mains", power, tone="good" if power == "on" else "off"),
        look("battery-supply", supply, tone="off" if supply == "none" else "good"),
        *([look("new-writes", memory, tone=memory_tone)] if memory else []),
        *extra,
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["program", "drive-1", "drive-2", *lit], looks=looks, lines=lines, hold=hold, book=book(both, one, none),
                readouts=[readout("the program believes to be done", f"{told:,}"), readout("believed done and gone", str(fell))])


def _to_drives(tone: str = "on") -> list:
    return [line("processor", "drive-1", tone=tone), line("processor", "drive-2", tone=tone)]


def simulate() -> list[IdeaState]:
    late = dict(early=False, cut=True, battery_supply=False)
    soon = dict(early=True, cut=True, battery_supply=False)
    both, one, none = places(UNDER_WAY, **late)
    both2, one2, none2 = places(WAITING, **soon)
    return number([
        step(L, SETUP, "Two drives with the same content", dict(
            novice="This is the inside of a server. A program on the left has data to save. On the right are two drives, and everything is written to both. If one drive dies, the other "
                   "still has it all. This is called a mirror.",
            standard="A program on the left writes, and every write goes to both drives on the right. If one of them dies, the other has everything. Each cell is one write, and only the last "
                     "hundred of the thousand are drawn.",
            expert="RAID 1 across two drives; the map draws the last 100 of 1,000 writes."),
             when="on an ordinary day", lit=["program", "processor", "drive-1", "drive-2"], lines=[line("program", "processor"), *_to_drives()]),
        step(L, SETUP, "A program where a card would sit", dict(
            novice="Usually a special card does the copying. It has its own chip and its own memory. Here the slot for the card is empty. A program called PERC S160 does the work on the "
                   "server's own processor, and borrows a corner of the server's memory.",
            standard="No card is fitted. The PERC S160 is a program that runs on the server's processor and uses part of the server's memory. A real card has a memory that keeps its "
                     "contents through a power cut. This memory doesn't.",
            expert="Software RAID: host CPU, host DRAM, no protected cache."),
             when="on the order form", lit=["processor", "new-writes", "card-slot", "real-card"],
             looks=[look("card-slot", "empty", tone="off"), look("real-card", "remembers", tone="second")]),
        _step("As delivered, \"done\" comes after the drives", "the first evening", dict(
            novice="The program sends a thousand things to be saved. For each one it waits for the word \"done\". The S160 says it only when the write lies on both drives. That is slower, and it is "
                   "true every time.",
            standard="1,000 writes, 2,000 with the copies. The S160 says \"done\" for each only when both drives have it. The program believes in 1,000 writes, and 1,000 are there.",
            expert="Write-through: ack after both members complete. 1,000 acked, 1,000 on both."),
              both=WRITES, one=0, none=0, told=WRITES, early=False, lit=["processor", "done-rule"],
              lines=[line("program", "processor"), *_to_drives(), line("processor", "done-rule", tone="good"), line("done-rule", "program", tone="good")]),
        _step("The power fails", "at 21:14", dict(
            novice="The power goes off while the last four writes are on their way. The first drive has them and the second hasn't. But the S160 hadn't said \"done\" for those four yet. So the "
                   "program believes in 996 writes, and those are really there. It can send the last four again.",
            standard="The power fails in the middle of the last four writes. They lie on one drive only, in blue. The program was never told that they are done. It believes in 996, and all "
                     "996 lie on both drives.",
            expert="Four in flight, on one member only and unacked. 996 acked, 996 mirrored: no acknowledged loss."),
              both=both, one=one, none=none, told=believed(UNDER_WAY, **late), early=False, power="off", lit=["mains"], hold=5),
        _step("A check makes both halves equal", "the next morning", dict(
            novice="The server starts again, and its two drives differ in four places. Someone has to start a check. It compares them, takes the first drive to be right and copies the four to the "
                   "second. If nobody starts it, the two drives may stay different for a long time.",
            standard="The two halves differ in four places. An administrator starts the check, which by default trusts the first drive and copies its version to the second. Dell recommends "
                     "running it regularly, since the difference can't be seen from outside.",
            expert="Consistency check, started by an admin. The primary member wins by default. Four mismatches repaired."),
              both=WRITES, one=0, none=0, told=believed(UNDER_WAY, **late), early=False, lit=["check"],
              lines=[line("check", "drive-2", tone="second"), line("drive-1", "drive-2", tone="second")], extra=[look("check", "4 places put right", tone="second")]),
        _step("\"Done\" is said early, for speed", "a month later", dict(
            novice="Saving feels slow, so someone changes a setting. Now the S160 says \"done\" as soon as a write lies in the server's memory. The program gets on with its work. At any moment some "
                   "writes, fifty here, are in memory and on no drive yet.",
            standard="With SATA drives the setting can be changed so that \"done\" comes when a write lies in memory. The program has heard it 1,000 times. 950 writes are on the drives, and 50 are "
                     "still waiting in memory.",
            expert="Write-back on SATA: ack from host DRAM. 1,000 acked, 950 destaged, 50 dirty."),
              both=both2, one=one2, none=none2, told=WRITES, early=True, memory="50 wait here", memory_tone="on", lit=["processor", "new-writes", "done-rule"],
              lines=[line("program", "processor"), *_to_drives(), line("processor", "new-writes"), line("new-writes", "done-rule", tone="good"), line("done-rule", "program", tone="good")]),
        _step("The power fails again", "at 21:14, once more", dict(
            novice="The power goes off, and the server's memory is empty at once. The fifty writes in it are gone. The numbers of the drives look the same as a moment before, but then the fifty were on "
                   "their way, and now they will never come. The program still believes that all thousand are done.",
            standard="The memory forgets, and the 50 writes in it are gone. The row of numbers is the same as before the cut. The program was told that 1,000 are done, so nothing will ever make "
                     "it send those 50 again.",
            expert="50 dirty writes lost from volatile cache. 1,000 acked, 950 on disk: acknowledged data loss."),
              both=both2, one=one2, none=none2, told=believed(WAITING, **soon), early=True, power="off", memory="empty", memory_tone="warn", lit=["mains", "new-writes", "real-card"], hold=4,
              extra=[look("real-card", "would remember", tone="second")]),
        _step("The same cut with a battery supply", "after a purchase", dict(
            novice="This is why Dell recommends a battery supply for the whole server when the early \"done\" is switched on. The power fails, the battery takes over for some minutes, and the fifty "
                   "writes reach both drives. The saving on the card has turned into the price of a battery.",
            standard="A battery supply, a UPS, keeps the whole server running, so the 50 waiting writes reach the drives. Dell recommends one for exactly this setting. It has to be bought, and its "
                     "battery has to be replaced every few years.",
            expert="UPS holds the host up and the cache destages. Dell's stated condition for write-back."),
              both=WRITES, one=0, none=0, told=WRITES, early=True, power="off", supply="carries on", memory="all written", memory_tone="good",
              lit=["battery-supply", "new-writes", "processor"], lines=[line("battery-supply", "new-writes", tone="good"), *_to_drives()]),
    ])


def _answer(setting: str, power: str, under_way: int):
    early = setting == "early"
    how = dict(early=early, cut=power != "stays", battery_supply=power == "battery")
    both, one, none = places(under_way, **how)
    told = believed(under_way, **how)
    gone = lost(both, one, told)
    start = "For NVMe drives the early \"done\" can't be chosen, so it comes after the drives. " if setting == "nvme" else ""
    if gone:
        said, tone = f"{gone} writes are gone, and the program was told that they are done.", "warn"
    elif one:
        said, tone = f"{start}{one} writes lie on one drive only, and the program knows that they aren't done. A check has to make the drives equal.", "second"
    elif power == "battery":
        said, tone = f"{start}The battery supply gave the last {under_way} writes time to reach both drives. Nothing is lost.", "good"
    else:
        said, tone = f"{start}All {WRITES:,} writes lie on both drives. The setting only matters on the day the power fails.", "good"
    return book(both, one, none), said, tone


WHAT_IF = what_if(
    "Pull the plug yourself",
    L(novice="Choose when \"done\" is said, what the power does and how many writes were not finished. Look for the case in which the program believes something that isn't true.",
      standard="Choose when \"done\" is said, what the power does and how many writes were under way. Only one of the settings can lose a write that was called done.",
      expert="Ack policy, power event and outstanding writes against acknowledged loss."),
    [("setting", "\"Done\" is said", [("After the drives", "late"), ("After the memory, SATA drives", "early"), ("After the memory, NVMe drives", "nvme")], 0),
     ("power", "The power", [("Fails, no battery supply", "fails"), ("Fails, with a battery supply", "battery"), ("Stays on", "stays")], 0),
     ("under_way", "Writes not finished", [("4", 4), ("50", 50), ("200", 200)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Written to the drives, or on the way there",
    second="On one drive only and mended, or a real card",
    good="Rightly called done, or power is there",
    warn="Not on this drive: on its way, or lost",
    ledger={"On both drives": "on", "On one drive only": "second", "On neither": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
