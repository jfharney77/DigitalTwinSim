"""Three servers, twelve databases, and one server that stops answering.

A day is a list of moments. Each moment says on which server every database is
placed and which server may use every disk. The rule to keep is that no disk ever
has two writers, and a server that has gone silent may still be writing.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DATABASES, EACH, SERVERS, SILENT
from .leveling import L

ACT_PHASE = "silent"
ACT_TITLE = "One server stops answering"
INTRO = L(
    novice="Twelve databases run on three servers, and each has its own disk on a shared storage box. One server stops answering. Is it dead, or can nobody hear it? If its databases are started somewhere else while "
           "it is still writing, two programs write to one disk and ruin it. Watch who gets asked.",
    standard="A silent server may be dead or only out of reach. Kubernetes can't tell the two apart and leaves its databases where they are. Dell's module asks the storage array, which sees every write.",
    expert="Node NotReady with StatefulSet pods. The resiliency module validates against the array, fences, then force-deletes.")


class Moment(NamedTuple):
    #: The server each database is placed on; None while it is on the move.
    placed: tuple[int | None, ...]
    #: The servers that may use each database's disk.
    allowed: tuple[frozenset[int], ...]
    #: Whether Kubernetes still hears the server that this story is about.
    heard: bool


def writers(m: Moment, disk: int, alive: bool) -> set[int]:
    """Every server that could be writing to a disk. One that is alive and allowed goes on writing until it is cut off."""
    out = {m.placed[disk]} if m.placed[disk] is not None and m.placed[disk] in m.allowed[disk] else set()
    if home(disk) == SILENT and SILENT in m.allowed[disk]:
        out.add(SILENT)
    return out if alive else out - {SILENT}


def home(disk: int) -> int:
    return disk // EACH


def day(module: bool, labelled: bool, writing: bool) -> list[Moment]:
    """What happens after one server goes silent."""
    everywhere = tuple(home(d) for d in range(DATABASES))
    own = tuple(frozenset({s}) for s in everywhere)
    moments = [Moment(everywhere, own, True), Moment(everywhere, own, False)]
    if not (module and labelled) or writing:
        return moments
    lost = [d for d in range(DATABASES) if home(d) == SILENT]
    others = [s for s in range(SERVERS) if s != SILENT]
    cut = tuple(frozenset() if d in lost else own[d] for d in range(DATABASES))
    moved = {d: others[i % len(others)] for i, d in enumerate(lost)}
    moments.append(Moment(tuple(None if d in lost else home(d) for d in range(DATABASES)), cut, False))
    moments.append(Moment(tuple(moved.get(d, home(d)) for d in range(DATABASES)), tuple(frozenset({moved[d]}) if d in moved else own[d] for d in range(DATABASES)), False))
    return moments


def count(m: Moment) -> tuple[int, int, int]:
    """Databases working and known to work, in doubt, and on the move."""
    moving = sum(p is None for p in m.placed)
    doubt = 0 if m.heard else sum(p == SILENT for p in m.placed)
    return DATABASES - moving - doubt, doubt, moving


def book(working: int, doubt: int, moving: int):
    return ledger("Where the databases stand", "databases", [("Known to be working", working), ("In doubt", doubt), ("On the move", moving)], "All of them", "arithmetic")


def _step(label: str, when: str, m: Moment, prose: dict[str, str], *, module: str, module_tone: str, record: str, record_tone: str, person: str, person_tone: str,
          two: str, two_tone: str, disks: str, disks_tone: str, cells: str, line_two=None, extra=(), lit: list[str], hold: int = 3) -> dict:
    working, doubt, moving = count(m)
    guests = {s: sum(p == s and home(d) != s for d, p in enumerate(m.placed)) for s in range(SERVERS)}
    looks = [look("kubernetes", "hears all three" if m.heard else "hears two of three", tone="on" if m.heard else "warn"),
             look("module", module, tone=module_tone), look("record", record, tone=record_tone), look("person", person, tone=person_tone),
             look("server-2", two, tone=two_tone, cells=[(two_tone, sum(p == SILENT for p in m.placed))]), look("disks-2", disks, tone=disks_tone, cells=[(cells, EACH)])]
    lines = [line("kubernetes", "server-1", weight=0.2), line("kubernetes", "server-2", tone="on" if m.heard else "off", weight=0.2, moving=m.heard), line("kubernetes", "server-3", weight=0.2)]
    for s in (0, 2):
        looks += [look(f"server-{s + 1}", f"{EACH + guests[s]} at work", cells=[("on", EACH), ("second", guests[s])]), look(f"disks-{s + 1}", f"server {s + 1} only", cells=[("on", EACH)])]
        lines.append(line(f"server-{s + 1}", f"disks-{s + 1}", weight=0.4))
        if guests[s]:
            lines.append(line(f"server-{s + 1}", "disks-2", tone="second", weight=0.3))
    if line_two:
        lines.append(line_two)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=[*lines, *extra], hold=hold, book=book(working, doubt, moving),
                readouts=[readout("known to be working", f"{working} of {DATABASES}"), readout("the person on call", person)])


_ASK = [line("module", "record", "asks", tone="second", weight=0.3)]


def simulate() -> list[IdeaState]:
    calm, silent = day(False, True, False)
    _, _, cut, moved = day(True, True, False)
    _, alive = day(True, True, True)
    pods = [look(f"server-{i}", f"{EACH} databases", cells=[("on", EACH)]) for i in (1, 2, 3)]
    disks = [look(f"disks-{i}", f"server {i} only", cells=[("on", EACH)]) for i in (1, 2, 3)]
    own = [line(f"server-{i}", f"disks-{i}", weight=0.4) for i in (1, 2, 3)]
    return number([
        step(L, SETUP, "Twelve databases, twelve disks", dict(
            novice="Three servers run four databases each, the yellow squares. The data isn't in the servers. It lies in a storage box that all of them can reach, called an array, and every database has a disk there "
                   "that only its own server may use.",
            standard="Three servers with four databases each. Every database has a disk of its own in the shared array, and only the server it runs on may use that disk.",
            expert="3 nodes, 12 StatefulSet pods, one ReadWriteOnce volume each on a shared array."),
             when="Monday", lit=["server-1", "server-2", "server-3", "array", "disks-1", "disks-2", "disks-3"], looks=[*pods, *disks], lines=own),
        step(L, SETUP, "Kubernetes keeps them running", dict(
            novice="Kubernetes is the program that decides what runs where. It listens to every server. When one stops answering, it usually starts the lost programs on another. It makes an exception for a database with its own disk, because "
                   "the old copy may still be alive. Two copies writing to one disk would ruin the data.",
            standard="Kubernetes places the programs and listens for each server. What a silent server ran is started elsewhere, except for programs with a fixed place and a disk of their own. "
                     "It never risks two copies of those.",
            expert="Kubernetes reschedules on node loss, except StatefulSet pods: at most one copy, so they wait."),
             when="Monday", lit=["kubernetes", "server-1", "server-2", "server-3"], looks=[look("kubernetes", "hears all three"), *pods],
             lines=[line("kubernetes", f"server-{i}", weight=0.2) for i in (1, 2, 3)]),
        _step("All is well", "Tuesday, 01:00", calm, dict(
            novice="Twelve databases are working, and Kubernetes hears all three servers. The person who looks after them is asleep.",
            standard="Twelve of twelve at work, and every server answers. Nobody is needed.",
            expert="12/12 ready."),
              module="not installed", module_tone="off", record="all three", record_tone="on", person="asleep", person_tone="off", two="4 at work", two_tone="on", disks="server 2 only",
              disks_tone="on", cells="on", line_two=own[1], lit=["kubernetes", "server-1", "server-2", "server-3", "disks-1", "disks-2", "disks-3"]),
        _step("One server falls silent", "Tuesday, 02:00", silent, dict(
            novice="The second server stops answering. After about forty seconds Kubernetes gives it up. It leaves the four databases where they were, in orange, because it can't know whether the server is dead. "
                   "It waits for a person to look and to say so. That person has to be woken.",
            standard="Server 2 stops answering, and after typically 40 seconds Kubernetes marks it as lost. Its four databases stay where they are until an administrator steps in. "
                     "This is what happens without the module.",
            expert="Node NotReady after ~40 s. StatefulSet pods stay bound until an admin acts."),
              module="not installed", module_tone="off", record="nobody asks", record_tone="off", person="has to get up", person_tone="warn", two="silent", two_tone="warn", disks="server 2 only",
              disks_tone="warn", cells="warn", line_two=line("server-2", "disks-2", tone="warn", weight=0.2, moving=False), lit=["kubernetes", "server-2", "disks-2", "person"]),
        _step("The module asks the array", "the same night, with the module", silent, dict(
            novice="Now the same night with Dell's module. It doesn't ask the silent server, which can't answer. It asks the array, because every write has to pass through it. The array says: this server isn't connected, "
                   "and nothing is being written. So the old copies are no danger.",
            standard="With the module, somebody asks a witness. The array handles every write, so it can say whether server 2 is connected and still writing. Here it is neither.",
            expert="Module queries array: host not connected, no recent I/O on the volumes. Safe to proceed."),
              module="is it writing?", module_tone="second", record="no writes", record_tone="good", person="asleep", person_tone="off", two="silent", two_tone="warn", disks="server 2 only",
              disks_tone="warn", cells="warn", line_two=line("server-2", "disks-2", tone="warn", weight=0.2, moving=False), extra=[*_ASK, line("record", "module", "", tone="good", weight=0.3)],
              lit=["module", "record", "server-2", "disks-2"], hold=5),
        _step("Cut off first, then deleted", "right after that", cut, dict(
            novice="Before anything else the module has the server cut off from the four disks. Even if it woke up now, it couldn't write a single letter. Only then are the old copies crossed out, and the server gets a mark so that nothing "
                   "new is sent to it.",
            standard="The module first takes away server 2's access to the four disks. Then it deletes the four databases there by force and marks the server. The order matters: a server that comes back finds the door shut.",
            expert="Fence (ControllerUnpublishVolume), then force-delete the pods, taint the node."),
              module="cuts it off", module_tone="second", record="server 2 shut out", record_tone="good", person="asleep", person_tone="off", two="shut out", two_tone="off", disks="nobody",
              disks_tone="second", cells="second", extra=[line("module", "record", "cut off", tone="second", weight=0.5)], lit=["module", "record", "server-2", "disks-2"], hold=4),
        _step("Started on the other two", "a little later", moved, dict(
            novice="Now Kubernetes may start the four databases again, two on each of the other servers, in blue. They find their own disks with all of their data. Twelve are working, and nobody was woken. The two servers that are left have six "
                   "to carry instead of four, so there has to be room on them.",
            standard="Two of the four start on server 1 and two on server 3, on the same disks with the same data. All twelve work again. Each server now carries six, which only goes well if there was room to spare.",
            expert="Pods rescheduled 2 + 2, same volumes. 12/12, at 150% of the former load on two nodes."),
              module="done", module_tone="good", record="servers 1 and 3", record_tone="on", person="asleep", person_tone="off", two="marked", two_tone="off", disks="servers 1 and 3",
              disks_tone="second", cells="second", lit=["kubernetes", "server-1", "server-3", "disks-2"]),
        _step("Another day, and this server is alive", "Friday, 11:00", alive, dict(
            novice="Server 2 is silent again, but this time only its line to Kubernetes is broken. It goes on working and writing. The array says so, and the module does nothing. That is right: a second copy would have ruined four disks. But the "
                   "program can't mend a cable, so somebody has to come after all.",
            standard="Server 2 has lost its line to Kubernetes and still writes to the array. The array reports it, and the module leaves everything alone. The ledger reads as it did without the module, and this time waiting is right. "
                     "A person is still needed.",
            expert="Control-plane partition with live I/O: cleanup aborted. 8 + 4 in doubt by design; page the admin."),
              module="leaves it alone", module_tone="second", record="still writing", record_tone="warn", person="needed", person_tone="warn", two="not heard", two_tone="warn", disks="server 2 only",
              disks_tone="on", cells="on", line_two=line("server-2", "disks-2", weight=0.4), extra=[*_ASK, line("record", "module", "", tone="warn", weight=0.3)],
              lit=["module", "record", "server-2", "disks-2", "person"], hold=4),
    ])


def _answer(module: bool, what: str, state: str):
    if what == "web":
        return book(DATABASES, 0, 0), "All twelve run again. Programs that keep nothing on disk are started elsewhere by Kubernetes itself, and the module isn't needed for that.", "good"
    m = day(module, what == "labelled", state == "writing")[-1]
    working, doubt, moving = count(m)
    if not doubt:
        why = "The server is dead" if state == "dead" else "The server is alive, but the array has lost it too"
        return book(working, doubt, moving), f"All twelve work again and nobody was woken. {why}, so the module cut it off and the four databases moved.", "good"
    if module and what == "labelled":
        said = "Four stay in doubt, and rightly. The array still sees the server writing, so the module leaves it alone and a person has to look."
    elif module:
        said = "Four stay in doubt. The module is there, but these databases don't carry its label, so it doesn't touch them."
    else:
        said = "Four stay in doubt until a person has looked at the server and says that it is dead."
    return book(working, doubt, moving), said, "warn"


WHAT_IF = what_if(
    "Decide what goes silent",
    L(novice="Choose what runs on the silent server, what has really happened to it, and whether the module is there. See when somebody has to get up, and when that is a good thing.",
      standard="Choose what runs there, what has happened to the server, and whether the module is installed. Only some cases are settled without a person, and one of the others should not be.",
      expert="Workload × failure mode × module. Automatic failover needs the label and a quiet array."),
    [("module", "Dell's module", [("not installed", False), ("installed", True)], 1),
     ("what", "What runs there", [("databases with the label", "labelled"), ("databases without the label", "plain"), ("web pages, nothing on disk", "web")], 0),
     ("state", "The silent server", [("is dead", "dead"), ("is cut off, but still writing", "writing"), ("is cut off from everything", "lost")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Known to be working",
    second="The module, and what it moves",
    good="Safe to go on",
    warn="Silent, and nobody knows why",
    ledger={"Known to be working": "on", "In doubt": "warn", "On the move": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
