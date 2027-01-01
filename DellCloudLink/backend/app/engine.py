"""A hundred starts of encrypted machines, and who gets a key.

Each start is a call to CloudLink. The ledger splits the hundred into running,
waiting for a person and impossible. The total never moves.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import MOVED, STARTS
from .leveling import L

ACT_PHASE = "ask-for-the-key"
ACT_TITLE = "Start a hundred machines, and see who gets a key"
INTRO = L(
    novice="Many of a company's computers are not boxes any more. They are files that run on bigger computers, and a file can be copied in minutes without anyone noticing. So the files are "
           "scrambled, and the key is kept somewhere else. Watch who is given the key in the morning, who has to wait, and who gets nothing.",
    standard="A virtual machine is a file, and a thief can copy it. Encrypting it helps only if the key is not in the file. CloudLink keeps the key and hands it over at each start, if the call "
             "comes from an approved network.",
    expert="Key release at boot for encrypted VMs, gated by source network, location and clone status.")

RUNNING, WAITING, IMPOSSIBLE = "running", "waiting", "impossible"


class Start(NamedTuple):
    """One machine that wants to start."""

    reaches: bool = True      #: can it reach CloudLink at all
    approved: bool = True     #: is its address in an approved network
    original: bool = True     #: the registered machine itself, and not a copy of it
    accepted: bool = False    #: has a person let it in


def outcome(s: Start, lodge_up: bool = True) -> str:
    if not lodge_up or not s.reaches:
        return IMPOSSIBLE
    if (s.approved and s.original) or s.accepted:
        return RUNNING
    return WAITING


def lodge_comes_back(on_own_storage: bool, spare_outside: bool = False) -> bool:
    """After a power cut everything starts from nothing. A lodge on storage that
    needs its own keys cannot start, unless a second one stands outside."""
    return spare_outside or not on_own_storage


def count(starts: list[Start], lodge_up: bool = True) -> tuple[int, int, int]:
    said = [outcome(s, lodge_up) for s in starts]
    return said.count(RUNNING), said.count(WAITING), said.count(IMPOSSIBLE)


def book(running: int, waiting: int, impossible: int):
    return ledger("What became of the starts", "starts", [("Running", running), ("Waiting for a person", waiting), ("Impossible", impossible)], "Starts that morning", "illustrative")


_OWN = Start()


def _step(label: str, when: str, prose: dict[str, str], own: int, *, moved: list[Start] = [], thief: Start | None = None, lodge_up: bool = True, hold: int = 3) -> dict:
    inside = thief is not None and thief.reaches
    starts = [_OWN] * own + moved + ([thief] if thief else [])
    running, waiting, impossible = count(starts, lodge_up)
    said_moved = count(moved, lodge_up)
    own_tone = "good" if lodge_up else "warn"
    looks = [
        look("machines", f"{own} running" if lodge_up else f"0 of {own} running", tone=own_tone,
             cells=[(own_tone, own), *([("warn", 1)] if inside else []), ("off", STARTS - own - (1 if inside else 0))]),
        look("check", "asks each one" if lodge_up else "cannot start", tone="on" if lodge_up else "warn"),
        look("keys", f"{running} given" if lodge_up else "locked in", tone="good" if lodge_up else "warn"),
        look("waiting", str(waiting) if waiting else "nobody", tone="warn" if waiting else "off"),
        look("storage", "open" if lodge_up else "locked, and the key is on it", tone="good" if lodge_up else "warn"),
    ]
    lit = ["machines", "check", "keys", *(["waiting"] if waiting else []), *(["storage"] if not lodge_up else [])]
    lines = []
    if lodge_up:
        lines += [line("machines", "check", "calls", tone="on", weight=own / STARTS * 0.6), line("check", "machines", "keys", tone="good", weight=own / STARTS * 0.6),
                  line("check", "keys", tone="good", weight=0.4)]
    else:
        lines.append(line("check", "storage", "each waits for the other", tone="warn", moving=False))
        looks.append(look("spare", "given up", tone="off"))
    if waiting:
        lines.append(line("check", "waiting", tone="warn", weight=0.1 + 0.05 * waiting))
    if moved:
        ok = said_moved[0] == len(moved)
        looks.append(look("moved", f"{len(moved)} running" if ok else f"{len(moved)} waiting", tone="good" if ok else "warn", cells=[("good" if ok else "warn", len(moved))]))
        lit.append("moved")
        lines.append(line("moved", "check", tone="good" if ok else "warn", weight=0.2))
        if ok:
            looks.append(look("person", "says yes", tone="good"))
            lit.append("person")
            lines.append(line("person", "waiting", tone="good", weight=0.2))
        else:
            looks.append(look("person", "not told", tone="off"))
    if thief and not inside:
        looks.append(look("cellar", "noise", tone="warn", cells=[("warn", 1)]))
        lit.append("cellar")
    if inside:
        looks.append(look("person", "asked", tone="on"))
        lit.append("person")
        lines.append(line("waiting", "person", tone="warn", weight=0.2))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(running, waiting, impossible),
                readouts=[readout("keys handed over", str(running)), readout("a person is needed for", str(waiting))])


def simulate() -> list[IdeaState]:
    away = [Start(approved=False)] * MOVED
    return number([
        step(L, SETUP, "A machine that is only a file", dict(
            novice="Each small square is a virtual machine: a whole computer that exists only as a file. It runs a shop, a payroll or a mailbox. Whoever copies the file has the computer and "
                   "everything in it. That is why these files are encrypted, which means scrambled with a secret key.",
            standard="Each square is a virtual machine, a computer that exists as a file. Copying it takes minutes and leaves the original where it was. So its disks are encrypted.",
            expert="100 VMs with encrypted boot and data volumes."),
             when="any day", lit=["machines", "storage"], looks=[look("machines", "100 files", tone="second", cells=[("second", STARTS)]), look("storage", "scrambled", tone="second")]),
        step(L, SETUP, "The key is kept in a lodge", dict(
            novice="The key must not be in the file, or the thief would have both. It is kept by CloudLink, which works like the porter's lodge of a big house. Its owner has told it from which "
                   "networks the machines are allowed to call. That is the fence around them on the left.",
            standard="CloudLink holds the keys. For each group of machines an administrator has written down which networks are approved, drawn here as the fence on the left. A second CloudLink "
                     "in another place holds the same.",
            expert="CloudLink Center holds KEKs; approved networks per machine group; clustered peer elsewhere."),
             when="set up once", lit=["fence", "check", "keys", "spare"], looks=[look("machines", "allowed to call", tone="second", cells=[("second", STARTS)]), look("keys", "100 kept", tone="good"), look("check", "has a list", tone="on"), look("spare", "same keys", tone="good")],
             lines=[line("keys", "spare", tone="good", weight=0.2)]),
        _step("Everyone starts again, from the right place", "Sunday, 03:00", dict(
            novice="After an update all hundred machines start again. Each one calls the lodge. The lodge looks at where the call comes from, finds it on the list and hands over the key. Nobody had "
                   "to get up for it.",
            standard="After an update all 100 machines start again. Each calls CloudLink, each call comes from an approved network, and each gets its key. No person is needed.",
            expert="100 reboots, all from approved networks: keys auto-released."), STARTS),
        _step("A stolen copy in a cellar", "Monday, 23:00", dict(
            novice="Somebody has copied one of the files and starts it at home, in a cellar. It calls for its key, as it always does, and nobody answers. The lodge is far away behind a wall. Without "
                   "the key the file is nothing but noise.",
            standard="One of a hundred starts is a stolen copy in a cellar. It can't reach CloudLink, so it gets no key, and without a key its disks are noise. The other 99 notice nothing.",
            expert="Exfiltrated VM, no route to CloudLink: no key, ciphertext only."), STARTS - 1, thief=Start(reaches=False, approved=False, original=False)),
        _step("The copy is started inside the fence", "Tuesday, 02:00", dict(
            novice="The thief tries again, this time from inside the company, on the right network. The call gets through. But the lodge can tell a copy from the machine it knows, and by default it "
                   "gives copies nothing. The copy waits, and a person is asked.",
            standard="Now the copy is started inside the approved network. CloudLink recognises it as a copy of a machine it knows. Unless somebody has changed the rule, a copy waits until a "
                     "person accepts it.",
            expert="Clone inside an approved network: pending by default policy."), STARTS - 1, thief=Start(original=False)),
        _step("Five of your own have new addresses", "Wednesday, 07:00", dict(
            novice="The company has moved five of its machines to a new network, and nobody told the lodge. They are honest machines. They call from a place that isn't on the list, so they are "
                   "treated like anyone else out there: they wait, half awake, and the payroll doesn't run.",
            standard="Five machines were moved to a new range of addresses, and nobody told CloudLink. They are the company's own, and the rule doesn't care. Their calls come from a network that is "
                     "not approved, so they wait for a person.",
            expert="Five re-addressed VMs, unapproved subnet: all pending."), STARTS - MOVED, moved=away, hold=5),
        _step("A person says yes", "Wednesday, 08:10", dict(
            novice="An administrator comes to work, sees five machines at the fence and recognises them. They put the new network on the list and let the five in. From now on it goes by itself again. It "
                   "has cost an hour and ten minutes.",
            standard="An administrator adds the new network to the list and accepts the five. All 100 run, and the next start needs nobody. The price was 70 minutes, and it is paid at every move that "
                     "nobody announces.",
            expert="Subnet approved, five accepted: 100 running. Cost: 70 minutes of outage."), STARTS - MOVED, moved=[Start(approved=False, accepted=True)] * MOVED),
        _step("A power cut, and the key is inside the house", "Friday, 18:00", dict(
            novice="The power goes off, and everything has to start from nothing. Somebody had put CloudLink itself on the storage whose keys it keeps. The storage waits for a key from CloudLink, and "
                   "CloudLink waits for the storage. The key to the house is lying inside the house. Only a second lodge outside would have helped, and it had been given up to save money.",
            standard="After a power cut everything starts from nothing. CloudLink has been put on the encrypted storage whose keys it keeps, and the second one outside was dropped to save money. Each waits "
                     "for the other, and nothing starts. Dell's advice: one key server outside, on disks that are not encrypted.",
            expert="KMS on the storage it unlocks, no external peer: circular dependency, nothing boots."), STARTS, lodge_up=lodge_comes_back(on_own_storage=True), hold=4),
    ])


def _answer(moved: int, told: bool, place: str):
    up = lodge_comes_back(on_own_storage=place != "outside", spare_outside=place == "spare")
    starts = [_OWN] * (STARTS - moved) + [Start(approved=told)] * moved
    running, waiting, impossible = count(starts, up)
    if not up:
        said, tone = "Nothing starts. CloudLink lies on the storage that waits for its key. This build is not safe, wherever the machines are.", "warn"
    elif waiting:
        said = f"{running} machines run, and {waiting} {'waits' if waiting == 1 else 'wait'} for a person, because nobody told CloudLink about the new network."
        tone = "warn"
    elif moved:
        said, tone = "All 100 run. The new network was on the list before the first machine moved.", "good"
    else:
        said, tone = "All 100 run, and nobody had to be there.", "good"
    return book(running, waiting, impossible), said, tone


WHAT_IF = what_if(
    "The morning after a power cut",
    L(novice="Everything starts from nothing. Choose how many of your machines have moved, whether somebody told CloudLink, and where CloudLink itself lives. One of the three choices matters more than "
             "the other two together.",
      standard="Every machine starts again. Choose how many have new addresses, whether their network was approved beforehand, and where CloudLink stands. The last one decides about everything.",
      expert="Re-addressed VMs, pre-approved subnet, KMS placement. Placement dominates."),
    [("moved", "Machines with new addresses", [(str(n), n) for n in (0, 1, MOVED, 20, 60)], 2),
     ("told", "Their new network", [("approved beforehand", True), ("nobody told CloudLink", False)], 1),
     ("place", "CloudLink stands", [("on disks of its own, not encrypted", "outside"), ("on the storage whose keys it keeps", "inside"), ("there, with a second one outside", "spare")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="CloudLink, which asks every caller",
    second="Encrypted, and not started yet",
    good="Has its key and runs",
    warn="Waiting for a person, or unable to start",
    off="Not here, or nobody",
    ledger={"Running": "good", "Waiting for a person": "warn", "Impossible": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
