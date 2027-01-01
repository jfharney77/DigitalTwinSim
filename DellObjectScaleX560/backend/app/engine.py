"""The same 24 nodes in one, two, three and four buildings: how much of the disk holds data.

Inside a building, 12 pieces of 16 are data. Against the loss of a building, two
sites keep whole copies, and from three on each keeps the others' data mixed
together, in the space of one.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import NODE_TB, NODES, PIECES, RAW_TB, SPARE_PIECES
from .leveling import L

ACT_PHASE = "spread"
ACT_TITLE = "The same 24 boxes of disks, in one building, then two, three and four"
INTRO = L(
    novice="Suppose you keep a company's files safe from fire by storing them in two buildings. Everything is there twice, so half of the disks are spent on copies. Now spread the same disks over "
           "three buildings, still safe from a fire in any one. You would expect to lose more room. You gain some. This page shows the trick, which is no harder than adding two numbers.",
    standard="Two sites need a full copy of everything, so 2,304 TB of disk hold 864 TB of data. With three sites each one keeps the other two's data mixed together in the space of one, and the same "
             "disks hold 1,152. The price comes on the day a site is lost, when its data has to be worked out from the others.",
    expert="Geo-replication with XOR: overhead 2.67 at two sites, 2.00 at three, 1.77 at four. Reads of a lost site need decoding.")

BUILDINGS = ("a", "b", "c", "d")
SQUARE_TB = 12
#: Squares in one building's grid: room for all 24 nodes.
SQUARES = RAW_TB // SQUARE_TB


def split(sites: int, mixed: bool = True, even: bool = True) -> tuple[float, float, float, float]:
    """TB of data, of protection inside the buildings, of protection between them, and of disk that stays empty."""
    if sites == 1:
        share = 1.0                      # nothing kept elsewhere
    elif not mixed:
        share = float(sites)             # a whole copy in every building
    elif even:
        share = 1 + 1 / (sites - 1)      # the others' data, mixed into the space of one
    else:
        share = 2.0                      # written in one place: whole copies, nothing to mix
    kept = RAW_TB / share if even or not mixed or sites == 1 else RAW_TB / sites
    data = kept * PIECES / (PIECES + SPARE_PIECES)
    between = kept * (share - 1)
    return data, kept - data, between, RAW_TB - kept - between


def book(data: float, inside: float, between: float, other: float = 0, other_label: str = "Burnt with a building"):
    return ledger("What the disks are spent on", "TB",
                  [("Your data", round(data)), ("Protection inside each building", round(inside)), ("Protection against losing a building", round(between)), (other_label, round(other))],
                  "All the disks that were bought", "arithmetic")


def squares(data: float, inside: float, between: float, sites: int) -> list[tuple[str, int]]:
    """One building's share, in whole squares that add up to its disks."""
    whole = SQUARES // sites
    a, b = round(data / sites / SQUARE_TB), round(inside / sites / SQUARE_TB)
    return [("second", a), ("good", b), ("on", whole - a - b)]


def short_after_a_fire(sites: int) -> float:
    """TB of disk missing to keep the same data safe in one building fewer."""
    data = split(sites)[0]
    overhead = RAW_TB / split(sites - 1)[0]
    return data * overhead - RAW_TB * (sites - 1) / sites


