"""One hundred laptops, five thieves, and a small part in the firmware that has to be woken first.

A laptop is three yes-or-no facts: has the part in the firmware been woken, is
the program on the disk, is it online. The ledger counts laptops, and nobody
types it.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CALL_MINUTES, LAPTOPS, ONLINE, STOLEN
from .leveling import L

ACT_PHASE = "regrow"
ACT_TITLE = "Steal five laptops, wipe them, and see which ones call home"
INTRO = L(
    novice="A program can tell a company where its stolen laptop is. But a program is a file on a disk, and the first thing a thief does is wipe the disk. This one can come back, because a small "
           "part of it sits where wiping doesn't reach. Watch it come back, and then watch a case where it doesn't.",
    standard="Dell laptops carry a small part of Absolute in the firmware. If the watching program disappears from the disk, that part puts it back. It only does so on a laptop where the program has "
             "been installed and has reached its server once.",
    expert="Absolute Persistence: firmware module restores the agent after reimage or drive swap, provided it was activated by a first call.")


class Laptop(NamedTuple):
    woken: bool      #: the part in the firmware has been activated
    program: bool    #: the watching program is on the disk
    online: bool


def first_start(p: Laptop) -> Laptop:
    """The program is installed and reaches its server, which wakes the part in the firmware."""
    return Laptop(True, True, True)


def wipe(p: Laptop) -> Laptop:
    """A new disk or a new Windows: the program is gone, and the firmware is as it was."""
    return p._replace(program=False)


def start(p: Laptop, online: bool) -> Laptop:
    """The next start. Only a woken part brings the program back, and only with a connection."""
    return Laptop(p.woken, p.program or (p.woken and online), online)


def fate(p: Laptop) -> str:
    if p.program and p.online:
        return "reporting"
    return "silent" if p.woken else "lost"


NEW = Laptop(False, False, False)


def count(stolen: int, online: int, woken: bool, started: bool = True) -> tuple[int, int, int]:
    """Laptops reporting, silent and lost after ``stolen`` were taken and wiped and ``online`` of the thieves went online."""
    before = first_start(NEW) if woken else NEW
    taken = [wipe(before) for _ in range(stolen)]
    if started:
        taken = [start(p, i < online) for i, p in enumerate(taken)]
    else:
        taken = [p._replace(online=False) for p in taken]
    fates = [fate(p) for p in [first_start(NEW)] * (LAPTOPS - stolen) + taken]
    return fates.count("reporting"), fates.count("silent"), fates.count("lost")


def book(reporting: int, silent: int, lost: int):
    return ledger("Where the company's laptops are", "laptops", [("Reporting", reporting), ("Silent, can still come back", silent), ("Lost to the owner", lost)], "Bought by the company", "arithmetic")


def _step(label: str, when: str, counts: tuple[int, int, int], prose: dict[str, str], *, program: tuple[str, str], windows: str, others: tuple[str, str], seed: bool, setting: str, console: str,
          console_tone: str = "second", lit: list[str], grows: bool = False, reports: bool = False, wakes: bool = False, sold: int = 0, hold: int = 3) -> dict:
    ok, silent, lost = counts
    said = f"{lost} lost" if lost else f"{silent} silent" if silent else "all report"
    looks = [look("program", program[0], tone=program[1]), look("windows", windows, tone="off" if windows == "wiped" else "second"), look("other-programs", others[0], tone=others[1]),
             look("seed", "awake" if seed else "asleep", tone="good" if seed else "off"), look("bios-setting", setting, tone="second"),
             look("server", "hears it" if reports else "nothing from this one", tone="second" if reports else "off"), look("console", console, tone=console_tone),
             look("fleet", said, tone="warn" if lost else "on" if silent else "good", cells=[("good", ok - sold), ("second", sold), ("on", silent), ("warn", lost)])]
    lines = []
    if wakes:
        lines += [line("program", "seed", tone="good", weight=0.5, label="wake up")]
    if grows:
        lines += [line("seed", "program", tone="good", weight=0.9, label="put it back")]
    if reports:
        lines += [line("program", "server", tone="good", weight=0.4), line("server", "console", tone="second", weight=0.4)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*counts),
                readouts=[readout("reporting", f"{ok} of {LAPTOPS}"), readout("the part in the firmware", "awake" if seed else "asleep")])


_ALL_WELL = count(0, 0, True)
_WIPED = count(STOLEN, 0, True, started=False)
_BACK = count(STOLEN, ONLINE, True)
_BOXED = count(STOLEN, ONLINE, False)


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A program is only a file", dict(
            novice="Look at the upper box. That is the disk of a laptop, and everything on it is a file: Windows, the programs, and one program that tells the company where the laptop is. "
                   "Whoever holds the laptop can wipe the disk, and then all of it is gone at once.",
            standard="Windows, the security programs and the program that reports the laptop's place are all files on the disk. A new disk or a fresh Windows removes every one of them.",
            expert="The agent, like any endpoint software, dies with the OS image."),
             when="before anything happens", lit=["disk", "program", "windows", "other-programs"]),
        step(L, SETUP, "Something below the disk", dict(
            novice="The lower box isn't on the disk. It is a chip on the main board with the software that starts the laptop, called the firmware. Dell puts a small piece of Absolute in there at the factory. "
                   "Think of it as a seed. When the laptop is new, the seed is there, but it is asleep.",
            standard="The firmware sits on the main board, so a new disk doesn't touch it. Dell ships its laptops with a small part of Absolute in it. The BIOS entry says \"enabled\", which only means "
                     "that the part may be woken. It is still asleep.",
            expert="Persistence module in BIOS, factory-enabled, not yet activated."),
             when="when the laptop is new", lit=["firmware", "seed", "bios-setting"],
             looks=[look("seed", "asleep", tone="off"), look("bios-setting", "enabled", tone="second")]),
        _step("Handed out, and heard from once", "Monday", _ALL_WELL, dict(
            novice="The company hands out 100 laptops. On each the program is installed and calls its server once over the internet. The server answers with a signed message, and that message wakes the seed. "
                   f"From now on every laptop calls in every {CALL_MINUTES} minutes. The green squares are the laptops that do.",
            standard="The program is installed on all 100 laptops and reaches its server. The server sends a signed packet, the firmware checks it, and the sleeping part is awake. The BIOS entry is now "
                     "greyed out and can't be changed at the laptop.",
            expert="100 agents installed, first call made, module activated by signed packet. BIOS entry locked."),
              program=("reports", "good"), windows="in use", others=("in use", "second"), seed=True, setting="locked", console="all 100", wakes=True, reports=True,
              lit=["program", "seed", "server", "fleet"]),
        _step("Five are stolen and wiped", "the next month", _WIPED, dict(
            novice="Five laptops are stolen from cars and trains. You are looking into one of them. The thief has wiped the disk and put a fresh Windows on it, so the watching program is gone. "
                   "The seed below hasn't noticed anything. In the field on the right, yellow stands for a laptop that is silent for now.",
            standard="Five laptops are stolen, and on each the disk is wiped and Windows is set up again. The program is gone from all five. The part in the firmware is untouched, and still awake.",
            expert="5 stolen and reimaged. Agent absent, module still active."),
              program=("gone", "off"), windows="fresh", others=("gone", "off"), seed=True, setting="locked", console="5 missing", console_tone="on",
              lit=["program", "windows", "seed", "fleet"]),
        _step("It grows back", "when the thief goes online", _BACK, dict(
            novice="Four of the five thieves connect to the internet. The laptop starts, the seed sees that the program is missing, and it puts it back. The program calls the server, and the company sees "
                   "where the laptop is. If its plan includes that, it can lock the laptop or wipe its files. The fifth laptop has never been online, so nobody knows where it is.",
            standard="Four of the five go online. At the next start the part in the firmware finds the program missing and has it installed again, and it reports. The owner can see the laptop, and with the "
                     "right plan lock it or delete its data. The fifth stays offline and stays silent.",
            expert="4 of 5 online: agent self-heals, calls in, freeze and delete available (Control, Resilience). 1 dark."),
              program=("back", "good"), windows="fresh", others=("gone", "off"), seed=True, setting="locked", console="4 found", grows=True, reports=True,
              lit=["seed", "program", "server", "console", "fleet"], hold=4),
        _step("Stolen while still in the box", "another company, the same month", _BOXED, dict(
            novice="A second company has 100 of the same laptops. Five are stolen from the storeroom, still in their boxes. Nobody had ever switched them on, so no program was ever installed and no server "
                   "ever woke the seed. The thieves go online just as before, and nothing happens. The setting says \"enabled\" the whole time. Orange stands for laptops the owner won't hear from again.",
            standard="The same theft, but these five had never been started. The BIOS says \"enabled\", and the part is still asleep, because the program was never installed and never reached its server. "
                     "The thieves are online, and nothing grows back.",
            expert="Stolen boxed: module enabled, never activated. No self-heal, 5 lost."),
              program=("none", "off"), windows="fresh", others=("none", "off"), seed=False, setting="enabled", console="5 lost", console_tone="warn",
              lit=["seed", "bios-setting", "fleet"], hold=5),
        _step("Started once before the shelf", "the second company, from then on", _BACK, dict(
            novice="The second company changes one habit. Every new laptop is switched on once, gets the program and goes online, before it is put on the shelf. It costs a few minutes for each. The next "
                   "five that are stolen from the storeroom behave like those of the first company: four report, and one stays silent.",
            standard="From now on every new laptop gets the program and one connection before it goes into storage. The next five that are stolen behave like the first company's: four report and one is "
                     "silent. Dell can install the program at the factory. Ask whether that includes the first call.",
            expert="Pre-stage: install and first call before storage. Next 5 stolen: 4 back, 1 dark. Confirm whether factory install activates."),
              program=("back", "good"), windows="fresh", others=("gone", "off"), seed=True, setting="locked", console="4 found", grows=True, reports=True,
              lit=["seed", "program", "server", "fleet"]),
        _step("One is sold and not let go", "three years later", _BACK, dict(
            novice="This is the price. The company sells an old laptop and forgets to release it. The buyer wipes it, as any careful buyer would, and the program comes back all the same. The count on the "
                   "right hasn't changed, and that is the trouble: one of the laptops that report, the blue square, now belongs to somebody else, who can be watched and locked out by strangers. Only the old owner can end it.",
            standard="An old laptop is sold without being released in Absolute's console. The buyer wipes it, and the program returns and reports to the seller. The numbers look the same as before, though the blue square isn't the company's any more. The buyer "
                     "can't switch it off at the laptop, because the entry in the BIOS is locked. Only the seller can remove the device.",
            expert="Sold without unenrolling: persists for the buyer, reports to the seller. BIOS locked. Unenroll before disposal."),
              program=("back", "warn"), windows="new owner's", others=("new owner's", "second"), seed=True, setting="locked", sold=1, console="1 isn't theirs", console_tone="warn", grows=True, reports=True,
              lit=["program", "bios-setting", "console"], hold=4),
    ])


def _answer(woken: bool, stolen: int, share: float):
    online = round(stolen * share)
    ok, silent, lost = counts = count(stolen, online, woken)
    if lost:
        said, tone = f"None of the {stolen} comes back, whether the thieves go online or not. The part in the firmware was never woken.", "warn"
    elif silent == 0:
        said, tone = f"All {stolen} stolen laptops report again, although every one of them was wiped.", "good"
    elif online == 0:
        said, tone = f"All {stolen} stolen laptops are silent. Each will report as soon as somebody takes it online.", "on"
    else:
        said, tone = f"{online} of the {stolen} stolen laptops report again. The other {silent} {'is' if silent == 1 else 'are'} silent until somebody takes {'it' if silent == 1 else 'them'} online.", "on"
    return book(*counts), said, tone


WHAT_IF = what_if(
    "Steal some yourself",
    L(novice="Every stolen laptop here has its disk wiped. Choose how many are taken and how many thieves go online. Then change the first choice and see which of the three really matters.",
      standard="All stolen laptops are wiped. Change how many are taken, how many go online, and whether they had ever been started with the program. Only the last one can turn a silent laptop into a lost one.",
      expert="Vary activation, thefts and share online. Activation is the gate."),
    [("woken", "Before the theft, the laptops were", [("installed and online once", True), ("still in their boxes", False)], 1),
     ("stolen", "Laptops stolen", [(str(n), n) for n in (2, 5, 10, 20)], 1),
     ("share", "Thieves who go online", [("none", 0.0), ("half", 0.5), ("four in five", 0.8), ("all", 1.0)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Silent for now",
    second="In use, sold, or what the owner sees",
    good="Reporting, or awake",
    warn="Lost, or reporting to the wrong owner",
    ledger={"Reporting": "good", "Silent, can still come back": "on", "Lost to the owner": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
