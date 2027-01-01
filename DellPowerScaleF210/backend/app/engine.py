"""Up to eight boxes of 60 TB, and how much of them is set aside in case one fails.

The ledger splits the 480 TB that fit in the rack into room for files, room set aside
and places that are still empty. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FEWEST, FEWEST_FOR_TWO, NODE_TB, PLACES, PROTECTION_PIECES, WIDEST_SET
from .leveling import L

ACT_PHASE = "grow"
ACT_TITLE = "Add boxes one by one, and watch what is set aside"
INTRO = L(
    novice="A company keeps its files on a group of equal boxes that work as one. So that nothing is lost when a box dies, some of the room is set aside for spare pieces. Watch how much that is "
           "with three boxes, and guess what happens when a fourth arrives.",
    standard="A PowerScale cluster sets room aside so that a box can fail without losing a file. With three F210 boxes that is a third of all the room. A fourth box adds nothing to it, so its whole "
             "capacity is there for files.",
    expert="F210 at +2d:1n: protection overhead is one node's worth from 3 to 9 nodes, so 33% falls to 11%.")

FULL_RACK_TB = PLACES * NODE_TB


def possible(boxes: int, failures: int) -> bool:
    """Whether Dell's table has an entry for this many boxes at the level that stands ``failures`` boxes failing."""
    return boxes >= (FEWEST if failures == 1 else FEWEST_FOR_TWO)


def share(boxes: int, failures: int = 1) -> float:
    """The part of the raw room that protection takes. Two pieces of every set, and the set has two pieces a box
    at the one-box level and one a box at the two-box level."""
    if not possible(boxes, failures):
        raise ValueError(f"no layout for {boxes} boxes and {failures} failures")
    return PROTECTION_PIECES / min(boxes * (2 if failures == 1 else 1), WIDEST_SET)


def split(boxes: int, failures: int = 1, size: float = NODE_TB) -> tuple[float, float]:
    """TB for files and TB set aside."""
    aside = round(boxes * size * share(boxes, failures), 1)
    return round(boxes * size - aside, 1), aside


def book(boxes: int, failures: int = 1):
    files, aside = split(boxes, failures)
    return ledger("The rack's 480 TB", "TB", [("Room for files", files), ("Set aside for a failure", aside), ("Not bought yet", FULL_RACK_TB - files - aside)], "Eight full places", "arithmetic")