def _step(label: str, when: str, sites: int, prose: dict[str, str], lines=(), burnt: bool = False, hold: int = 3) -> dict:
    data, inside, between, _ = split(sites)
    cells = squares(data, inside, between, sites)
    left = (sites - 1) / sites if burnt else 1
    now = (data * left, inside * left, between * left, RAW_TB * (1 - left))
    looks = []
    for i, b in enumerate(BUILDINGS):
        if i >= sites:
            looks.append(look(f"building-{b}", "not used", tone="off"))
        elif burnt and i == sites - 1:
            looks.append(look(f"building-{b}", "burnt down", tone="warn", cells=[("warn", SQUARES // sites)]))
        else:
            looks.append(look(f"building-{b}", f"{NODES // sites} nodes", tone="second", cells=cells))
    looks += [look("your-data", f"{now[0]:,.0f} TB", tone="second", fill=now[0] / RAW_TB), look("inside", f"{now[1]:,.0f} TB", tone="good", fill=now[1] / RAW_TB),
              look("between", f"{now[2]:,.0f} TB", tone="on" if between else "off", fill=now[2] / RAW_TB)]
    lit = [*[f"building-{b}" for b in BUILDINGS[:sites]], "your-data", *(["between"] if sites > 1 else [])]
    notes = [readout("data that is safe", f"{data:,.0f} TB"), readout("disk bought for each TB of it", f"{RAW_TB / data:.2f} TB")]
    if burnt:
        notes = [readout("data that can still be read", f"{data:,.0f} TB"), readout("disk missing to be safe again", f"{short_after_a_fire(sites):,.0f} TB")]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=list(lines), hold=hold, book=book(*now), readouts=notes)


def _to(target: str, *sources: str, label: str = "") -> list:
    return [line(f"building-{s}", f"building-{target}", label if i == 0 else "", tone="on", weight=0.35) for i, s in enumerate(sources)]


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One box of disks", dict(
            novice="At the bottom right is one X560 node: a flat box with up to 24 disks, a small computer to run them, network sockets and two power supplies. This one has 96 TB of disk. "
                   "The company has 24 of them.",
            standard="An X560 node is a 2U server full of disks. This one has 96 TB, and the story has 24 of them: 2,304 TB of raw disk.",
            expert="X560 node, 2U, 96 TB raw here. 24 nodes, 2,304 TB."),
             when="delivery", lit=["node", "disks", "cache-drive", "processor", "network", "supplies"], looks=[look("disks", "24 × 4 TB", tone="second", cells=[("second", 24)])]),
        step(L, SETUP, "Safe from a broken disk", dict(
            novice="Disks break, so nothing is kept whole. Each piece of data is cut into twelve parts, and four more are worked out from them and stored on other disks. Any twelve of the sixteen "
                   "are enough. That is why a quarter of the disks, in green, is spent on protection in every building.",
            standard="Inside a building, data is cut into 12 pieces and 4 more are computed. Any 12 of the 16 give it back. A quarter of the disk goes on that, wherever the nodes stand.",
            expert="12+4 erasure coding within the site: overhead 1.33."),
             when="delivery", lit=["disks", "your-data", "inside"],
             looks=[look("disks", "12 and 4 of 16", tone="good", cells=[("second", 18), ("good", 6)]), look("your-data", "12 of 16", tone="second", fill=0.75), look("inside", "4 of 16", tone="good", fill=0.25)]),
        _step("Everything in one building", "first plan", 1, dict(
            novice="All 24 boxes stand in building A. Each small square is 12 TB of disk. Blue is the company's data and green is the protection against broken disks. It holds the most this way. "
                   "If the building burns, everything is gone.",
            standard="24 nodes in one building hold 1,728 TB, in blue, with 576 TB of protection, in green. No plan holds more, and one fire ends it.",
            expert="One site: 1,728 TB usable, overhead 1.33, no site protection.")),
        _step("Two buildings, everything twice", "second plan", 2, dict(
            novice="Half of the boxes move to building B. Each building takes in half of the new data and sends a full copy to the other. The copies are the yellow squares. Now a fire is no disaster, and half "
                   "of all the disk is copies. The company's data has shrunk to 864 TB.",
            standard="12 nodes in each of two buildings, and each keeps a full copy of the other, in yellow. A fire can take one. The price is half of everything: 864 TB of data.",
            expert="Two sites, full copies: 864 TB, overhead 2.67."), [*_to("b", "a", label="copy"), *_to("a", "b")]),
        _step("A third building makes room", "third plan", 3, dict(
            novice="Now three buildings with eight boxes each. C receives a copy from A and one from B. It does not keep both. It adds them together, like 5 and 3, and keeps only the 8. If A burns "
                   "down, 8 minus 3 gives back the 5. A and B do the same for the other two. So the yellow part shrinks, and 1,152 TB of data fit on the same disks.",
            standard="Eight nodes in each of three buildings. C gets a copy from A and one from B and keeps only the two mixed together, in the space of one. If A is lost, the mix and B's own data "
                     "give it back. Each building does this for the other two. Data rises from 864 to 1,152 TB with no new disk.",
            expert="Three sites with XOR of the two incoming copies: 1,152 TB, overhead 2.00."), _to("c", "a", "b", label="copy"), hold=5),
        _step("A fourth makes a little more", "fourth plan", 4, dict(
            novice="With four buildings, each keeps the other three added together. The data grows to 1,296 TB. Each new building helps less than the one before.",
            standard="Six nodes in each of four buildings, each keeping the other three mixed. 1,296 TB of data, 144 more than with three. The gain gets smaller each time.",
            expert="Four sites: 1,296 TB, overhead 1.77. Diminishing returns."), _to("d", "a", "b", "c", label="copy")),
        _step("One of the four burns down", "a year later", 4, dict(
            novice="Building D is gone, and a quarter of the disks with it. Nothing is lost for good, but D's files are not lying about anywhere to be read. Each has to be worked out again, and that means "
                   "asking all three buildings that are left. It is slower. The blue bar counts only the files that can be read straight away. There is also too little disk now to make everything safe again, so a second fire would cost data.",
            standard="D and its 576 TB of disk are gone. All 1,296 TB of data can still be read, but D's share only by asking the other three and undoing the mix. The blue bar shows the 972 TB that are still there as they were written. Keeping all of it safe in three "
                     "buildings would take 864 TB of disk more than are left. Until then a second loss means lost data.",
            expert="Site loss: decode from three survivors. 1,728 TB raw left, 2,592 needed at overhead 2.00: 864 TB short."), _to("c", "a", "b", label="its part"), burnt=True, hold=4),
    ])


