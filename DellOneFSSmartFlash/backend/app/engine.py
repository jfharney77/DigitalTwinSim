"""100 reads on one storage node, and where each of them finds its answer.

The ledger splits them into memory, flash and disk. The flash can only answer what
has been in memory before and was kept when it went out.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ASKED_BEFORE, DISK_MS, FLASH_MS, IN_MEMORY, MEMORY_MS, READS, ROW_BLOCKS
from .leveling import L

ACT_PHASE = "basket"
ACT_TITLE = "Ask for 100 things, and see where each is found"

INTRO = L(
    novice="A storage machine has a small, fast memory and many slow disks. What the memory has no more room for used to be simply forgotten. SmartFlash puts a basket under the table to catch it. Watch what the basket is worth on its first "
           "day, after some days, for a film, and on the morning after a restart.",
    standard="SmartFlash keeps on flash what the memory of a storage node has just dropped. So it is empty when it is new, it fills with whatever people ask for, it leaves long rows to the disks, and it survives a restart that empties the memory.",
    expert="L3 cache as an L2 eviction cache: cold at day zero, filtered against sequential reads, persistent over reboots.")


def kept(blocks_in_a_row: int, times_read: int = 1, was_in_memory: bool = True) -> bool:
    """Dell's filter: does a block that leaves the memory land on the flash?"""
    if not was_in_memory or blocks_in_a_row >= ROW_BLOCKS:
        return False
    return blocks_in_a_row == 1 or times_read >= 2


def answered(warmth: float, asked_before: int = ASKED_BEFORE, *, rows: bool = False, restarted: bool = False) -> tuple[int, int, int]:
    """Of 100 reads: from memory, from the flash, from a disk.

    ``warmth`` is how much of what people ask for again has landed on the flash, 0 to 1.
    A restart empties the memory and leaves the flash as it is. Long rows come from the disks.
    """
    if rows:
        return 0, 0, READS
    memory = 0 if restarted else IN_MEMORY
    flash = round(asked_before * warmth)
    return memory, flash, READS - memory - flash


def average_ms(parts: tuple[int, int, int]) -> float:
    memory, flash, disk = parts
    return round((memory * MEMORY_MS + flash * FLASH_MS + disk * DISK_MS) / READS, 2)


def book(parts: tuple[int, int, int]):
    return ledger("Where 100 reads found their answer", "reads", [("In memory", parts[0]), ("On the flash", parts[1]), ("On a disk", parts[2])], "Reads asked for", "arithmetic")