def per_box(boxes: int, aside: float) -> list[int]:
    """The set-aside in whole TB, shared out over the boxes as evenly as it goes."""
    whole = round(aside)
    return [whole // boxes + (1 if i < whole % boxes else 0) for i in range(boxes)]


def _percent(x: float) -> str:
    return f"{100 * x:.1f}".rstrip("0").rstrip(".") + "%" if abs(100 * x - round(100 * x)) > 0.45 else f"{100 * x:.0f}%"


def _step(label: str, when: str, prose: dict[str, str], boxes: int, failures: int = 1, *, new: tuple[int, ...] = (), dead: int = 0, hold: int = 3) -> dict:
    files, aside = split(boxes, failures)
    bands = per_box(boxes, aside)
    part = share(boxes, failures)
    looks = []
    for i in range(1, PLACES + 1):
        if i > boxes:
            looks.append(look(f"box-{i}", "empty place", tone="off", cells=[("off", NODE_TB)]))
        elif i == dead:
            looks.append(look(f"box-{i}", "failed", tone="warn", cells=[("off", NODE_TB)]))
        else:
            looks.append(look(f"box-{i}", "new" if i in new else f"{NODE_TB} TB", tone="good" if i in new else "second", cells=[("on", bands[i - 1]), ("second", NODE_TB - bands[i - 1])]))
    worth = round(aside / NODE_TB)
    looks += [
        *[look(f"aside-{n}", f"{NODE_TB} TB" if worth >= n else "none", tone="on" if worth >= n else "off", cells=[("on" if worth >= n else "off", NODE_TB)]) for n in (1, 2)],
        look("share", _percent(part), tone="on", fill=part),
        look("room", f"{files:.0f} TB", tone="second", fill=files / FULL_RACK_TB),
        look("stands", "one used up" if dead else "1 box failing" if failures == 1 else "2 boxes failing", tone="warn" if dead else "good"),
        look("files", "all there" if dead else "", tone="good" if dead else "second"),
        look("network", "", tone="second"),
        look("bought", f"{boxes} of {PLACES}", tone="second"),
    ]
    alive = [i for i in range(1, boxes + 1) if i != dead]
    if dead:
        lines = [*[line(f"box-{i}", "network", tone="second") for i in alive], line("network", "files", tone="good")]
    else:
        lines = [line("files", "network", tone="second"), *[line("network", f"box-{i}", tone="good" if i in new else "second") for i in alive]]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[*[f"box-{i}" for i in range(1, boxes + 1)], *[f"aside-{n}" for n in (1, 2) if worth >= n], "share", "room", "stands", "files", "network", "bought"],
                looks=looks, lines=lines, hold=hold, book=book(boxes, failures),
                readouts=[readout("set aside", f"{aside:.0f} TB"), readout("bought for each TB of files", f"{boxes * NODE_TB / files:.2f} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Equal boxes that act as one", dict(
            novice="Each of these boxes is a computer with four fast drives, as flat as a pizza box. On its own it would be a small file store. Joined by a network, several of them look like one big "
                   "folder to the people who use it. Three is the smallest number that Dell allows.",
            standard="An F210 is one rack unit high and holds four fast drives, here 60 TB. At least three of them, joined by a network, act as one large file store.",
            expert="F210: 1U, 4 × NVMe, 60 TB raw here. Three-node minimum."),
             when="before the start", lit=["box-1", "box-2", "box-3", "network"],
             looks=[*[look(f"box-{i}", "60 TB", tone="second", cells=[("second", NODE_TB)]) for i in (1, 2, 3)], look("network", "", tone="second")],
             lines=[line("network", f"box-{i}", tone="second") for i in (1, 2, 3)]),
        step(L, SETUP, "A file is cut up, with spares", dict(
            novice="A file is cut into pieces, and the pieces go to different boxes. Two spare pieces are worked out and stored with them. If a box dies, the missing pieces can be worked out again from "
                   "the ones that are left. With three boxes a set is four pieces of the file and two spares.",
            standard="Every file is cut into pieces that are spread over all the boxes, and two spare pieces are calculated for each set. With three boxes a set is four pieces and two spares, so a "
                     "third of the room goes to spares.",
            expert="4+2 at three nodes, two units per node: +2d:1n."),
             when="the first file", lit=["files", "network", "box-1", "box-2", "box-3"],
             looks=[look("files", "4 + 2", tone="second"), look("network", "", tone="second"), *[look(f"box-{i}", "2 pieces", tone="second") for i in (1, 2, 3)]],
             lines=[line("files", "network", tone="second", weight=0.7), *[line("network", f"box-{i}", tone="second") for i in (1, 2, 3)]]),
        _step("Three boxes, the smallest cluster", "January", dict(
            novice="Three boxes hold 180 terabytes, and 60 of them are set aside for spares. That is as much as one whole box. The spares are drawn in yellow at the top of each box. In truth they are "
                   "scattered over the drives. The owner paid for three boxes and gets two to use.",
            standard="Three boxes, 180 TB. A third, 60 TB, is set aside, which is exactly one box's worth. It is drawn as a yellow band in every box. On the real drives it is spread out.",
            expert="3 nodes, 4+2: 60 of 180 TB protection, 33%."), 3),
        _step("One of the three fails", "March", dict(
            novice="Box 2 dies. Every file can still be read, because the other two boxes hold enough pieces to work out what is missing. This is what the yellow was for. Until the box is replaced there "
                   "is nothing left for a second failure, and with only two boxes standing there is no third to take over the work.",
            standard="Box 2 fails, and every file stays readable from the pieces in the other two. That is what the 60 TB are for. Until box 2 is replaced, a second failure could lose files.",
            expert="Node loss at 4+2: reads by reconstruction. No node left to rebuild onto below the three-node minimum."), 3, dead=2),
        _step("A fourth box comes in", "June", dict(
            novice="The dead box has been replaced, and a fourth one is pushed in. The yellow band gets thinner in every box, and its total doesn't change: 60 terabytes, still one box's worth. So "
                   "the room for files grows by 60 terabytes, as much as the whole new box holds.",
            standard="A fourth box, 240 TB in all. The set-aside is still 60 TB, now a quarter and spread more thinly. The room for files goes from 120 to 180 TB: the entire new box.",
            expert="6+2 at four nodes: 25%. Protection stays at 60 TB, usable +60."), 4, new=(4,), hold=5),
        _step("A fifth, and the same again", "October", dict(
            novice="The fifth box does the same. The set-aside stays at 60 terabytes, and the files get another 60. The first three boxes gave 120 terabytes together. Each one since then has given 60 by itself.",
            standard="Five boxes, 300 TB. The set-aside is still 60 TB, now a fifth. The new box is again all for files.",
            expert="8+2 at five nodes: 20%. Usable 240 TB."), 5, new=(5,)),
        _step("Now two boxes may fail", "the next year", dict(
            novice="The owner has become careful and wants to survive two dead boxes at once. No box is added, yet the set-aside doubles to 120 terabytes, and the files lose 60. What is set aside depends on "
                   "how many failures you want to stand, and hardly on how many boxes you own. With three or four boxes Dell's table doesn't offer this at all.",
            standard="With the level that stands two boxes failing, the same five boxes set 120 TB aside, 40%. The size of the set-aside follows the number of failures. Dell's table has no such layout for "
                     "three or four boxes.",
            expert="+2n at five nodes: 3+2, 40%. Not offered at 3 or 4 nodes."), 5, 2, hold=4),
        _step("Back to one, and the rack is full", "two years later", dict(
            novice="The owner goes back to the first level and fills all eight places. The set-aside is 60 terabytes once more, an eighth of the whole. It stays that way up to nine boxes. From the "
                   "tenth on it grows again. And many tiny files need more spares than this drawing shows.",
            standard="Eight boxes at the first level: 420 TB for files and 60 set aside, 12.5%. The rule holds up to nine boxes, 11%. After that the share stays at 11% and the set-aside grows again. Many "
                     "small files take more than this.",
            expert="14+2 at eight: 12.5%. The stripe tops out at 16+2, nine nodes, 11%. Small files mirror and cost more."), 8, new=(6, 7, 8), hold=4),
    ])


