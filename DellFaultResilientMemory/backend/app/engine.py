"""512 GB of memory, an eighth of it kept twice, and a spot that breaks: who falls?

The ledger splits the memory into ordinary memory, the part that is kept twice
and the copy. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import MACHINE_GB, MACHINES, MODULE_GB, MODULES, MODULES_ALLOWED, PROCESSORS, SHARE
from .leveling import L

ACT_PHASE = "footing"
ACT_TITLE = "Break the same spot twice, once without the copy and once with it"
INTRO = L(
    novice="One big computer, a server, can pretend to be forty smaller ones. A single program underneath makes that possible. If a tiny spot of memory breaks under that program, all forty go down at "
           "once. This setting keeps the program's own piece of memory twice. Watch the same spot break with it and without it, and then watch a spot break somewhere else.",
    standard="Fault Resilient Memory keeps a small part of a server's memory twice and lets the hypervisor live there, the program that all virtual machines stand on. It protects the house and not the guests.",
    expert="FRM: partial mirroring for the hypervisor, 12.5% or 25% overhead. Guest pages stay unmirrored.")

#: One square on the map.
SQUARE_GB = 8
UNDER, GUEST = "under the hypervisor", "in one machine"


def installed(modules: int = MODULES) -> int:
    return PROCESSORS * modules * MODULE_GB


def allowed(modules: int) -> bool:
    return modules in MODULES_ALLOWED


def split(total: int, share: float) -> tuple[int, int, int]:
    """Ordinary memory, the part kept twice, and its copy, in GB."""
    copy = round(total * share)
    return total - 2 * copy, copy, copy


def still_running(share: float, where: str) -> int:
    """Machines that run on after a spot breaks, at best."""
    if where == GUEST:
        return MACHINES - 1
    return MACHINES if share else 0


def book(total: int, share: float):
    ordinary, twice, copy = split(total, share)
    return ledger("What the memory is used for", "GB", [("Ordinary memory", ordinary), ("Kept twice, for the hypervisor", twice), ("The copy", copy)], "All the memory in the server", "arithmetic")


def _memory(share: float, broken: str = "") -> list[tuple[str, int]]:
    ordinary, twice, copy = (gb // SQUARE_GB for gb in split(installed(), share))
    if not share:
        return [("warn", 1), ("good", ordinary - 1)] if broken else [("good", ordinary)]
    first = [("warn", 1), ("on", twice - 1)] if broken == UNDER else [("on", twice)]
    last = [("good", 20), ("warn", 1), ("good", ordinary - 21)] if broken == GUEST else [("good", ordinary)]
    return [*first, ("second", copy), *last]


def _step(label: str, when: str, share: float, broken: str, prose: dict[str, str], *, hold: int = 3) -> dict:
    ordinary, twice, copy = split(installed(), share)
    up = still_running(share, broken) if broken else MACHINES
    saved = broken == UNDER and up > 0
    rooms = [("good", up)] if up == MACHINES else [("off", MACHINES)] if not up else [("good", 23), ("warn", 1), ("good", up - 23)]
    looks = [
        look("machines", f"{up} at best" if broken == GUEST else f"{up} running" if up else "all stopped", tone="good" if up == MACHINES else "warn", cells=rooms),
        look("hypervisor", "runs on the copy" if saved else "runs" if up else "stopped", tone="on" if up else "warn"),
        look("footing", "a spot breaks" if broken == UNDER else f"{twice} GB, kept twice" if share else "kept once", tone="warn" if broken == UNDER else "on"),
        look("copy", "steps in" if saved else f"{copy} GB" if share else "none", tone="second" if share else "off"),
        look("memory", f"{installed()} GB", tone="good" if up == MACHINES and not broken else "warn", cells=_memory(share, broken)),
        look("setting", "on" if share else "off", tone="on" if share else "off"),
        look("usable", f"{ordinary + twice} GB", tone="good", fill=(ordinary + twice) / installed()),
    ]
    lines = []
    if up:
        lines.append(line("hypervisor", "machines", tone="good", weight=0.5))
        lines.append(line("copy", "hypervisor", tone="second", weight=0.6) if saved else line("footing", "hypervisor", tone="on", weight=0.5))
    if share and not broken:
        lines.append(line("footing", "copy", tone="second", weight=0.3))
    lit = ["machines", "hypervisor", "memory", *(["footing"] if broken != GUEST else []), *(["copy", "setting"] if share and broken != GUEST else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(installed(), share),
                readouts=[readout("machines still running", f"{up} at best" if broken == GUEST else str(up)), readout("memory that can be used", f"{ordinary + twice} of {installed()} GB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Forty machines on one program", dict(
            novice="One server runs forty virtual machines. Each behaves like a computer of its own, and each belongs to somebody. Under them runs one small program, the hypervisor, which shares out the "
                   "server and keeps them apart. Think of a house with forty rooms on one foundation.",
            standard="Forty virtual machines run on one server, and one small program, the hypervisor, carries them all. It is the foundation of a house with forty rooms.",
            expert="40 VMs, one hypervisor: one shared failure domain."),
             when="any day", lit=["machines", "hypervisor"], looks=[look("machines", "forty", tone="good", cells=[("good", MACHINES)]), look("hypervisor", "carries them all")],
             lines=[line("hypervisor", "machines", tone="good", weight=0.5)]),
        step(L, SETUP, "Now and then a spot of memory breaks", dict(
            novice="Everything that runs has to lie in the server's memory. Small mistakes in it are put right without anybody noticing. Now and then a spot breaks so badly that it can't be read any more. What "
                   "matters then is who was using it.",
            standard="Memory corrects small errors by itself. Now and then one can't be corrected, and whatever stood in that spot is lost. The damage depends on what it was.",
            expert="ECC handles correctable errors. An uncorrectable one costs whoever owns the page."),
             when="once in a while", lit=["memory"], looks=[look("memory", "a bad spot", tone="warn", cells=[("good", 27), ("warn", 1), ("good", 36)])]),
        _step("The setting is off, and all is well", "Monday", 0, "", dict(
            novice="This is how a server comes out of the box. All 512 gigabytes can be used, and everything is there once. The forty machines run, and nobody thinks about the foundation.",
            standard="As delivered, the setting is off. All 512 GB can be used, and the hypervisor's memory exists once, like everything else.",
            expert="FRM off: 512 GB usable, no redundancy.")),
        _step("A spot breaks under the hypervisor", "Tuesday, 11:20", 0, UNDER, dict(
            novice="One spot out of 512 gigabytes can't be read, and it was one that the program underneath needed. The program stops. All forty rooms go dark at the same moment, although nothing was wrong "
                   "with any of them.",
            standard="An error that can't be corrected hits the hypervisor's own memory. It stops, and all forty machines stop with it. None of them had a fault.",
            expert="Uncorrectable error in the hypervisor's memory: host down, 40 of 40 VMs lost."), hold=4),
        _step("The setting is turned on", "Tuesday night", SHARE, "", dict(
            novice="The bad module has been changed, and the setting is turned on while the server starts. From now on 64 gigabytes, in yellow, are kept a second time, in blue. The hypervisor moves into the yellow part. "
                   "Everything written there is written twice.",
            standard="After the repair the setting is turned on in the BIOS, the server's own start-up menu, with 12.5%. That sets 64 GB aside as a copy of another 64, and the hypervisor lives in those. The other 384 GB are "
                     "as they were.",
            expert="FRM on at 12.5%: 64 GB zone, 64 GB mirror, 384 GB unmirrored. Reboot needed.")),
        _step("The same spot breaks again", "a month later", SHARE, UNDER, dict(
            novice="The same thing happens in the same place. This time the program reads the blue copy and goes on. All forty rooms stay lit, and the only trace is a line in the server's log, asking for a new module.",
            standard="The same fault in the same place. The memory answers from the copy, the hypervisor carries on, and all forty machines run. What remains is an entry in the log and a module to change.",
            expert="Same UE, now inside the mirrored zone: served from the mirror, 40 of 40 up."), hold=4),
        _step("A spot breaks in one of the rooms", "another day", SHARE, GUEST, dict(
            novice="Now a spot breaks in the memory of one of the forty machines. Nothing there is kept twice. That machine is lost, and somebody has to start it again. If the fault is caught in time, the other 39 "
                   "never notice. If it isn't, it can take the whole house with it after all.",
            standard="A spot breaks in the ordinary memory of one machine, and for that there is no copy. At best the hypervisor shuts down this one and the other 39 run on. At worst the whole server stops, as it did in "
                     "a test by Lenovo.",
            expert="UE in guest memory: unmirrored. Best case the VM is killed; worst case the host goes down."), hold=5),
        _step("Put right, and what it costs", "every day after", SHARE, "", dict(
            novice="The module is changed, and all forty run again. The copy stays, and so does its price: 64 of the 512 gigabytes were paid for and can't be used, day after day, for a fault that may never "
                   "come. Keeping everything twice would protect the guests as well, and cost 256.",
            standard="All forty are back. The price is the same every day: 448 of 512 GB can be used, and VMware asks for one of its larger licenses. Keeping everything twice would have left 256 GB, and Dell's "
                     "later servers no longer offer it.",
            expert="Standing cost 12.5% of DRAM plus vSphere Enterprise or Plus. Full mirroring, 50%, is gone from YX5X on.")),
    ])


def _answer(share: float, where: str, modules: int):
    total = installed(modules)
    refused = bool(share) and not allowed(modules)
    real = 0.0 if refused else share
    ordinary, twice, copy = split(total, real)
    start = f"With {modules} modules a processor the server doesn't take the setting, so nothing is kept twice. " if refused else ""
    if where == GUEST:
        return book(total, real), f"{start}One machine stops, and {MACHINES - 1} run on at best. {'The copy is no help to it.' if real else 'It has no copy.'}", "warn"
    if real:
        return book(total, real), f"All {MACHINES} run on. The copy takes {copy} GB of the {total:,}, day after day.", "good"
    return book(total, real), f"{start}All {MACHINES} machines stop, because the program under them has stopped.", "warn"


WHAT_IF = what_if(
    "Choose what to keep twice",
    L(novice="Choose how much is kept twice, where the spot breaks, and how many memory modules the server has. Look at what a larger share does for a machine that is hit: nothing at all.",
      standard="A larger share costs more memory and still protects only the hypervisor. The number of modules decides whether the setting can be used.",
      expert="Zone size against fault location, with the 8 or 16 DIMM rule of the R960."),
    [("share", "Kept twice", [("nothing", 0.0), ("12.5%", 0.125), ("25%", 0.25)], 1),
     ("where", "The spot breaks", [("under the hypervisor", UNDER), ("in one of the machines", GUEST)], 0),
     ("modules", "Modules a processor, 32 GB each", [("8", 8), ("12", 12), ("16", 16)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The hypervisor, and the memory it stands on",
    second="The copy",
    good="Running, and ordinary memory",
    warn="The broken spot, and what it stops",
    off="Stopped, or not there",
    ledger={"Ordinary memory": "good", "Kept twice, for the hypervisor": "on", "The copy": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert installed() == 512
assert MACHINES * MACHINE_GB <= split(installed(), SHARE)[0]
