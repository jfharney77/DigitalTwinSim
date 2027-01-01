"""200 laptops, one new BIOS and two ways to deliver it: who starts as usual and who stops at a 48-digit number.

The chip hands over the key to the disk only if the laptop is as it was. A new
BIOS is a change. Whether the lock was told beforehand decides the morning.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DIGITS, KEPT, LAPTOPS, MINUTES_A_CALL
from .leveling import L

ACT_PHASE = "two-postmen"
ACT_TITLE = "Deliver one new BIOS in two ways, and look at the morning after"
INTRO = L(
    novice="The disk of a laptop is locked, and a small chip opens it every morning without a word, as long as nothing in the laptop has changed. A new BIOS, the program that starts the machine, is a change. If somebody tells the lock beforehand, "
           "nobody notices anything. If nobody does, the screen is blue and wants a number with 48 digits.",
    standard="BitLocker locks the disk, and the TPM chip releases the key while the laptop is in the state it knows. A BIOS update changes that state. Dell's own tools suspend the lock first. An update that comes without that ends at the recovery "
             "screen.",
    expert="BIOS updates alter the PCRs that seal the BitLocker key. Suspended first: silent. Not suspended: recovery key.")

MORNING, CALLED, REINSTALLED = range(3)


def fate(told: bool, kept: int, stage: int, locked: bool = True, laptops: int = LAPTOPS) -> tuple[int, int, int]:
    """Laptops working as before, asking for the number, and working again but emptied."""
    if told or not locked:
        return laptops, 0, 0
    if stage == MORNING:
        return 0, laptops, 0
    known = min(kept, laptops)
    return (known, laptops - known, 0) if stage == CALLED else (known, 0, laptops - known)


def book(parts: tuple[int, int, int]):
    return ledger("The 200 laptops", "laptops", [("Working as before", parts[0]), ("Asking for the number", parts[1]), ("Working again, and empty", parts[2])], "All laptops", "arithmetic")


#: What a messenger reads while it does nothing.
IDLE = ("waits", "not used", "has gone again")


def _step(label: str, when: str, parts: tuple[int, int, int], prose: dict[str, str], *, tool: str, update: str, bios: str, chip: str, disk: str, screen: str, desk: str, lines, tone: str, lit: list[str],
          hold: int = 3, kept_shown: bool = False) -> dict:
    working, asking, emptied = parts
    fresh = bios == "new: 1.2.0"
    looks = [
        look("dell-tool", tool, tone="off" if tool in IDLE else "on"), look("windows-update", update, tone="off" if update in IDLE else "on"),
        look("bios", bios, tone="on" if fresh else "good"), look("chip", chip, tone="on" if chip == "looks away once" else tone), look("disk", disk, tone=tone), look("screen", screen, tone=tone),
        look("fleet", f"{asking} ask for the number" if asking else f"{emptied} are empty" if emptied else "all start as usual", tone="warn" if asking else "second" if emptied else "good",
             cells=[("good", working), ("warn", asking), ("second", emptied)]),
        look("numbers", f"{KEPT} found, {LAPTOPS - KEPT} missing" if kept_shown else "nobody has asked", tone="good" if kept_shown else "off", cells=[("good", KEPT), ("off", LAPTOPS - KEPT)] if kept_shown else []),
        look("help-desk", desk, tone="warn" if asking else "off"),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["bios", "chip", "disk", "screen", "fleet", *lit], looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("laptops that ask", str(asking)), readout("digits to read out", f"{asking * DIGITS:,}")])


def simulate() -> list[IdeaState]:
    opening = [line("chip", "disk", tone="good"), line("disk", "screen", tone="good")]
    hours = round(KEPT * MINUTES_A_CALL / 60)
    return number([
        step(L, SETUP, "The chip opens the disk every morning", dict(
            novice="This is the inside of one laptop. Everything on its disk is locked, so that a thief gets nothing. The key is in a small chip. Each morning the chip compares the laptop with how it was the day before. If nothing is different it hands over "
                   "the key, and Windows starts. The owner never notices.",
            standard="Inside one laptop: the disk is encrypted with BitLocker, and the key is sealed in the TPM chip. At each start the chip checks whether the machine is in the state it knows. If it is, the disk opens, and nobody notices.",
            expert="TPM unseals the volume key while the measured state matches."),
             when="every morning", lit=["chip", "disk", "screen", "bios"], looks=[look("bios", "as yesterday", tone="good"), look("chip", "opens", tone="good"), look("disk", "opened", tone="good"), look("screen", "Windows", tone="good")], lines=opening),
        step(L, SETUP, "For emergencies there is a number", dict(
            novice="If the chip doesn't agree, there is a second way in: a number with 48 digits, a different one for each laptop. It was made when the lock was set up. It may be in somebody's Microsoft account, with the company, or on a slip of paper in a drawer. "
                   "Many people have never heard of it.",
            standard="If the chip refuses, a recovery key of 48 digits opens the disk. Every laptop has its own. It can be in a Microsoft account, in the company's account, on a printout or on a USB stick, if anybody kept it.",
            expert="48-digit recovery key per volume: MSA, work account, print, USB."),
             when="on the day it was bought", lit=["numbers", "fleet"]),
        _step("The evening before", "Monday, 18:00", fate(True, KEPT, MORNING), dict(
            novice="A company has 200 laptops of one kind, one square for each. All of them started as usual this morning. Tonight a new BIOS is due. That is the small program that wakes the machine before Windows. Two messengers can bring it, and it is the same file.",
            standard="200 laptops of one model, and all of them work. A new BIOS is due tonight. It can come through Dell's own tool or through Windows Update, and it is the same file.",
            expert="200 units, sealed and healthy. BIOS 1.2.0 pending, two channels."),
              tool="waits", update="waits", bios="as yesterday", chip="opens", disk="opened", screen="Windows", desk="quiet", lines=opening, tone="good", lit=["dell-tool", "windows-update"]),
        _step("Dell's tool tells the lock first", "Tuesday morning, one way", fate(True, KEPT, MORNING), dict(
            novice="Dell's tool does one thing before it delivers: it tells the lock to look away for one night. Then it puts in the new BIOS, and the laptop restarts. The chip takes the new state for the normal one, and the lock is back. In the morning "
                   "200 people open their laptops and notice nothing. The price is small: until the restart the disk would have opened for anybody.",
            standard="Dell's tool suspends BitLocker, installs the new BIOS and lets the laptop restart. After that the chip knows the new state, and the lock works again. All 200 start as usual. Until the restart the disk opens without the chip's "
                     "consent, which is the small price of this way.",
            expert="Suspend, flash, reboot, reseal. No recovery prompts. Brief window without TPM protection."),
              tool="tells the lock, then delivers", update="not used", bios="new: 1.2.0", chip="looks away once", disk="opened", screen="Windows", desk="quiet",
              lines=[line("dell-tool", "bios"), line("dell-tool", "chip"), *opening], tone="good", lit=["dell-tool"]),
        _step("The same file, and nobody told the lock", "Tuesday morning, the other way", fate(False, KEPT, MORNING), dict(
            novice="Now the same evening once more, with the other messenger. Windows Update brings the same file and says nothing to the lock. In the morning the chip compares, and something is different. It can't know that it was only a repair, so it keeps "
                   "the key. 200 screens are blue and ask for 48 digits. Nothing is broken. The file is good, the disk is whole, and the lock does exactly what it was bought for.",
            standard="The same BIOS comes through Windows Update, which doesn't suspend BitLocker for it. At the next start the chip finds a changed machine and keeps the key. In the worst case, drawn here, all 200 laptops stop at the recovery screen. The "
                     "update is good, the disk is whole, and the lock works as intended.",
            expert="Same binary, BitLocker not suspended: state mismatch, TPM withholds the key, 200 recovery prompts in the worst case."),
              tool="not used", update="delivers, says nothing", bios="new: 1.2.0", chip="keeps the key", disk="shut", screen="48 digits?", desk=f"{LAPTOPS} calls",
              lines=[line("windows-update", "bios"), line("chip", "disk", tone="warn", moving=False)], tone="warn", lit=["windows-update", "help-desk"], hold=5),
        _step("185 numbers are found", "Tuesday and the days after", fate(False, KEPT, CALLED), dict(
            novice=f"The telephone rings all day. For 185 laptops the number is in a list, and somebody reads it out, six digits at a time. At ten minutes a call that takes almost {hours} hours. The number alone isn't enough: the laptop would ask again tomorrow. "
                   "So the lock is paused and switched on again each time, and then the chip knows the new state. For 15 laptops nobody has a number.",
            standard=f"For 185 laptops somebody finds the key and reads it out. At ten minutes a call that is almost {hours} hours. Each lock also has to be suspended and resumed once, or the laptop asks again at every start. For the other 15 nobody kept a key.",
            expert=f"185 keys retrieved, {hours} h of calls, suspend and resume to reseal. 15 without escrow."),
              tool="not used", update="has gone again", bios="new: 1.2.0", chip="knows it again", disk="opened", screen="Windows", desk=f"{hours} hours on the phone",
              lines=[line("numbers", "help-desk", tone="good"), *opening], tone="good", lit=["numbers", "help-desk"], kept_shown=True, hold=4),
        _step("Fifteen begin again, empty", "at the end of the week", fate(False, KEPT, REINSTALLED), dict(
            novice="There is no third way in. That is what the lock is for, and it would stop a thief in the same way. So the 15 laptops get a fresh Windows. They work again, and everything that was only on them is gone. It was decided long ago, on the day when nobody "
                   "asked where the numbers were.",
            standard="Without the key the disk stays shut for its owner as it would for a thief. The 15 laptops get a new Windows, and what was stored only on them is lost. That was settled on the day when nobody asked where the keys were kept.",
            expert="No key, no data: 15 reinstalls. The failure was in key escrow."),
              tool="not used", update="has gone again", bios="new: 1.2.0", chip="knows it again", disk="opened", screen="Windows", desk="quiet", lines=opening, tone="good", lit=["numbers"], kept_shown=True, hold=4),
    ])


def _answer(way: str, kept: int, stage: int):
    told, locked = way == "told", way != "no lock"
    working, asking, emptied = parts = fate(told, kept, stage, locked)
    if not locked:
        said, tone = "All 200 start as usual, because there is no lock to ask. Whoever steals one of them can read everything on it.", "off"
    elif told:
        said, tone = "All 200 start as usual, and nobody has to know where the numbers are.", "good"
    elif asking:
        said, tone = (f"All 200 ask for the number. {kept} of them can be helped." if stage == MORNING else
                      f"{asking} still ask, and nobody has their number. {'The others took' if kept else 'No calls helped:'} {f'{kept * MINUTES_A_CALL / 60:,.0f} hours on the telephone' if kept else 'there is no list'}."), "warn"
    elif emptied:
        said, tone = f"{emptied} laptops work again, and everything that was only on them is gone.", "second"
    else:
        said, tone = f"All 200 work as before, after {kept * MINUTES_A_CALL / 60:,.0f} hours on the telephone. Every number had been kept.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Deliver it your way",
    L(novice="Choose who brings the new BIOS, how many of the 48-digit numbers somebody kept, and when you look. Look for what makes the numbers unimportant, and for what makes them everything.",
      standard="Choose the way, the number of keys that were kept and the moment. If the lock is told first, the keys don't matter. If it isn't, they decide how the week ends.",
      expert="Channel, escrow coverage, point in time. Escrow matters only without the suspend."),
    [("way", "Who brings it", [("Dell's tool, which tells the lock", "told"), ("Windows Update, lock not told", "untold"), ("Windows Update, with no lock at all", "no lock")], 1),
     ("kept", "Numbers that were kept", [(f"{n} of {LAPTOPS}", n) for n in (0, 100, KEPT, LAPTOPS)], 2),
     ("stage", "When you look", [("The next morning", MORNING), ("After all the calls", CALLED), ("At the end of the week", REINSTALLED)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The new BIOS, and whoever brings it",
    second="Installed anew, old files gone",
    good="Starts as usual, or a number that was kept",
    warn="Stopped, and asking for the number",
    off="Waiting, quiet, or a number nobody has",
    ledger={"Working as before": "good", "Asking for the number": "warn", "Working again, and empty": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
