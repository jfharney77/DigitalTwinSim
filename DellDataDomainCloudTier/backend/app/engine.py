"""Old backups go up to the cloud: which pieces come free at home, and which are paid for twice.

Every piece is a number from 0 to 99 and stands for a terabyte. A backup is the
set of pieces it needs, so what is in use, dead or shared follows from sets.
The ledger splits the 100 TB of the box into in use, dead and free.
"""

from __future__ import annotations

from itertools import groupby

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BLOCK_TB, BOX_TB, OLD_NEED_TB, SHARED_TB
from .leveling import L

ACT_PHASE = "move"
ACT_TITLE = "Send the old backups up, and see what comes free"
INTRO = L(
    novice="A box full of backups is running out of room. The old ones could go to cheaper storage in the cloud. That sounds like clearing out a cupboard: take out the "
           "old things and the shelf is empty. But in this box the old backups and the new ones share most of what they are made of. Watch how much room there "
           "really is afterwards.",
    standard="A Data Domain stores each piece of data once, however many backups need it. Cloud Tier moves old backups to object storage. The pieces that newer backups "
             "also need have to stay, and the cloud needs a copy of all of them.",
    expert="Cloud Tier on a deduplicated pool: active-tier gain is only the segments unique to the aged set; the cloud unit holds the full set.")

ALL = frozenset(range(BOX_TB))
#: The new backups need the first 85 pieces and the old ones the last 60, so 45 are common to both.
OLD = frozenset(range(BOX_TB - OLD_NEED_TB, BOX_TB))
NEW = frozenset(range(BOX_TB - OLD_NEED_TB + SHARED_TB))
#: One old backup that is wanted back. All but one of its pieces are still at home.
WANTED = frozenset(range(70, 86))
#: What none of the remaining old backups needs after a third of them has expired: scattered, as it would be.
EXPIRED = frozenset({42, 47, 52, 57, 62, 67, 72, 77, 90, 97, 98, 99})


def needed(*backups: frozenset[int]) -> frozenset[int]:
    return frozenset().union(*backups)


def blocks(pieces: frozenset[int]) -> list[frozenset[int]]:
    """The cloud's pieces in the blocks they were written in."""
    order = sorted(pieces)
    return [frozenset(order[i:i + BLOCK_TB]) for i in range(0, len(order), BLOCK_TB)]


def held_in_cloud(sent: frozenset[int], alive: frozenset[int]) -> frozenset[int]:
    """What the cloud still holds after its clean-up: every block with at least one living piece."""
    return needed(*[b for b in blocks(sent) if b & alive])


def book(in_use: float, dead: float, size: float = BOX_TB):
    return ledger("The room in the box at home", "TB", [("In use", in_use), ("Dead, waiting for the clean-up", dead), ("Free", size - in_use - dead)],
                  "The size of the box", "arithmetic")


def _runs(tones: list[str]) -> list[tuple[str, int]]:
    return [(t, len(list(g))) for t, g in groupby(tones)]


def _home_cells(used: frozenset[int], dead: frozenset[int]):
    return _runs(["warn" if p in dead else "off" if p not in used else "good" if p in NEW & OLD else "on" if p in NEW else "second" for p in sorted(ALL)])


def _cloud_cells(held: frozenset[int], alive: frozenset[int]):
    return _runs(["off" if p not in held else "warn" if p not in alive else "good" if p in NEW else "second" for p in sorted(OLD)])


def _step(label: str, when: str, *, used: frozenset[int], dead: frozenset[int], held: frozenset[int], alive: frozenset[int], prose: dict[str, str],
          lines=(), extra: tuple = (), lit: tuple[str, ...] = (), old: tuple[str, str] = ("in the cloud", "second"), hold: int = 3) -> dict:
    free = BOX_TB - len(used) - len(dead)
    twice = len(used & held)
    looks = [
        look("home", f"{free} TB free" if free else f"full, {len(dead)} TB dead" if dead else "full", tone="good" if free else "warn", cells=_home_cells(used, dead)),
        look("cloud", f"{len(held)} TB" if held else "empty", tone="second" if held else "off", cells=_cloud_cells(held, alive)),
        look("old", old[0], tone=old[1]), look("new", "need 85 TB", tone="on"),
        look("bill-home", f"{BOX_TB} TB", tone="on"), look("bill-cloud", f"{len(held)} TB" if held else "nothing", tone="second" if held else "off"),
        look("twice", f"{twice} TB" if twice else "nothing", tone="good" if twice else "off"), *extra,
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["home", "new", "old", "bill-home", *(["cloud", "bill-cloud", "twice"] if held else []), *lit], looks=looks,
                lines=[line("new", "home", weight=0.7), *lines], hold=hold, book=book(len(used), len(dead)),
                readouts=[readout("paid for in the cloud", f"{len(held)} TB"), readout("room won at home", f"{free} TB")])