def _step(label: str, when: str, warmth: float | None, prose: dict[str, str], *, rows: bool = False, restarted: bool = False, hold: int = 3) -> dict:
    parts = memory, flash, disk = answered(warmth or 0, rows=rows, restarted=restarted)
    wait = average_ms(parts)
    fitted = warmth is not None
    falling = fitted and bool(warmth) and not restarted
    basket = ("none fitted", None, "off") if not fitted else ("empty", 0, "off") if not warmth else ("still full" if restarted else "not touched" if rows else "full", 1, "second")
    looks = [
        look("reads", f"{disk} from a disk", tone="warn", cells=[("on", memory), ("second", flash), ("warn", disk)]),
        look("memory", "swept clean" if restarted else "full", tone="off" if restarted else "on", fill=0 if restarted else 1),
        look("sieve", "no basket under it" if not fitted else "turns long rows away" if rows else "single sheets fall" if falling else "nothing has fallen yet", tone="on" if falling and not rows else "off"),
        look("flash", basket[0], tone=basket[2], fill=basket[1]),
        look("disks", f"{disk} trips", tone="warn"),
        look("wait", "read ahead" if rows else f"{wait:.2f} ms", tone="off" if rows else "warn", fill=None if rows else wait / DISK_MS),
    ]
    # Whatever comes from a disk goes over the table on its way to whoever asked.
    lines = [line("disks", "memory", tone="warn", weight=disk / READS), line("memory", "reads", tone="on" if memory else "warn", weight=(memory + disk) / READS)]
    if flash:
        lines.append(line("flash", "reads", tone="second", weight=flash / READS))
    if falling:
        lines.append(line("memory", "sieve", tone="warn" if rows else "on", weight=0.3))
        if not rows:
            lines.append(line("sieve", "flash", tone="on", weight=0.3))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["reads", "memory", "disks", "wait", *(["sieve", "flash"] if fitted else [])], looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("average wait", "the disks read ahead" if rows else f"{wait:.2f} ms"), readout("without SmartFlash", "the same" if rows or not warmth else f"{average_ms(answered(0, restarted=restarted)):.2f} ms")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A small table and a long corridor", dict(
            novice="This is one storage machine, a node. People ask it for things, and here we watch 100 of their questions. In the middle is its memory. Think of a small table: what lies on it is there at once. On the right are the disks. They hold "
                   "everything, and they are at the end of a long corridor. Going there takes fifty times as long.",
            standard="One storage node and 100 reads. What is in memory is answered in about 0.1 milliseconds. What isn't has to come from a disk, which takes 5 in this story, fifty times as long.",
            expert="One node, 100 reads. L2 at 0.1 ms, HDD at 5 ms."),
             when="the machine", lit=["reads", "memory", "disks"], looks=[look("memory", "0.1 ms", tone="on"), look("disks", "5 ms", tone="warn")]),
        step(L, SETUP, "What falls off the table", dict(
            novice="The table is small. When something new comes in from a disk, the thing that nobody has used for longest has to go. So far it was simply forgotten. SmartFlash hangs a basket under the edge, made of flash drives, and a sieve above it. "
                   "What falls in can be had again in a fifth of a millisecond.",
            standard="When something new comes into memory, the oldest unused block has to go. SmartFlash catches it on flash drives in the node, after a filter has looked at it. From there it can be read again in about 0.2 milliseconds.",
            expert="L2 evictions pass a filter into L3 on SSD, 0.2 ms."),
             when="the addition", lit=["memory", "sieve", "flash"], looks=[look("memory", "full", tone="on", fill=1), look("flash", "0.2 ms", tone="second")],
             lines=[line("memory", "sieve", tone="on", weight=0.3), line("sieve", "flash", tone="on", weight=0.3)]),
        _step("A node without it", "last week", None, dict(
            novice="Before the flash went in, 20 of 100 questions found their answer on the table. For the other 80 somebody had to go down the corridor. On average a question waited 4.02 milliseconds, and nearly all of that was walking.",
            standard="Without SmartFlash 20 of 100 reads find their block in memory and 80 go to a disk. The average wait is 4.02 ms, and the disks make up 4.00 of it.",
            expert="20 / 0 / 80, mean 4.02 ms.")),
        _step("Switched on, and empty", "Monday, 09:00", 0, dict(
            novice="On Monday the flash drives are in, paid for and switched on. Somebody measures at once. The first 100 questions bring 20 from the table and 80 from the corridor, 4.02 milliseconds, exactly as last week. The basket is empty. It can only "
                   "hold what has been on the table and fallen off, and nothing has fallen yet.",
            standard="The flash is fitted and switched on, and the first 100 reads are as slow as before. The flash holds only what has been in memory and was dropped since. So far that is nothing.",
            expert="Cold L3: 20 / 0 / 80, 4.02 ms. No prefill."), hold=6),
        _step("After some days of ordinary work", "the week after", 1, dict(
            novice="For some days people have worked as usual, and what fell off the table has filled the basket. Now 60 of the 80 are found there. 20 have never been asked for before, so they still come from a disk. The wait is down to 1.14 "
                   "milliseconds, and the 20 long walks make up almost all of it.",
            standard="After some days the flash holds what people come back to. 60 of the 80 are answered from it, and the average wait falls to 1.14 ms, three and a half times as fast. The 20 that still need a disk make up 1.00 of the 1.14.",
            expert="Warm: 20 / 60 / 20, 1.14 ms. HDD misses dominate the mean."), hold=4),
        _step("Somebody copies films", "one evening", 1, dict(
            novice="In the evening somebody copies films, each read from its first minute to its last. Such long rows are turned away at the sieve, for a disk is good at reading on and on, and they would only fill the basket with things nobody asks for twice. "
                   "So all 100 come from the disks. Whoever has nothing but films has paid for a basket that stays empty.",
            standard="Films are read from end to end. Rows of 16 blocks or more, which is 128 KB, aren't kept, because disks are good at them. All 100 reads come from the disks, and for this kind of work the flash is of no use.",
            expert="Streaming: 0 / 0 / 100. Runs of 16 or more blocks are filtered, prefetch does the work."), rows=True, hold=4),
        _step("The node has just restarted", "the next morning", 1, dict(
            novice="In the night the machine was restarted for an update. The table is swept clean, and the 20 that would have been on it weren't saved either. But the basket is still full. 60 of 100 are found there, and the wait is 2.12 milliseconds. Without the "
                   "basket every single one would be a walk, and the wait would be 5.",
            standard="After a restart the memory is empty, and what was in it isn't saved to the flash. The flash itself is still full. 60 of 100 reads are answered from it, and the wait is 2.12 ms. Without it all 100 would go to a disk, at 5.00 ms.",
            expert="Post-reboot: 0 / 60 / 40, 2.12 ms against 5.00 without L3."), restarted=True, hold=4),
    ])


def _answer(warmth: float | None, asked: tuple[int, bool], restarted: bool):
    asked_before, rows = asked
    parts = answered(warmth or 0, asked_before, rows=rows, restarted=restarted)
    wait = average_ms(parts)
    plain = average_ms(answered(0, restarted=restarted))
    if rows:
        said, tone = "Long rows come from the disks, with or without the basket, and a disk is good at them.", "warn"
    elif warmth is None:
        said, tone = f"Without a basket a read waits {wait:.2f} ms on average.", "warn"
    elif not parts[1]:
        said, tone = (f"The basket is {'empty' if not warmth else 'full of things that nobody asks for again'}, so a read waits {wait:.2f} ms, as without it.", "warn")
    else:
        said, tone = f"A read waits {wait:.2f} ms on average and not {plain:.2f}. The {parts[2]} from a disk make up {parts[2] * DISK_MS / READS:.2f} of that.", "second"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Fill the basket yourself",
    L(novice="Choose how full the basket is, what people ask for, and whether the machine has just restarted. Look at the number from a disk: whatever you do, it decides how long people wait.",
      standard="Choose how warm the flash is, what is read, and whether the node has just restarted. In every case the reads that still go to a disk make up most of the wait.",
      expert="L3 warmth, re-reference share and reboot state. The miss count sets the mean."),
    [("warmth", "The basket", [("none fitted", None), ("just switched on", 0), ("a quarter full", 0.25), ("half full", 0.5), ("full", 1)], 1),
     ("asked", "What people ask for", [("nearly always the same things", (76, False)), ("often the same things", (ASKED_BEFORE, False)), ("always something new", (0, False)), ("films, in long rows", (0, True))], 1),
     ("restarted", "The machine", [("has been running", False), ("has just restarted", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="From memory, or falling out of it",
    second="From the flash",
    warn="From a disk, the slow way",
    off="Empty, not fitted or turned away",
    ledger={"In memory": "on", "On the flash": "second", "On a disk": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
