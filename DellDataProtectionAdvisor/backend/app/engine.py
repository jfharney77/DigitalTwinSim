"""400 machines, three lists, and a report that says 100%.

The ledger sorts the firm's machines into backed up, tried and failed, known to
have no backup, and unnoticed. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BRANCH, FAILED, GIVEN_ONE, MACHINES, ONLY_VMWARE, TOLD
from .leveling import L

ACT_PHASE = "compare"
ACT_TITLE = "Lay the list of machines beside the list of backups"
INTRO = L(
    novice="Firms copy their computers' data every night, so that a broken machine or a mistake does not cost them everything. In the morning a report says how it went. This page "
           "shows a report that says 100% while forty machines have no copy at all, and a program that finds most of them.",
    standard="A backup report is a share of the jobs that were tried. A machine nobody told the backup program about has no job, so it can't fail. Data Protection Advisor "
             "compares lists from several places, and what is on only one of them is the news.",
    expert="Success rate is per job, not per machine. DPA joins backup clients against vCenter, and against a CMDB if you feed it one.")


def share(good: int, tried: int) -> str:
    """What the backup program reports: a share of its own jobs, whatever else exists."""
    return f"{100 * good / tried:.1f}%".replace(".0%", "%")


def sort_machines(only_vmware: int, branch: int, lists: int) -> tuple[int, int]:
    """Machines without a backup that are found and not found. ``lists``: 0 the backup
    program alone, 1 with VMware's list beside it, 2 with the inventory too."""
    found = (only_vmware if lists >= 1 else 0) + (branch if lists >= 2 else 0)
    return found, only_vmware + branch - found


def book(saved: int, failed: int, known: int, unnoticed: int):
    return ledger("The firm's machines", "machines",
                  [("Backed up", saved), ("Tried and failed", failed), ("Known to have no backup", known), ("Unnoticed", unnoticed)],
                  "All machines of the firm", "arithmetic")


def _step(label: str, when: str, saved: int, failed: int, lists: int, prose: dict[str, str], hold: int = 3, extra: tuple[str, ...] = ()) -> dict:
    tried = saved + failed
    told = tried
    without_vmware = TOLD + ONLY_VMWARE - told
    known, unnoticed = sort_machines(without_vmware, BRANCH, lists)
    compared, stocked = lists >= 1, lists >= 2
    looks = [
        look("backup-list", f"{told} names", tone="good" if not failed else "warn", cells=[("good", saved), ("warn", failed), ("off", MACHINES - told)]),
        look("vmware-list", f"{TOLD + ONLY_VMWARE} names", tone="second",
             cells=[("second", told), ("on" if compared else "second", without_vmware), ("off", BRANCH)]),
        look("inventory", f"{MACHINES} names" if stocked else "not handed over", tone="second" if stocked else "off",
             cells=[("second", told), ("on", MACHINES - told)] if stocked else [("off", MACHINES)]),
        look("report", share(saved, tried), tone="warn" if failed else "good", fill=saved / tried),
        look("advisor", f"{known} with no backup" if compared else "not asked yet", tone="on" if compared else "off"),
        look("branch", "found" if stocked else "on no list here", tone="on" if stocked else "off", cells=[("on" if stocked else "off", BRANCH)]),
    ]
    lines = [line("backup-list", "report", tone="warn" if failed else "good", weight=0.3)]
    if compared:
        lines += [line("backup-list", "advisor", tone="good", weight=0.3), line("vmware-list", "advisor", tone="second", weight=0.3)]
    if stocked:
        lines += [line("inventory", "advisor", tone="second", weight=0.3), line("branch", "inventory", tone="on", weight=0.3)]
    lit = ["backup-list", "report", *(["vmware-list", "advisor"] if compared else []), *(["inventory", "branch"] if stocked else []), *extra]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(saved, failed, known, unnoticed),
                readouts=[readout("The backup report says", share(saved, tried)), readout("Of all machines, backed up", share(saved, MACHINES)),
                          readout("Unnoticed", str(unnoticed))])