def simulate() -> list[IdeaState]:
    nothing: frozenset[int] = frozenset()
    left = OLD - EXPIRED
    back = needed(NEW, WANTED)
    return number([
        step(L, SETUP, "A box that keeps every piece once", dict(
            novice="This box stores backups. It cuts each one into small pieces and looks whether it has seen a piece before. If it has, it only makes a note. So a year of "
                   "backups fits in here, although each looks as if it were complete. One square is one terabyte.",
            standard="A Data Domain cuts every backup into pieces and stores each piece once. A backup is then a list of the pieces it needs. Here 100 TB of pieces hold a "
                     "year of backups, one square to the terabyte.",
            expert="Deduplicated active tier: 100 TB post-comp."),
             when="on Monday", lit=["home"], looks=[look("home", "100 TB of pieces")]),
        step(L, SETUP, "Old and new backups share pieces", dict(
            novice="The squares now have three colors. Yellow pieces belong only to new backups, blue pieces only to old ones. Green pieces are in both, because most of what "
                   "was on the servers half a year ago is still there today.",
            standard="Yellow pieces are needed only by new backups, blue ones only by old backups, green ones by both. Most data on a server doesn't change from one "
                     "month to the next, so there is a lot of green.",
            expert="Yellow: new only. Blue: aged only. Green: shared segments."),
             when="on Monday", lit=["new", "home", "old"], looks=[look("home", "shared", tone="good", cells=_home_cells(ALL, nothing)), look("new", tone="on"), look("old", tone="second")],
             lines=[line("new", "home", weight=0.6), line("old", "home", tone="second", weight=0.6)]),
        step(L, SETUP, "A rule sends the old ones away", dict(
            novice="The box can send backups to the cloud once they are older than a certain number of days. The cloud is rented storage, paid by the month, and cheaper for "
                   "things that nobody touches.",
            standard="Cloud Tier has a rule for the age. Backups older than that are copied to rented object storage, checked there, and then count as moved.",
            expert="Age-threshold policy per MTree: copy, verify, install."),
             when="on Monday", lit=["old", "cloud", "rule"], looks=[look("rule", "older than 14 days"), look("old", tone="second"), look("cloud", "empty", tone="off", cells=[("off", OLD_NEED_TB)])],
             lines=[line("old", "cloud", tone="second", weight=0.4)]),
        _step("The box is full", "Monday", used=ALL, dead=nothing, held=nothing, alive=OLD, old=("need 60 TB", "second"), lines=[line("old", "home", tone="second", weight=0.6)],
              prose=dict(
            novice="All hundred squares are in use. The old backups need sixty of them, the blue and the green ones. It is decided to send them all to the cloud.",
            standard="100 of 100 TB are in use. The old backups need 60 of them. They are to go to the cloud.",
            expert="100% used; the aged set references 60 TB.")),
        _step("The old backups go up", "Monday night", used=NEW, dead=OLD - NEW, held=OLD, alive=OLD, lit=("rule",),
              extra=(look("cleanup", "next: Tuesday", tone="off"),), lines=[line("old", "cloud", tone="second", weight=0.8)], prose=dict(
            novice="All sixty are copied up and checked. The cloud has never seen any of them, so it needs every one, the green ones too. At home the blue pieces "
                   "have turned orange: nobody needs them any more. They still take up room, because nothing is thrown out until the clean-up comes.",
            standard="The cloud shares pieces only within itself, so it gets all 60 TB, including those that stay at home. At home the pieces that only old backups "
                     "needed are dead now, in orange, and still take up room.",
            expert="Cloud unit dedupes only against itself: 60 TB written. 15 TB dead on the active tier, unreclaimed.")),
        _step("The clean-up runs", "Tuesday, 06:00", used=NEW, dead=nothing, held=OLD, alive=OLD, lit=("cleanup",), hold=5,
              extra=(look("cleanup", "sweeps", tone="good"),), lines=[line("cleanup", "home", tone="good", weight=0.4)], prose=dict(
            novice="On Tuesday morning the dead pieces are swept out. Fifteen squares are empty. Sixty went up, and fifteen came free. The other forty-five are "
                   "the green ones, which last night's backup needs as well. They are now stored in both places, and paid for in both.",
            standard="The weekly clean-up frees the dead pieces: 15 TB. The other 45 of the 60 are needed by newer backups and stay. They now exist twice. Each terabyte of "
                     "room at home costs four in the cloud.",
            expert="GC reclaims 15 TB. 45 TB shared segments held in both tiers: 145 TB for what was 100.")),
        _step("An old backup is wanted back", "in March", used=back, dead=nothing, held=OLD, alive=OLD,
              lines=[line("cloud", "old", tone="second", weight=0.3), line("old", "home", tone="second", weight=0.3)], old=("1 TB comes back", "second"), prose=dict(
            novice="Somebody needs a file from last summer. That old backup has to come home before it can be read. Most of its pieces are here anyway, so only "
                   "one terabyte is fetched. Sharing helps this time.",
            standard="An old backup is recalled. Fifteen of its sixteen pieces are still at home for the sake of newer backups, so one TB comes back down. "
                     "Some versions can read directly from some clouds instead.",
            expert="Recall: only missing segments return, 1 TB here. Direct restore on AWS and ECS from 7.7.")),
        _step("A third of the old backups expire", "a year later", used=back, dead=nothing, held=held_in_cloud(OLD, left), alive=left, hold=4, prose=dict(
            novice="After a year a third of the old backups is no longer needed. In the cloud that leaves twelve terabytes that nobody wants, in orange. But pieces are thrown out only "
                   "in blocks, and a block goes only when nothing in it is alive. Here one block goes, and the bill falls from sixty to fifty-seven.",
            standard="A third of the old backups expire and 12 TB in the cloud are dead. The cloud deletes only whole blocks, drawn as three squares side by side, and only one "
                     "of them is entirely dead. 57 TB are still paid for, 9 of them for nothing.",
            expert="12 TB dead, 3 TB in fully dead regions. Cloud GC does no copy-forward, so 57 TB remain billed.")),
    ])


