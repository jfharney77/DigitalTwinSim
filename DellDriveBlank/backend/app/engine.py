"""100 parts of air, and three ways through the front of a server.

The ledger splits the air into what goes past the drives, through open slots
and through the grille. Air divides itself by how easy each way is, and a piece
of plastic is the only thing here that closes one.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DRIVES, SLOTS, THROUGH_BLANK, THROUGH_DRIVE, THROUGH_GRILLE, THROUGH_OPEN
from .leveling import L

ACT_PHASE = "easy-way"
ACT_TITLE = "Leave the blanks on the shelf, and follow the air"
INTRO = L(
    novice="A server has 24 places for drives and often only a few drives. In the empty places sit drives that aren't any: frames of plastic with nothing in them. People take them for decoration, or for a cover against dust. "
           "Watch what the air does when they are missing. The amounts on this page are a simple model and not a measurement.",
    standard="Empty drive slots are closed with a blank, a frame with no drive in it. Without it the air takes the open slots, because that is easier, and the drives get little. The shares here come from a simple model "
             "with assumed figures.",
    expert="Drive blanks as airflow management. Bypass model with assumed relative conductances, constant total flow.")


def shares(drives: int, open_slots: int, through_open: float = THROUGH_OPEN) -> tuple[float, float, float]:
    """Parts of 100: past the drives, through open slots, through the grille."""
    blanks = SLOTS - drives - open_slots
    ways = (drives * THROUGH_DRIVE + blanks * THROUGH_BLANK, open_slots * through_open, THROUGH_GRILLE)
    past, holes = (round(100 * w / sum(ways), 1) for w in ways[:2])
    return past, holes, round(100 - past - holes, 1)


def for_each(drives: int, open_slots: int, speed: float = 1, through_open: float = THROUGH_OPEN) -> float:
    """Air for one drive, in hundredths of what the fans move at their normal speed."""
    blanks = SLOTS - drives - open_slots
    return speed * 100 * THROUGH_DRIVE / (drives * THROUGH_DRIVE + blanks * THROUGH_BLANK + open_slots * through_open + THROUGH_GRILLE)


def tenths(x: float) -> str:
    """One decimal, with 6.25 read as 6.3."""
    return f"{int(x * 10 + 0.5) / 10:.1f}"


def fan_power(speed: float) -> float:
    return speed ** 3


#: What a drive gets in a full server. The makers have to make do with this, so the story takes it as enough.
ENOUGH = for_each(SLOTS, 0)
BEST = for_each(DRIVES, 0)


def book(parts: tuple[float, float, float]):
    return ledger("Where the air goes", "parts of 100", [("Past the drives", parts[0]), ("Through open slots", parts[1]), ("Through the grille", parts[2])], "All the air the fans move", "illustrative")


def _step(label: str, when: str, prose: dict[str, str], drives: int, open_slots: int, *, speed: float = 1, shelf: tuple[str, int, str] = ("empty", 0, "off"), hold: int = 3) -> dict:
    past, holes, grille = parts = shares(drives, open_slots)
    each = for_each(drives, open_slots, speed)
    enough = each >= ENOUGH
    blanks = SLOTS - drives - open_slots
    front = f"{drives} drives, {open_slots} open" if open_slots else f"{drives} drives, {blanks} blanks" if blanks else f"{drives} drives"
    text, count, tone = shelf
    looks = [
        look("slots", front, tone="warn" if open_slots else "on", cells=[("on", drives), ("warn", open_slots), ("off", blanks)]),
        look("grille", tone="second"),
        look("air-drives", f"{past:g} of 100", tone="on", fill=past / 100),
        look("air-holes", f"{holes:g} of 100" if holes else "none", tone="warn" if holes else "off", fill=holes / 100),
        look("air-grille", f"{grille:g} of 100", tone="second", fill=grille / 100),
        look("fans", "twice as fast" if speed == 2 else "normal speed", tone="warn" if speed > 1 else "off"),
        look("fan-power", f"{fan_power(speed):g} times" if speed > 1 else "normal", tone="warn" if speed > 1 else "off"),
        look("each-drive", f"{tenths(each)} parts", tone="good" if enough else "warn", fill=min(1, each / BEST)),
        look("shelf", text, tone=tone, cells=[(tone, count)]),
    ]
    lines = [line("slots", "air-drives", tone="on", weight=past / 100), line("air-drives", "fans", tone="on", weight=past / 100),
             line("grille", "air-grille", tone="second", weight=grille / 100), line("air-grille", "fans", tone="second", weight=grille / 100)]
    if holes:
        lines += [line("slots", "air-holes", tone="warn", weight=holes / 100), line("air-holes", "fans", tone="warn", weight=holes / 100)]
    lit = ["slots", "grille", "air-drives", "air-grille", "fans", "each-drive", *(["air-holes"] if holes else []), *(["shelf"] if count else []), *(["fan-power"] if speed > 1 else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("air for each drive", f"{tenths(each)} parts"), readout("power for the fans", f"{fan_power(speed):g} times normal" if speed > 1 else "normal")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "The front of a server, and fans behind it", dict(
            novice="A server is a flat computer in a cabinet. On its front are 24 slots side by side, each for one drive. Farther back sit fans. They pull air from the room through everything at the front and blow it out at the "
                   "back, and on its way the air cools the drives.",
            standard="24 drive slots at the front, and fans behind them that pull the room's air through the front. On its way the air cools the drives.",
            expert="24-bay front, pull-through cooling."),
             when="any server", lit=["slots", "fans"], looks=[look("slots", "24 slots", tone="off"), look("fans", "pull air in", tone="off")]),
        step(L, SETUP, "A drive that isn't one", dict(
            novice="This server was bought with eight drives. In the other 16 slots are blanks, light frames of plastic that look like drives from the front. They have no plug, no lamp and nothing inside. If one pulls one out, nothing "
                   "seems to happen.",
            standard="Eight slots hold drives and 16 hold blanks: plastic frames the size of a drive, with nothing in them and no connection to the server.",
            expert="8 drives, 16 blanks. Passive parts, no electrical contact."),
             when="the day it arrives", lit=["slots", "shelf"], looks=[look("slots", "8 drives, 16 blanks", tone="on", cells=[("on", DRIVES), ("off", SLOTS - DRIVES)]), look("shelf", "empty", tone="off")]),
        _step("A full server, for comparison", "another machine", dict(
            novice="First a server with all 24 drives. The air has two ways: past the drives, in yellow, and through the grille above them, in blue. Each drive gets about three of a hundred parts. That has to be enough, since the "
                   "server is sold this way too.",
            standard="With 24 drives, 75 of 100 parts of the air go past them and 25 through the grille. Each drive gets 3.1 parts, and that has to be enough.",
            expert="24 drives: 75/25, 3.1 per drive. Taken as the required minimum."), SLOTS, 0),
        _step("Eight drives, 16 blanks", "this machine", dict(
            novice="Now our server with eight drives. The blanks close the other 16 slots, so the air can't go there. Half of it passes the eight drives and half takes the grille. Each drive gets twice as much as in the "
                   "full server.",
            standard="The 16 blanks let nothing through. 50 parts go past the eight drives and 50 through the grille. Each drive has 6.3 parts, twice as much as in a full server.",
            expert="8 drives plus blanks: 50/50, 6.3 per drive."), DRIVES, 0),
        _step("The blanks stay on the shelf", "after a repair", dict(
            novice="Somebody has taken out all the blanks and left them on the shelf. 16 slots are open. Air goes where it is easy, and through an empty hole it is much easier than past a drive. So 80 of 100 parts take the holes. "
                   "The eight drives beside them get a tenth of the air together, a fifth of what they had.",
            standard="Without the blanks, 16 open slots draw 80 of 100 parts. The drives share 10, which is 1.3 for each and a fifth of what it was. Nothing was added to the server and nothing is broken. Only 16 pieces of plastic "
                     "are missing.",
            expert="16 open bays take 80% as bypass. 1.3 per drive, down 5x, with no component changed."), DRIVES, SLOTS - DRIVES, shelf=("16 blanks", 16, "off"), hold=5),
        _step("The fans turn twice as fast", "ten minutes later", dict(
            novice="The server feels that something is getting warm and lets its fans turn twice as fast. That needs about eight times the power, and it is loud. Still, four fifths of the air goes through the holes. Each drive has 2.5 parts "
                   "now, less than in a full server. This is the price of leaving out something that seems to do nothing.",
            standard="The fans turn twice as fast for about eight times the power. The shares don't change, so 80 of 100 parts still go through the holes. Each drive gets 2.5 parts, less than half of what it had with the blanks.",
            expert="2x RPM, about 8x fan power, same split. 2.5 per drive, still below the full-server 3.1."), DRIVES, SLOTS - DRIVES, speed=2, shelf=("16 blanks", 16, "off"), hold=4),
        _step("The blanks are back, and one drive is out", "the next week", dict(
            novice="The blanks are in again. Somebody is changing a drive, so one slot stands open for a moment. That one hole takes a fifth of the air, and the other drives still have plenty. One open slot for a short time is no "
                   "disaster. All of them for months is something else.",
            standard="With the blanks back, one drive is out for a change. The single open slot takes 21 parts, and the seven other drives still have 5.3 each. Dell names no time limit for this on the pages read.",
            expert="One bay open during a swap: 21% bypass, 5.3 per drive. Tolerable, and brief."), DRIVES - 1, 1, shelf=("old drive", 1, "on")),
    ])


def _answer(drives: int, missing: str, through_open: int):
    empty = SLOTS - drives
    open_slots = {"none": 0, "one": min(1, empty), "half": empty // 2, "all": empty}[missing]
    parts = shares(drives, open_slots, through_open)
    each, best = for_each(drives, open_slots, through_open=through_open), for_each(drives, 0)
    if not empty:
        said, tone = f"There is no empty slot, so nothing can be left open. Each drive gets {tenths(each)} parts.", "good"
    elif not open_slots:
        said, tone = f"Every empty slot is closed, and each drive gets {tenths(each)} parts.", "good"
    else:
        what = "1 open slot takes" if open_slots == 1 else f"{open_slots} open slots take"
        said = f"{what} {parts[1]:g} of 100 parts. Each drive gets {tenths(each)}, which is {100 * each / best:.0f}% of what it would get with every blank in."
        tone = "good" if each >= ENOUGH else "warn"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Fill the slots your way",
    L(novice="Choose how many drives the server has and how many of the blanks are missing. The third choice is a figure nobody has published: how much easier the air gets through an open slot than past a drive. Look how little it "
             "changes the story.",
      standard="Choose the drives, the missing blanks and the assumed ease of an open slot. Whatever is assumed, an open slot never helps a drive. The fewer drives there are, the more the blanks matter.",
      expert="Bypass model: drives, open bays, and the assumed conductance ratio."),
    [("drives", "Drives in the server", [(str(n), n) for n in (2, 7, 8, 12, 16, 20, 24)], 2),
     ("missing", "Blanks missing", [("none", "none"), ("one", "one"), ("half", "half"), ("all", "all")], 3),
     ("ease", "An open slot passes", [(f"{n} times a drive's air", n) for n in (2, 4, 8)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Drives, and the air past them",
    second="The air through the grille",
    good="Enough air for each drive",
    warn="Open slots, and what comes of them",
    off="Blanks, and fans at normal speed",
    ledger={"Past the drives": "on", "Through open slots": "warn", "Through the grille": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
