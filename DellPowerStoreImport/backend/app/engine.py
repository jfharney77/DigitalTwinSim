"""10 TB in two houses: what is only in the old one, the same in both, only in the new one.

As long as new writes go to both, nothing is ever only on the new system. That is
the way back, and the last button gives it up.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CELL_TB, HALFWAY_TB, VOLUME_TB, WRITTEN_TB
from .leveling import L

ACT_PHASE = "both-ways"
ACT_TITLE = "Move 10 TB while people work on it"
CELLS = round(VOLUME_TB / CELL_TB)

INTRO = L(
    novice="A company has bought a new storage system, and everything is still on the old one. Copying it takes days, and people go on working all the while. Dell's import sends the servers to the new system first and copies "
           "behind their backs. And everything new is also written to the old system, though that one will soon be thrown away. Find out what this is good for.",
    standard="PowerStore's import turns the servers to the new system at once, copies the old data in the background and passes every new write back to the old system. So the old one stays as good as the new one, and one can turn "
             "back without losing anything, until somebody presses the last button.",
    expert="PowerStore block import: path flip first, background copy, write forwarding to the source for rollback, then cutover.")


def standing(copied: float, written: float, *, passed_back: bool = True, pressed: bool = False) -> tuple[float, float, float]:
    """TB only on the old system, the same on both, only on the new one.

    New writes are taken to fall on what has been copied already. They stay the same on
    both while they are passed back, and not after the button."""
    if pressed:
        copied = VOLUME_TB
    alone = 0 if passed_back and not pressed else min(written, copied)
    return VOLUME_TB - copied, copied - alone, alone


def ready(parts: tuple[float, float, float]) -> bool:
    """The button may be pressed: nothing is only on the old system."""
    return parts[0] == 0


def book(parts: tuple[float, float, float]):
    return ledger("Where the newest 10 TB are", "TB", list(zip(("Only on the old system", "The same on both", "Only on the new system"), parts)), "The whole volume", "arithmetic")


def _n(tb: float) -> int:
    return round(tb / CELL_TB)


def _step(label: str, when: str, parts: tuple[float, float, float], prose: dict[str, str], *, old: str, new: str, copy: tuple[str, str], back: tuple[str, str], button: tuple[str, str], way: tuple[str, str], copying: bool = False,
          home: bool = False, work: str = "work on the new system", hold: int = 3) -> dict:
    """``home`` is the servers back on the old system."""
    only_old, both, only_new = parts
    over = way[0] == "shut"
    lines = [line("servers", "old" if home else "new", tone="on", weight=0.8)]
    if copying:
        lines += [line("old", "copy", tone="second", weight=0.8), line("copy", "new", tone="second", weight=0.8)]
    if back[1] == "good":
        lines += [line("new", "back", tone="good", weight=0.3), line("back", "old", tone="good", weight=0.3)]
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(parts), lines=lines, lit=["servers", "old", "new", "copy", "back", "button", "way"],
                looks=[look("servers", work),
                       look("old", old, tone="off" if over else "second" if only_old else "good", cells=[("good", _n(both)), ("second", _n(only_old)), ("off", _n(only_new))]),
                       look("new", new, tone="off" if home else "on" if only_new else "good" if both else "off", cells=[("good", _n(both)), ("on", _n(only_new)), ("off", _n(only_old))]),
                       look("copy", copy[0], tone=copy[1], fill=(VOLUME_TB - only_old) / VOLUME_TB), look("back", back[0], tone=back[1]), look("button", button[0], tone=button[1]), look("way", way[0], tone=way[1])],
                readouts=[readout("lost by turning back", "no way back" if over else "nothing"), readout("room in use", f"{VOLUME_TB + both + only_new:g} TB")])


def simulate() -> list[IdeaState]:
    passed, dark = ("every new write", "good"), ("dark", "off")
    free = ("open", "good")
    return number([
        step(L, SETUP, "Everything is on the old system", dict(
            novice="On the left is the old storage system, a big box full of disks. On it lies a volume, which is like one very large disk, with 10 TB that the whole company works with. The servers at the top read and write on it all "
                   "day. On the right stands the new system, a Dell PowerStore. It is empty.",
            standard="A volume of 10 TB lies on an old storage system, and the servers work with it day and night. Beside it stands a new PowerStore, still empty.",
            expert="10 TB source volume, hosts active. Target PowerStore empty."),
             when="the day before", lit=["servers", "old", "new"], looks=[look("old", "10 TB", tone="second", cells=[("second", CELLS)]), look("new", "empty", tone="off", cells=[("off", CELLS)]), look("servers", "work on the old system")],
             lines=[line("servers", "old", tone="on", weight=0.8)]),
        step(L, SETUP, "One wants to move, and nobody may notice", dict(
            novice="One could stop everything on a Friday evening, copy all weekend and hope. But a copy of this size takes long, and what was copied in the morning is out of date by noon. So the two systems are connected, and a small "
                   "helper program is put on every server. It may need a restart, which one does on a quiet evening.",
            standard="A copy is out of date as soon as somebody writes. So the two systems are connected to each other, and each server gets a helper program that can turn its path to the storage. Installing it may take a restart.",
            expert="Import connection between arrays, host plug-in installed, possibly with a reboot."),
             when="the evening before", lit=["servers", "copy", "back", "button"], looks=[look("copy", "not begun", tone="off"), look("button", "dark", tone="off")]),
        _step("The servers move first", "day 1, 08:00", standing(0, 0), dict(
            novice="The first thing that moves is not the data but the servers. They now talk to the new system, though there is nothing on it. If they ask for something, it fetches it from the old one. The copying begins behind it. "
                   "People at their desks notice nothing.",
            standard="The servers' paths are turned to the PowerStore before anything has been copied. What it doesn't have yet it fetches from the old system, and the copy starts in the background.",
            expert="Path flip to PowerStore, then background copy from zero."),
              old="10 TB only here", new="still empty", copy=("0 of 10 TB", "second"), back=passed, button=dark, way=free, copying=True),
        _step("Half of it has been copied", "day 2", standing(HALFWAY_TB, WRITTEN_TB), dict(
            novice="Half has arrived, in green on both sides. People have been writing all the time. Every new piece goes to the new system, which passes it on to the old one, along the thin green line. The old system is still worked "
                   "on, and doesn't even know that it is leaving.",
            standard="Half of the volume is on both systems. Whatever is written anew goes to the PowerStore and is passed on to the old system as well, so the green half is the same on both at every moment.",
            expert="5 of 10 TB synchronized; host writes land on the target and are forwarded to the source."),
              old="5 TB only here", new="5 TB", copy=("5 of 10 TB", "second"), back=passed, button=dark, way=free, copying=True),
        _step("Both are equal, and the button lights up", "day 3", standing(VOLUME_TB, WRITTEN_TB), dict(
            novice="Everything has been copied. Now the last button lights up. One may press it, but nobody has to. For as long as it isn't pressed, the old system gets every new piece as well.",
            standard="Both hold the same 10 TB. Dell calls this state ready for cutover. Only now can the last button be pressed, and it can wait.",
            expert="State Ready For Cutover, forwarding still on."),
              old="as good as new", new="all 10 TB", copy=("10 of 10 TB", "good"), back=passed, button=("lit", "good"), way=free),
        _step("Three days of work later", "day 6", standing(VOLUME_TB, WRITTEN_TB), dict(
            novice="Three days have gone by. The company has written 1 TB of new things, all of it on the new system. And the old one has them too. Nothing is missing there, not one letter from this morning. That is why everything is "
                   "written twice. If the new system shows a fault today, one goes home and has lost nothing.",
            standard="In three days 1 TB has been written anew, and it is on both systems, because every write was passed back. The old system isn't a memory of last Monday. It is as good as the new one today.",
            expert="1 TB of new host writes, mirrored to the source. Rollback point is now, not day 1."),
              old="has the new 1 TB too", new="all 10 TB", work="have written 1 TB more on the new system", copy=("10 of 10 TB", "good"), back=passed, button=("lit", "good"), way=free, hold=5),
        _step("One could turn back now", "day 6, if something is wrong", standing(0, 0), dict(
            novice="Suppose that a program gets on badly with the new system. One presses cancel. The servers go back to the old system and find everything there, with the work of the last three days. The copy on the new system is "
                   "removed. One is where one was a week ago, and has lost only the week's copying.",
            standard="If something is wrong, one cancels. The servers' paths turn back to the old system, which has everything, the last three days included. What was copied to the PowerStore is removed, and the import can start "
                     "again another day.",
            expert="Cancel: active paths back to the source, no data loss, target copy discarded."),
              old="has everything", new="removed", copy=("canceled", "off"), back=("ended", "off"), button=dark, way=("used", "good"), home=True, work="work on the old system again"),
        _step("The button is pressed", "day 7, if all is well", standing(VOLUME_TB, WRITTEN_TB, pressed=True), dict(
            novice="All is well, and somebody presses the button. From now on the old system hears nothing more. A day later 1 TB has been written that only the new system has. Whoever went back now would lose it. That is the price of "
                   "getting rid of the old box: one has to give up the way back, and nobody can say which day is the right one.",
            standard="After the cutover nothing is passed back any more. A day later 1 TB is only on the PowerStore, and the old system grows older with every hour. There is no way back. Without this step the old system could never be "
                     "switched off.",
            expert="Cutover: forwarding stops, source paths removed, no rollback. 1 TB diverged after a day."),
              old="1 TB out of date", new="1 TB only here", copy=("finished", "off"), back=("ended", "off"), button=("pressed", "warn"), way=("shut", "warn"), hold=4),
    ])


STAGES = {"half": (HALFWAY_TB, False), "equal": (VOLUME_TB, False), "pressed": (VOLUME_TB, True)}


def _answer(stage: str, written: int, passed_back: bool):
    copied, pressed = STAGES[stage]
    parts = standing(copied, written, passed_back=passed_back, pressed=pressed)
    lost = parts[2]
    if pressed:
        said = f"There is no way back any more{f', and the old system lacks {lost:g} TB of new work' if lost else ', though both still happen to be equal'}."
        tone = "warn"
    elif lost:
        said, tone = f"One could go back to the old system, but {lost:g} TB of new work would be missing there.", "warn"
    elif passed_back:
        said, tone = f"One can turn back and loses nothing{f', for the {written} TB written anew are on both' if written else ''}. " + ("The button is lit." if ready(parts) else "The button is still dark."), "good"
    else:
        said, tone = "One loses nothing by turning back, because nobody has written anything yet.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Turn back, and count what is missing",
    L(novice="Choose how far the move has come and how much people have written since. Then switch off the passing back of writes, which Dell's import never does, and see what it was good for.",
      standard="Choose the stage, what has been written since, and whether writes are passed back. An import without passing back doesn't exist here. It is in the menu for comparison, as a plain copy would behave.",
      expert="Divergence by stage and write volume, with and without write forwarding. The latter is hypothetical."),
    [("stage", "How far", [("half is copied", "half"), ("everything is copied", "equal"), ("the button has been pressed", "pressed")], 1),
     ("written", "Written since", [("nothing", 0), ("1 TB", 1), ("2 TB", 2), ("4 TB", 4)], 1),
     ("passed", "New writes passed back", [("yes, as Dell does", True), ("no, for comparison", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The servers' work, and what only the new has",
    second="Only on the old system, and being copied",
    good="The same on both, and the way back",
    warn="No way back",
    off="Empty, out of date or ended",
    ledger={"Only on the old system": "second", "The same on both": "good", "Only on the new system": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