def _answer(sites: int, mixed: bool, even: bool):
    data, inside, between, empty = split(sites, mixed, even)
    b = book(data, inside, between, empty, "Disk that stays empty")
    if sites == 1:
        return b, f"One building holds {data:,.0f} TB, and a fire there takes all of it.", "warn"
    two = split(2)[0]
    if sites == 2:
        kept = "each keeps a whole copy of the other" if even else "the second keeps a whole copy of the first"
        return b, f"Two buildings hold {data:,.0f} TB. With only two there is nothing to mix, so {kept}.", "second"
    where = f"{('Three', 'Four')[sites - 3]} buildings hold {data:,.0f} TB"
    if not mixed:
        return b, f"{where}, {two - data:,.0f} less than two would, because every building keeps a whole copy. In return, all but one of them may burn.", "off"
    if not even:
        return b, f"{where}, {two - data:,.0f} less than two would. All the data comes from one building, so there is nothing to mix it with, and the others stay partly empty.", "warn"
    return b, f"{where}, {data - two:,.0f} more than two would. Any one of them may burn.", "good"


WHAT_IF = what_if(
    "Spread the same 24 boxes",
    L(novice="Choose how many buildings share the 24 boxes, what each keeps for the others, and where new data comes in. A third building only helps if two things are right. Find both.",
      standard="Choose the number of sites, whether copies are mixed or kept whole everywhere, and where data is written. The third site gains room only with mixing on and data coming in at every site.",
      expert="Sites, Replicate to All Sites, ingest balance."),
    [("sites", "Buildings", [("1", 1), ("2", 2), ("3", 3), ("4", 4)], 1),
     ("keep", "What each keeps for the others", [("one mix", True), ("a whole copy", False)], 0),
     ("ingest", "New data comes in", [("at every building", True), ("at one building only", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Protection against losing a building",
    second="Your data",
    good="Protection inside each building",
    warn="Burnt",
    ledger={"Your data": "second", "Protection inside each building": "good", "Protection against losing a building": "on", "Burnt with a building": "warn", "Disk that stays empty": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert RAW_TB == NODES * NODE_TB == 2304
