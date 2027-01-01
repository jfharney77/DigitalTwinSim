"""1,000 writes on their way to a drive with a handle.

The ledger splits them into writes that are on the drive, writes still on their
way and writes that are lost. Only two things change it: a program that stops
and lets the last writes land, and a hand that pulls the drive.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ON_THEIR_WAY, WRITES
from .leveling import L

ACT_PHASE = "ask-first"
ACT_TITLE = "Pull a drive from a running server, twice"
INTRO = L(
    novice="The drives at the front of a server have a handle, as if they wanted to be pulled. With the fast ones that is risky while the server runs, because the last things written may still be on their "
           "way. Dell has a button that asks the system to let go first. Watch the same drive being pulled without asking and with it, and then watch the button fail.",
    standard="A fast NVMe drive hangs directly on the processor, with no card in between that could cover for it. Prepare to Remove lets the system let go first, and a blinking lamp says when. It "
             "works only if a helper program was installed in the operating system.",
    expert="iDRAC Prepare to Remove for NVMe: orderly removal through iSM, against surprise removal, against a host without iSM.")


class Writes(NamedTuple):
    landed: int
    waiting: int
    lost: int


BUSY = Writes(WRITES - ON_THEIR_WAY, ON_THEIR_WAY, 0)


def finish(w: Writes) -> Writes:
    """The program is stopped, and what was on its way lands."""
    return Writes(w.landed + w.waiting, 0, w.lost)


def pull(w: Writes) -> Writes:
    """The drive is gone, and with it the place where the waiting writes were to go."""
    return Writes(w.landed, 0, w.lost + w.waiting)


def request(w: Writes, *, helper: bool, holds_system: bool = False) -> bool:
    """Whether the lamp blinks after the button is pressed. The request itself never moves a write."""
    return helper and not holds_system and w.waiting == 0


def book(w: Writes):
    return ledger("The 1,000 writes", "writes", [("On the drive", w.landed), ("Still on their way", w.waiting), ("Lost", w.lost)], "Everything the program has written", "arithmetic")


#: Writes that one square on the map stands for.
SQUARE = 10


def _step(label: str, when: str, prose: dict[str, str], w: Writes, *, lamp: str, button: str = "", helper: str = "ready", hand: str = "", log: str = "", gone: bool = False,
          asked: bool = False, writing: bool = False, hold: int = 3) -> dict:
    blinks = lamp == "blinks"
    lost = w.lost > 0
    answered = asked and helper != "not there"
    looks = [
        look("fast-drive", "pulled" if gone else f"{w.landed:,} on it", tone="off" if gone else "good" if not w.waiting else "on",
             cells=[("good", w.landed // SQUARE), ("warn", w.lost // SQUARE)] if gone else [("good", w.landed // SQUARE), ("off", w.waiting // SQUARE)]),
        look("memory", f"{w.waiting} waiting" if w.waiting else f"{w.lost} lost" if lost else "none waiting", tone="on" if w.waiting else "warn" if lost else "good",
             cells=[("on", w.waiting // SQUARE), ("warn", w.lost // SQUARE)]),
        look("status-lamp", lamp, tone="good" if blinks else "off"),
        look("helper", helper, tone="warn" if helper == "not there" else "good" if asked else "off"),
        look("idrac", button or "not pressed", tone=("second" if answered else "warn") if asked else "off"),
        look("waiting-jobs", "none", tone="off"),
        look("event-log", log or "no entry", tone="off" if not log else "good" if answered and not gone else "second"),
        look("hand", hand or "waits", tone="off" if not hand else "warn" if lost else "good"),
    ]
    lines, lit = [], ["fast-drive", "memory", "status-lamp"]
    if writing:
        lines += [line("memory", "processor"), line("processor", "fast-drive")]
        lit.append("processor")
    if asked:
        lines.append(line("idrac", "helper", tone="second" if answered else "warn", moving=answered))
        lit += ["idrac", "helper", "event-log"]
        if answered:
            lines.append(line("helper", "fast-drive", tone="second", label="let go"))
    if hand:
        lines.append(line("fast-drive", "hand", tone="warn" if lost else "good"))
        lit.append("hand")
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(w),
                readouts=[readout("can it be pulled", "it was" if gone else "yes" if blinks else "no"), readout("writes lost", str(w.lost))])


ASKED = finish(BUSY)


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A drive right on the processor", dict(
            novice="On the right is a fast drive, the kind called NVMe. It sits at the front of the server and has a handle. A line goes from it straight to the processor, with nothing in between. That is "
                   "what makes it fast.",
            standard="An NVMe drive at the front of a PowerEdge server. It hangs directly on the processor, without a controller card in between, and that is where its speed comes from.",
            expert="Front-bay NVMe, PCIe lanes straight to the CPU."),
             when="an ordinary day", lit=["processor", "fast-drive"], lines=[line("processor", "fast-drive", moving=False)]),
        step(L, SETUP, "An older disk has a card in front of it", dict(
            novice="An older disk, at the bottom, is different. A card stands between it and the system. If somebody pulls the disk, the card is still there and can tell the system what happened. The fast "
                   "drive has no such go-between. Whatever the system wants to say, it says to the drive itself.",
            standard="An older disk hangs behind a controller card. Pull the disk, and the card stays and answers for it. A fast drive carries its controller on board, so everything goes out with it.",
            expert="SAS and SATA: the HBA or RAID controller persists. NVMe: the controller leaves with the drive."),
             when="the same day", lit=["raid-card", "old-disk", "fast-drive"], lines=[line("raid-card", "old-disk", tone="second", moving=False)],
             looks=[look("raid-card", "stays", tone="second"), look("old-disk", "leaves", tone="second")]),
        _step("The server is writing", "Tuesday, 10:00", dict(
            novice="A program has written a thousand things. One square stands for ten of them. 900 are on the drive, in green. The other 100 are still in the server's memory, in yellow. The program believes "
                   "that all of them are safe, because the system has already said so.",
            standard="A program has written 1,000 times. 900 writes are on the drive and 100 are still in memory, although the system has already reported them as done.",
            expert="1,000 acknowledged writes: 900 on media, 100 dirty in the page cache."),
              BUSY, lamp="doesn't blink", writing=True),
        _step("Somebody pulls the drive", "Tuesday, 10:01", dict(
            novice="Somebody takes the handle and pulls. The 100 in memory have nowhere to go. They are lost, and the program was told that they were safe. One in ten is missing, and it was the newest work.",
            standard="The drive is pulled without a word to the system. The 100 writes in memory have no place to go and are lost, one in ten, and they were the latest ones.",
            expert="Surprise removal under load: 100 dirty writes gone."),
              pull(BUSY), lamp="dark", hand="pulls it", gone=True, hold=4),
        _step("Asked first, and the lamp blinks", "from the start again", dict(
            novice="The same morning once more. This time the program is stopped first, and its last hundred writes land. Then somebody presses Prepare to Remove on the server's management page. The request goes "
                   "to a small helper in the operating system. The helper checks that nobody uses the drive any more and lets go of it. The lamp on the drive begins to blink, and that means: now.",
            standard="Once more from the start. The program is stopped, and the last 100 writes land. Then Prepare to Remove is pressed. The helper in the operating system checks that the drive is idle and "
                     "releases it, and the lamp blinks. All 1,000 writes are on the drive.",
            expert="Quiesce, then Prepare to Remove via iSM: idle check passes, device released, LED shows safe to remove. 1,000 of 1,000."),
              ASKED, lamp="blinks", button="pressed", helper="has let go", log="ready", asked=True, hold=5),
        _step("Pulled, and the server runs on", "two minutes later", dict(
            novice="The same hand pulls the same drive. Nothing is missing, and the server didn't stop for a second. Some models write a line in their log when this happens. On two of them Dell says "
                   "that it can be ignored.",
            standard="The drive is pulled while the server runs, and nothing is missing. On the XE9780 and XE9785 an entry may appear in the log all the same, and Dell says that it can be ignored.",
            expert="Orderly hot removal, no loss, no downtime. A DPC event on XE9780 and XE9785 is benign."),
              pull(ASKED), lamp="dark", button="done", helper="has let go", hand="pulls it", log="an entry", gone=True),
        _step("The helper was never installed", "from the start once more", dict(
            novice="Once more from the start, on a server where nobody installed the helper. The button is pressed, and nothing happens. The request ends in the air. The drive goes on as before, and the lamp "
                   "doesn't blink. This is the price: the button depends on a program that somebody had to install long before, on a day when nobody needed it.",
            standard="The same request on a server without the helper. It isn't carried out, nothing about the drive changes, and the lamp doesn't blink. What is left is to stop everything by hand in the "
                     "operating system, or to shut the server down.",
            expert="No iSM: request not executed, LED unchanged, 100 still dirty. Quiesce and detach in the OS, or power down."),
              BUSY, lamp="doesn't blink", button="no effect", helper="not there", asked=True, writing=True, hold=4),
    ])


def _answer(act: str, used: str, waiting: int):
    w = Writes(WRITES - waiting, waiting, 0)
    if used == "stopped":
        w = finish(w)
    if act == "pull":
        after = pull(w)
        if not after.lost:
            return book(after), "Nothing was on its way, so nothing is lost. But no lamp told you so.", "on"
        more = " The server probably stops as well." if used == "system" else ""
        return book(after), f"{after.lost} writes are lost, although the program was told that they were safe.{more}", "warn"
    if act == "without":
        if used == "stopped":
            return book(w), "The lamp doesn't blink, since the helper is missing. Take the drive out of use in the operating system before you pull it.", "warn"
        return book(w), f"The request isn't carried out, and {waiting} writes are still on their way. Don't pull.", "warn"
    if used == "system":
        return book(w), "The request is refused, because the server runs from this drive. Shut the server down to change it.", "warn"
    if request(w, helper=True):
        return book(w), "The lamp blinks, and all 1,000 writes are on the drive. Pull it now.", "good"
    return book(w), f"The request fails, because the drive is busy and {waiting} writes are still on their way. Stop the program first.", "warn"


WHAT_IF = what_if(
    "Stand in front of the server",
    L(novice="Choose what you do, who is using the drive, and how many writes are on their way. Only one combination makes the lamp blink. Find it.",
      standard="Choose the action, the use of the drive and the number of writes on their way. The lamp blinks only with the helper running and the program stopped.",
      expert="Outcome by removal method, iSM presence, device usage and dirty writes."),
    [("act", "What you do", [("pull at once", "pull"), ("press the button, helper running", "with"), ("press the button, no helper", "without")], 1),
     ("used", "Who uses the drive", [("a program is writing", "program"), ("the program is stopped", "stopped"), ("the operating system itself", "system")], 0),
     ("waiting", "Writes on their way", [(str(n), n) for n in (10, 50, 100, 250)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Still on its way to the drive",
    second="The button's request, or the older disk",
    good="Safe on the drive, or ready",
    warn="Lost, or the helper is missing",
    ledger={"On the drive": "good", "Still on their way": "on", "Lost": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
