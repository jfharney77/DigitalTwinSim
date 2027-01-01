"""Forty programs move to a laptop with an Arm processor: which run, which are translated, which cannot run.

The ledger sorts the same forty programs into three piles. A program leaves the
last pile only when its maker ships a driver for Arm; nothing on the laptop can
move it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ARM_NOW, BLOCKS_AGAIN, BLOCKS_FIRST, DRIVERS_FIXED, NEED_DRIVER, PORTED, PROGRAMS
from .leveling import L

ACT_PHASE = "move"
ACT_TITLE = "Move forty programs to a laptop with another kind of processor"
INTRO = L(
    novice="A program is a list of orders for a processor, and there are two common kinds of processor that do not understand each other's orders. This laptop has the kind that most "
           "Windows programs were not written for. Windows gets round it by translating as it goes. That works for ordinary programs, and there is one kind of software for which it can't.",
    standard="The Latitude 7455 has an Arm processor, and most Windows programs were built for Intel and AMD ones. Windows translates them while they run. It cannot do that for a driver. "
             "Follow one company's 40 programs through the move.",
    expert="Windows on Arm: native, emulated through Prism, and blocked on kernel-mode drivers. One estate of 40 applications.")


def sort_programs(arm: int, need_driver: int, processor: str = "arm") -> tuple[int, int, int]:
    """Programs built for the processor, translated, and unable to run. ``need_driver`` have no Arm driver."""
    if processor == "intel":
        return PROGRAMS, 0, 0
    return arm, PROGRAMS - arm - need_driver, need_driver


def after_a_year(arm: int, translated: int, stuck: int) -> tuple[int, int, int]:
    """Makers ship ``PORTED`` Arm programs and ``DRIVERS_FIXED`` Arm drivers. Nothing goes from stuck to translated."""
    return arm + PORTED + DRIVERS_FIXED, translated - PORTED, stuck - DRIVERS_FIXED


def book(native: int, translated: int, stuck: int):
    return ledger("Where the 40 programs stand", "programs",
                  [("Built for this processor", native), ("Translated as they run", translated), ("Can't run until the maker ships a driver", stuck)],
                  "Programs the company uses", "illustrative")


def piles(native: int, translated: int, stuck: int):
    return [look("native", f"{native} programs", tone="good", cells=[("good", native)]),
            look("foreign", f"{translated} programs", tone="second", cells=[("second", translated)]),
            look("needs-driver", str(stuck), tone="warn" if stuck else "off", cells=[("warn", stuck)])]


def _step(label: str, when: str, state: tuple[int, int, int], prose: dict[str, str], lit: list[str], looks: list, lines: list, blocks: int | None = None, hold: int = 3) -> dict:
    said = [readout("can be used today", f"{state[0] + state[1]} of {PROGRAMS}")]
    if blocks is not None:
        said.append(readout("blocks translated on this start", f"{blocks:,}"))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["native", "foreign", "needs-driver", *lit], looks=[*piles(*state), *looks], lines=lines, readouts=said,
                hold=hold, book=book(*state))


def simulate() -> list[IdeaState]:
    sorted_now = sort_programs(ARM_NOW, NEED_DRIVER)
    later = after_a_year(*sorted_now)
    return number([
        step(L, SETUP, "A laptop with an Arm processor", dict(
            novice="On the left is the laptop with its bottom off. Dell sells it for office work. The unusual part is the processor. It is an Arm one, the kind found in phones, and not one "
                   "from Intel or AMD.",
            standard="The laptop from below. Its processor is a Snapdragon X Elite with 12 cores, an Arm design. Memory is fixed to the same board, and the battery holds 54 Wh.",
            expert="X1E-80-100, 12 cores, 32 GB LPDDR5X on board, 54 Wh."),
             when="out of the box", lit=["processor", "memory", "ssd", "battery", "fan", "heat-sink", "mobile-card"],
             looks=[look("processor", "12 cores"), look("memory", "32 GB", tone="second"), look("battery", "54 Wh", tone="second")]),
        step(L, SETUP, "Software in layers", dict(
            novice="On the right is the software, drawn in layers. Programs are at the top. Windows is under them and runs on the processor. Some programs also put a small piece of their own "
                   "inside Windows, called a driver, usually to talk to a device or to the network.",
            standard="On the right are the software layers. Programs stand on top of Windows, and Windows here is the ARM64 build. A driver is different: it runs inside Windows itself, with "
                     "nothing between it and the machine.",
            expert="User mode above, ARM64 Windows below, drivers in kernel mode."),
             when="switched on", lit=["windows", "windows-core", "driver", "processor"],
             looks=[look("windows-core", "ARM64 build", tone="good"), look("driver", "inside", tone="second"), look("processor", "Arm")],
             lines=[line("windows-core", "processor", tone="good", weight=0.6)]),
        _step("Forty programs, three piles", "a month before the move", sorted_now, dict(
            novice="The company sorts its 40 programs. Twenty-two have a version made for this kind of processor. Sixteen were made for the other kind and have to be translated. Two bring a driver "
                   "that was made for the other kind. They look like a small rest at this point.",
            standard="The company sorts its 40 programs before anyone gets a new laptop: 22 have an Arm version, 16 exist only for Intel and AMD, and 2 bring a driver of their own that has no Arm "
                     "version.",
            expert="40 applications: 22 ARM64, 16 x64 only, 2 with x64 kernel drivers."),
              ["windows-core"], [look("windows-core", "ARM64 build", tone="good")],
              [line("native", "windows-core", tone="good", weight=ARM_NOW / PROGRAMS)]),
        _step("Translated at the first start", "Monday, 09:00", sorted_now, dict(
            novice="Someone opens one of the sixteen, an old accounting program. Windows reads its orders a piece at a time, turns each piece into orders this processor understands, and carries them out. "
                   "It also keeps every translated piece. The first start is slow, and it works.",
            standard="An accounting program built for Intel starts for the first time. The translator turns its instructions into Arm ones block by block as they are reached, and a service stores the "
                     "finished blocks. It runs, more slowly than one built for Arm would.",
            expert="First launch of an x64 application: JIT per block, results cached per module."),
              ["translator", "block-store", "windows-core", "processor"],
              [look("translator", f"{BLOCKS_FIRST:,} blocks"), look("block-store", "filling", tone="second", fill=0.95), look("windows-core", "running it", tone="good"), look("processor", "Arm")],
              [line("foreign", "translator", tone="second", weight=0.6), line("translator", "block-store", tone="on", weight=0.5), line("translator", "windows-core", tone="on", weight=0.6),
               line("windows-core", "processor", tone="good", weight=0.6)], blocks=BLOCKS_FIRST),
        _step("The second start is quicker", "Tuesday, 09:00", sorted_now, dict(
            novice="The next day the same program opens faster. Most of its pieces were kept yesterday and only a few new ones have to be translated. The three piles are the same as before.",
            standard="On the second start most blocks come from the store and few are translated. The program is still counted as translated: its maker has changed nothing.",
            expert="Second launch: mostly cache hits. Still emulated."),
              ["translator", "block-store", "windows-core", "processor"],
              [look("translator", f"{BLOCKS_AGAIN} blocks"), look("block-store", "used again", tone="good", fill=0.95), look("windows-core", "running it", tone="good"), look("processor", "Arm")],
              [line("foreign", "translator", tone="second", weight=0.1), line("block-store", "windows-core", tone="good", weight=0.7), line("translator", "windows-core", tone="on", weight=0.1),
               line("windows-core", "processor", tone="good", weight=0.6)], blocks=BLOCKS_AGAIN),
        _step("A driver cannot be translated", "Wednesday, 09:00", sorted_now, dict(
            novice="Now the program that connects staff to the office network from home, called a VPN. It tries to put its driver inside Windows, and Windows refuses. The translator stands above "
                   "Windows and a driver goes inside it, so the translator never gets to see it. No setting on the laptop changes this. Only the maker can, by making a new driver.",
            standard="The VPN client installs a driver built for Intel, and stops. Translation works only for programs above Windows. A driver runs inside it and has to be built for Arm, so no setting on "
                     "this laptop helps. The pile with two programs in it decides when the company can move.",
            expert="x64 kernel driver on ARM64 Windows: cannot load. Emulation is user mode only. Blocked on the vendor."),
              ["driver", "translator", "windows"],
              [look("driver", "refused", tone="warn"), look("translator", "can't help", tone="off")],
              [line("needs-driver", "driver", tone="warn", weight=0.7, moving=False)], hold=5),
        _step("A year on, thanks to other people", "a year later", later, dict(
            novice="A year later things are better. Four makers brought out a version for this processor, and the maker of the VPN brought out a new driver. Twelve programs are still translated and one still "
                   "can't run. All of the improvement was done by other companies. On an Intel laptop all forty would have run on the first day, so there has to be another reason to choose this one.",
            standard="Four makers shipped Arm versions and the VPN's maker shipped an Arm driver: 27, 12 and 1. Every one of those changes came from somebody else's release. The same 40 on an Intel laptop are "
                     "40, 0 and 0 on day one, so the move has to be worth it for another reason.",
            expert="27 / 12 / 1 after vendor releases. x64 baseline: 40 / 0 / 0 on day one."),
              ["translator", "windows-core", "driver", "processor"],
              [look("translator", "for 12"), look("windows-core", "ARM64 build", tone="good"), look("driver", "1 fixed", tone="good"), look("processor", "Arm")],
              [line("native", "windows-core", tone="good", weight=later[0] / PROGRAMS), line("foreign", "translator", tone="second", weight=later[1] / PROGRAMS),
               line("translator", "windows-core", tone="on", weight=later[1] / PROGRAMS), line("windows-core", "processor", tone="good", weight=0.6)], hold=4),
    ])


def _answer(arm: int, need_driver: int, processor: str):
    native, translated, stuck = sort_programs(arm, need_driver, processor)
    if processor == "intel":
        said, tone = f"All {PROGRAMS} run on the first day with nothing translated, because the drivers were built for this processor.", "second"
    elif stuck:
        who = "1 program can't run" if stuck == 1 else f"{stuck} programs can't run"
        said, tone = f"{who}, and the move waits for {'its maker' if stuck == 1 else 'their makers'}. {translated} more run translated.", "warn"
    else:
        said, tone = f"All {PROGRAMS} run on the first day, {translated} of them translated and slower than they could be.", "good"
    return book(native, translated, stuck), said, tone


WHAT_IF = what_if(
    "Sort your own forty",
    L(novice="Choose how many of the 40 have a version for Arm and how many need a driver that has none. Then put the same 40 on an Intel laptop and compare.",
      standard="Set how many programs have an Arm version and how many bring a driver that has none. One driver is enough to hold up the move, however long the first pile is.",
      expert="Native count, blocked drivers and the x64 baseline."),
    [("arm", "Programs with an Arm version", [(str(n), n) for n in (5, 10, 16, 22, 28, 35)], 3),
     ("drivers", "Programs with a driver and no Arm version of it", [(str(n), n) for n in (0, 1, 2, 3, 5)], 2),
     ("processor", "The laptop's processor", [("Arm, as here", "arm"), ("Intel", "intel")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The processor and the translator",
    second="Built for Intel, translated here",
    good="Built for Arm, or ready to run",
    warn="Needs a driver that isn't there",
    ledger={"Built for this processor": "good", "Translated as they run": "second", "Can't run until the maker ships a driver": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