def _tb(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


def _answer(boxes: int, failures: int, size: int):
    raw, places = boxes * size, max(PLACES, boxes)
    title, total = f"A rack with {places} places", "All places, filled with such boxes"
    empty = (places - boxes) * size
    if not possible(boxes, failures):
        made = ledger(title, "TB", [("Room for files", 0), ("Set aside for a failure", 0), ("Not bought yet", empty), ("No layout at this level", raw)], total, "arithmetic")
        return made, f"Dell's table has no layout that stands two failures with {boxes} boxes. It starts at {FEWEST_FOR_TWO}.", "warn"
    files, aside = split(boxes, failures, size)
    made = ledger(title, "TB", [("Room for files", files), ("Set aside for a failure", aside), ("Not bought yet", empty), ("No layout at this level", 0)], total, "arithmetic")
    worth = aside / size
    boxful = "exactly one box's worth" if abs(worth - 1) < 0.01 else f"{_tb(worth)} boxes' worth"
    return made, f"{_tb(files)} TB for files and {_tb(aside)} TB set aside, {boxful} and {_percent(share(boxes, failures))} of what was bought.", "good" if worth < 1.01 else "second"


WHAT_IF = what_if(
    "Fill the rack yourself",
    L(novice="Choose how many boxes, how large each is, and how many may fail at once. Look for the number of boxes at which the set-aside starts to grow again.",
      standard="Choose the number of boxes, their size and how many may fail at once. The set-aside is one box's worth up to nine boxes, and grows from the tenth on.",
      expert="Overhead by node count at +2d:1n and +2n; the stripe tops out at nine nodes."),
    [("boxes", "Boxes", [(str(n), n) for n in range(FEWEST, 11)], 1),
     ("failures", "Boxes that may fail at once", [("One", 1), ("Two", 2)], 0),
     ("size", "Room in each box", [("15 TB", 15), ("30 TB", 30), ("60 TB", 60)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Set aside for a failure",
    second="Room for files, and the boxes that hold it",
    good="New, or safe",
    warn="Failed, or protection used up or missing",
    off="Not bought yet, or not there",
    ledger={"Room for files": "second", "Set aside for a failure": "on", "Not bought yet": "off", "No layout at this level": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