def _answer(old: int, share: float, swept: bool):
    freed = round(old * (1 - share), 1)
    stays = round(old - freed, 1)
    made = book(BOX_TB - freed, 0.0 if swept else freed)
    if not swept:
        return made, f"Nothing is free yet. {freed:g} TB at home are dead and wait for Tuesday, and the cloud already holds {old} TB.", "warn"
    if stays == 0:
        return made, f"All {old} TB come free at home, because no newer backup needs any of them.", "good"
    return made, (f"{freed:g} TB come free at home and the cloud holds {old} TB. That is {old / freed:.1f} TB in the cloud for each one at home."), "good" if share <= 0.5 else "warn"


WHAT_IF = what_if(
    "Send your own old backups",
    L(novice="Choose how much the old backups need, how much of that the newer ones need as well, and whether Tuesday has come. The more the backups have in common, the less room you "
             "get back.",
      standard="Set the size of the old backups, the share that newer ones also need, and whether the clean-up has run. With nothing in common, as much comes free as goes up.",
      expert="Active-tier gain is the aged set times one minus the shared fraction, after GC."),
    [("old", "The old backups need", [(f"{n} TB", n) for n in (20, 40, 60, 80)], 2),
     ("share", "Of that, newer backups also need", [("nothing", 0.0), ("a quarter", 0.25), ("half", 0.5), ("three quarters", 0.75), ("nine tenths", 0.9)], 3),
     ("swept", "The weekly clean-up", [("has not run yet", False), ("has run", True)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="New backups and the box at home",
    second="Old backups and the cloud",
    good="Shared pieces, or room won back",
    warn="Dead pieces, or no room left",
    ledger={"In use": "on", "Dead, waiting for the clean-up": "warn", "Free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