def simulate() -> list[IdeaState]:
    later = TOLD + GIVEN_ONE
    return number([
        step(L, SETUP, "A firm with 400 machines", dict(
            novice="Each square is one machine, most of them virtual: a computer that exists as a program on a larger one. Every list on this page shows a machine at the same place, "
                   "so the lists can be compared square by square. The strip at the lower right is a branch office with ten machines of its own.",
            standard="400 machines, one square each, and a machine has the same place in every list. VMware, the software that runs the virtual machines, knows 390 of them. The "
                     "other ten belong to a branch that runs its own.",
            expert="400 machines: 390 under the main vCenter, ten in a branch with its own."),
             when="Monday, 17:00", lit=["vmware-list", "branch"],
             looks=[look("vmware-list", f"{TOLD + ONLY_VMWARE} names", tone="second", cells=[("second", TOLD + ONLY_VMWARE), ("off", BRANCH)]),
                    look("branch", "10 machines", cells=[("on", BRANCH)])]),
        step(L, SETUP, "The backup program has its own list", dict(
            novice="Every night the backup program copies the machines on its own list. That list has 360 names, because that's how many somebody typed in. The dark squares at the "
                   "bottom are machines it has never heard of. It can't know that they are missing.",
            standard="The backup program works through the machines it was told about, 360 of them. The report below counts those jobs and nothing else. The dark squares are "
                     "drawn for the reader; the program itself doesn't know they exist.",
            expert="360 configured clients. The report's denominator is jobs, not machines."),
             when="Monday, 22:00", lit=["backup-list", "report"],
             looks=[look("backup-list", f"{TOLD} names", tone="second", cells=[("second", TOLD), ("off", MACHINES - TOLD)]), look("report", "in the morning", tone="off")],
             lines=[line("backup-list", "report", tone="second", weight=0.3, moving=False)]),
        _step("Four backups fail", "Tuesday, 07:00", TOLD - FAILED, FAILED, 0, dict(
            novice="The report says 98.9% and names the four that went wrong, in orange. That is useful, and somebody goes to repair them. The report doesn't say a word about "
                   "the forty dark squares.",
            standard="356 of 360 jobs succeeded: 98.9%. The report names the four failures. Forty machines had no job, so they are neither a success nor a failure, and nobody is told.",
            expert="356/360. 40 machines are outside the denominator.")),
        _step("The report says 100%", "Wednesday, 07:00", TOLD, 0, 0, dict(
            novice="The four are repaired, and the next report is perfect. Everybody is pleased. Of all the firm's machines, one in ten still has no copy anywhere.",
            standard="All 360 jobs succeed, and the report says 100%. Counted over all 400 machines it is 90%. No page of the backup program shows that figure.",
            expert="360/360, which is 90% of the estate.")),
        _step("No failure, because no attempt", "Wednesday, 10:00", TOLD, 0, 1, dict(
            novice="Now the Advisor lays VMware's list beside the backup list. Thirty names on the one have no partner on the other. They turn yellow. Nothing got worse "
                   "this morning. The thirty were there all along, behind a report that said 100%.",
            standard="Data Protection Advisor compares VMware's 390 names with the 360 that have backups. Thirty are left over, in yellow. No backup of theirs ever failed, because "
                     "none was ever tried.",
            expert="vCenter inventory minus backup clients: 30 exposed VMs behind a 100% success rate."), hold=5),
        _step("People decide about the thirty", "Friday, 15:00", later, 0, 1, dict(
            novice="The Advisor only tells. People have to act. They add 24 of the thirty to the backup. Six are test machines that may be lost, so they stay without, and "
                   "now that is a decision and no longer an accident.",
            standard="The Advisor makes no backups itself. Someone adds 24 machines to the backup program, and 384 jobs now succeed. Six test machines stay without a backup, by "
                     "decision. The report said 100% before and says 100% now.",
            expert="24 clients added by hand; six accepted as unprotected. The success rate didn't move.")),
        _step("Ten more, from a list nobody had given", "the next month", later, 0, 2, dict(
            novice="An auditor hands over the firm's own list of everything it has bought. Ten machines in the branch turn up. Until that moment the Advisor was as blind to them "
                   "as the backup program. It can only compare the lists it is given.",
            standard="The firm's inventory is loaded as a third list, in a report that somebody has to build. Ten machines of the branch turn up. Before that the Advisor couldn't "
                     "see them either. What is on no list stays unnoticed.",
            expert="CMDB joined in a custom report: ten more. DPA's blind spot is whatever no source lists."), hold=4),
    ])


def _answer(only_vmware: int, branch: int, lists: int):
    found, missed = sort_machines(only_vmware, branch, lists)
    saved = MACHINES - only_vmware - branch
    said = f"The backup report says 100%, and {share(saved, MACHINES)} of the machines have a backup"
    if not found and not missed:
        said, tone = "Every machine has a backup, and for once 100% means all of them.", "good"
    elif missed:
        tone = "warn"
        said += f". {missed} without one {'are' if missed > 1 else 'is'} unnoticed" + (f", and {found} {'are' if found > 1 else 'is'} known." if found else ".")
    else:
        tone = "good"
        said += f". All {found} without one are known, and somebody can decide about them."
    return book(saved, 0, found, missed), said, tone


WHAT_IF = what_if(
    "Your own forgotten machines",
    L(novice="Choose how many machines nobody told the backup about, and which lists are compared. Watch the report: it says 100% every time.",
      standard="Choose how many machines were never given to the backup program, where they are, and which lists the Advisor gets. The backup report stays at 100% throughout.",
      expert="Unconfigured clients against connected sources. The success rate is constant by construction."),
    [("vms", "In VMware, never given to the backup", [(str(n), n) for n in (0, 5, 10, 30, 60, 100)], 3),
     ("branch", "In a branch that VMware here doesn't show", [(str(n), n) for n in (0, 10, 25, 50)], 1),
     ("lists", "Lists that are compared", [("the backup program's alone", 0), ("with VMware's", 1), ("with VMware's and the inventory", 2)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A machine without a backup, and known to be",
    second="A name on a list",
    good="Backed up",
    warn="Tried and failed",
    off="Unnoticed, or not on this list",
    ledger={"Backed up": "good", "Tried and failed": "warn", "Known to have no backup": "on", "Unnoticed": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
