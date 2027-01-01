"""A backup store in a cloud, with its pieces on cheap storage and its list on quick disks.

The list grows with what was saved. The pieces grow with what is left after the
squeeze. The ledger splits 15 TB of quick disk into used, free and not bought.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ALERT_AT, EXTRA_DISKS_TB, LICENSED_TB, LIST_SHARE, PLANNED_TB, SQUEEZE
from .leveling import L

ACT_PHASE = "index"
ACT_TITLE = "Save more and more, and watch two things fill at different speeds"
INTRO = L(
    novice="A backup is a spare copy of a company's data. This store keeps such copies in a rented computer centre, a cloud. It saves each piece of data only once, and it keeps a list of "
           "which copy is made of which pieces. The pieces go to a cheap place and the list to a dear one. Watch which of the two is full first.",
    standard="Data Domain Virtual Edition keeps the pieces of its backups in cheap object storage and the list of them on quick disks. The disks are planned for data that squeezes ten to "
             "one. Here it squeezes twenty to one, and that good news fills the list first.",
    expert="DDVE on object storage: metadata sized at 10% for 10x dedupe. At 20x the metadata disks fill at half capacity.")


def list_tb(saved: float) -> float:
    """The list grows with what was saved, however well it squeezes."""
    return round(saved * LIST_SHARE, 6)


def pieces_tb(saved: float, squeeze: float) -> float:
    """The warehouse holds only what is left after the squeeze."""
    return round(saved / squeeze, 6)


def can_save(disks_tb: float, squeeze: float) -> float:
    """TB of backups that fit before either of the two is full."""
    return min(disks_tb / LIST_SHARE, LICENSED_TB * squeeze)


def book(saved: float, disks_tb: float):
    used = list_tb(saved)
    return ledger("Quick disk for the list", "TB",
                  [("Used by the list", used), ("Free", disks_tb - used), ("Not bought yet", PLANNED_TB + EXTRA_DISKS_TB - disks_tb)],
                  "Room in the cabinet", "arithmetic")


def _looks(saved: float, disks: float, *, software: tuple[str, str], servers: tuple[str, str], alarm: tuple[str, str], cleaning: tuple[str, str] = ("waits", "off"), old: tuple[str, str] = ("none yet", "off")):
    used, shelves = list_tb(saved), pieces_tb(saved, SQUEEZE)
    full = used >= disks
    return [
        look("cabinet", f"{used:g} of {disks:g} TB", tone="warn" if full else "on",
             cells=[("on", int(used)), ("good", int(disks - used)), ("off", int(PLANNED_TB + EXTRA_DISKS_TB - disks))]),
        look("warehouse", f"{shelves:g} of {LICENSED_TB} TB", tone="second", cells=[("second", int(shelves)), ("good", LICENSED_TB - int(shelves))]),
        look("software", *software), look("servers", *servers), look("alarm", *alarm), look("cleaning", *cleaning), look("old-backups", *old),
    ]


_IN = [line("servers", "software", tone="on", weight=0.6), line("software", "cabinet", tone="on", weight=0.2), line("software", "warehouse", tone="second", weight=0.4)]


def _step(label: str, when: str, saved: int, disks: float, prose: dict[str, str], *, lines, hold: int = 3, lit=(), **looks) -> dict:
    return step(L, ACT_PHASE, label, prose, when=when, lit=["cabinet", "warehouse", "software", *lit], looks=_looks(saved, disks, **looks), lines=lines, hold=hold,
                book=book(saved, disks), readouts=[readout("backups held", f"{saved:,} TB"), readout("the list", f"{list_tb(saved) / disks:.0%} full"),
                                                   readout("the warehouse", f"{pieces_tb(saved, SQUEEZE) / LICENSED_TB:.0%} full")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Each piece is kept once", dict(
            novice="Tonight's copy is nearly the same as last night's. So the software cuts the data into small pieces and keeps each piece only once. If twenty copies fit into the room of "
                   "one, we say that the data squeezes twenty to one.",
            standard="The software cuts every backup into pieces and stores each piece once. How many copies fit into the room of one is the squeeze, which Dell calls the deduplication factor.",
            expert="Inline dedupe. The ratio of logical to physical is the dedupe factor."),
             when="every night", lit=["servers", "software"], looks=[look("servers", "copies", tone="on"), look("software", "cuts", tone="on")],
             lines=[line("servers", "software", weight=0.6)]),
        step(L, SETUP, "Pieces to the warehouse, cards to the cabinet", dict(
            novice="The pieces go to the warehouse on the right: cheap, slow and huge. For every copy the software also writes index cards that say which pieces belong to it. It reads those "
                   "cards all the time, so they lie on quick disks, and those are dear.",
            standard="The pieces go to object storage, which is cheap and slow. The list of which backup needs which pieces is read all the time, so it lies on quick block disks, which cost "
                     "several times as much per TB.",
            expert="Data segments to object storage; index and namespace to local block metadata disks."),
             when="the same minute", lit=["software", "cabinet", "warehouse"], looks=[look("software", "sorts", tone="on"), look("cabinet", "cards", tone="on"), look("warehouse", "pieces", tone="second")],
             lines=[*_IN[1:], line("cabinet", "warehouse", tone="second", weight=0.1, moving=False)]),
        step(L, SETUP, "The plan: a tenth for the list", dict(
            novice="The company buys room for 100 TB of pieces. Dell's rule of thumb adds a tenth of that, 10 TB of quick disk, for the cards. The rule assumes that data squeezes ten to one. "
                   "Green stands for free room, and the five dark places are for disks that nobody has bought.",
            standard="A licence of 100 TB, and 10 TB of quick disk for the list. That tenth is Dell's plan for a squeeze of ten to one. Green is free room, and dark is disk that is not bought.",
            expert="100 TB licensed, 10 TB metadata: 10% at an assumed 10x."),
             when="the day it is bought", lit=["cabinet", "warehouse"],
             looks=[look("cabinet", f"{PLANNED_TB:g} TB free", tone="good", cells=[("good", int(PLANNED_TB)), ("off", EXTRA_DISKS_TB)]), look("warehouse", f"{LICENSED_TB} TB free", tone="good", cells=[("good", LICENSED_TB)])]),
        _step("200 TB saved", "month 2", 200, PLANNED_TB, dict(
            novice="The company's servers are nearly equal, so their data squeezes twenty to one, twice as well as planned. Copies of 200 TB take only 10 TB of shelves. Their cards take 2 TB. "
                   "It looks like a bargain.",
            standard="The data squeezes twenty to one, twice as well as planned. 200 TB of backups need 10 TB of shelves and 2 TB of list.",
            expert="200 TB logical at 20x: 10 TB physical, 2 TB metadata."),
              lines=_IN, lit=["servers"], software=("takes in", "good"), servers=("200 TB saved", "on"), alarm=("quiet", "off")),
        _step("800 TB, and an alarm", "month 8", 800, PLANNED_TB, dict(
            novice="An alarm says that the store is running out of room. People look at the warehouse, see that more than half of it is empty, and do not believe it. But the alarm is about the "
                   "cabinet, where eight of ten disks are full.",
            standard="The alarm at 80% goes off. The warehouse is only 40% full, so it is easy to take for a mistake. It means the list, which has used 8 of its 10 TB.",
            expert="Metadata at 80%: alert. Object tier at 40%."),
              lines=_IN, lit=["alarm", "servers"], software=("takes in", "good"), servers=("800 TB saved", "on"), alarm=("rings", "warn")),
        _step("The cabinet is full, the warehouse half empty", "month 10", 1000, PLANNED_TB, dict(
            novice="At 1,000 TB the last card is written. The next copy arrives, and the store refuses it. There is room for its pieces, but no room to write down where they are. Half of the "
                   "warehouse is empty.",
            standard="At 1,000 TB saved the list fills its 10 TB, and the next backup is refused. The pieces take only 50 of the 100 TB. The list grows with what was saved, and the warehouse "
                     "with what is left after the squeeze.",
            expert="1 PB logical: metadata 100%, ingest stops. Object tier at 50%."),
              lines=[line("servers", "software", tone="warn", weight=0.6, moving=False)], lit=["alarm", "servers"], hold=5, software=("refuses", "warn"), servers=("next copy waits", "warn"), alarm=("full", "warn")),
        _step("Five more disks, and it goes on", "the next day", 1000, PLANNED_TB + EXTRA_DISKS_TB, dict(
            novice="Someone buys five more quick disks of 1 TB. They are added while the store runs, and the copies start again. But this is the dear kind of storage, half as much again as was "
                   "planned, and it comes every month on the bill.",
            standard="Five disks of 1 TB are added while the store runs, and backups go on. The price is 5 TB of the dear kind that was in nobody's budget, because the plan expected data that "
                     "squeezes worse.",
            expert="+5 × 1 TB metadata, online. 50% over the planned block spend."),
              lines=_IN, lit=["servers"], hold=4, software=("takes in", "good"), servers=("saving again", "on"), alarm=("quiet", "off")),
        _step("Old copies go, and their cards with them", "a week later", 800, PLANNED_TB + EXTRA_DISKS_TB, dict(
            novice="Copies that are too old to keep are given up, 200 TB of them. Once a week the software cleans: it takes away their cards, and the pieces that no other copy needs. Both "
                   "places have more room again.",
            standard="Backups worth 200 TB expire. The weekly cleaning removes their entries from the list and the pieces nobody else needs from the warehouse. Keeping copies for a shorter "
                     "time is the free way to make room.",
            expert="200 TB logical expired; weekly GC returns 2 TB metadata and 10 TB object."),
              lines=[line("old-backups", "cleaning", tone="second", weight=0.3), line("cleaning", "cabinet", tone="second", weight=0.2)], lit=["cleaning", "old-backups"],
              software=("ready", "good"), servers=("800 TB kept", "on"), alarm=("quiet", "off"), cleaning=("at work", "second"), old=("200 TB go", "second")),
    ])


def _answer(squeeze: int, disks: int):
    most = can_save(disks, squeeze)
    shelves, cards = pieces_tb(most, squeeze), list_tb(most)
    ledger_ = book(most, disks)
    if shelves >= LICENSED_TB and cards >= disks:
        return ledger_, f"Both are full on the same day, with {most:,.0f} TB of backups saved.", "good"
    if shelves >= LICENSED_TB:
        return ledger_, f"The warehouse is full first, with {most:,.0f} TB saved. {disks - cards:g} of the {disks} TB of quick disk were not needed.", "second"
    return ledger_, f"The list is full first, with {most:,.0f} TB saved, and {LICENSED_TB - shelves:.0f} of the {LICENSED_TB} TB of shelves stay empty.", "warn"


WHAT_IF = what_if(
    "Your data, your disks",
    L(novice="Choose how well the data squeezes and how much quick disk is bought for the cards. Then see which of the two places is full first. Try to find the pairs where both are full on the "
             "same day.",
      standard="Choose the squeeze and the quick disk for the list, with 100 TB licensed. The two are full together when there is 1 TB of disk for each step of the squeeze.",
      expert="Dedupe factor against metadata size at 100 TB licensed. Break-even: metadata % = factor."),
    [("squeeze", "How well the data squeezes", [(f"{n} to 1", n) for n in (1, 5, 10, 15, 20, 30)], 4),
     ("disks", "Quick disk for the list", [(f"{n} TB", n) for n in (5, 8, 10, 12, 15)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The list, and backups on their way",
    second="The pieces, and the weekly cleaning",
    good="Free room, or software that takes backups",
    warn="Full, refused, or an alarm",
    off="Not bought yet, or nothing to do",
    ledger={"Used by the list": "on", "Free": "good", "Not bought yet": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert ALERT_AT * PLANNED_TB == 8
