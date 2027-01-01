"""100 TB that 25 servers share, and the day on which the last of it is used.

The ledger splits the appliance into data, deleted volumes that nobody has
collected yet, and free space. Whether anybody may write hangs on the free
space alone, and a deleted volume isn't free space yet.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ADVISED, ALERTS, CAPACITY, NEEDED_TO_LEAVE, OLD_VOLUME, SERVERS
from .leveling import L

ACT_PHASE = "full"
ACT_TITLE = "Use the last space, and try to win some back"
INTRO = L(
    novice="Many servers share one large box for their data. One of them stores more and more, and one day the box is completely full. Then nobody can store anything, not even the servers that used "
           "very little. Everything can still be read. Watch what happens when somebody deletes something to make room: at first, nothing at all.",
    standard="A PowerStore appliance at 100% goes into Write Protect Mode: every volume is read-only until at least 16 GB are free again. Deleting a volume doesn't free its space at once. It has to be "
             "collected first, and that takes hours.",
    expert="PowerStore WPM: all volumes read-only at 100% physical, exit at 16 GB reclaimed, background reclaim in hours.")


def store(data: float, wanted: float) -> tuple[float, float, float]:
    """Data, deleted and free after one server has stored what still fits of ``wanted`` TB."""
    data = data + min(wanted, CAPACITY - data)
    return data, 0, CAPACITY - data


def delete(parts: tuple[float, float, float], amount: float) -> tuple[float, float, float]:
    """A deleted volume stops being data and isn't free space yet."""
    data, deleted, free = parts
    return data - amount, deleted + amount, free


def collect(parts: tuple[float, float, float]) -> tuple[float, float, float]:
    """Hours later: what was deleted is free."""
    data, deleted, free = parts
    return data, 0, free + deleted


def may_write(free: float, was_full: bool) -> bool:
    """For every volume alike. Once full, the appliance wants 16 GB back before it lets go."""
    return free >= NEEDED_TO_LEAVE if was_full else free > 0


def used(parts: tuple[float, float, float]) -> float:
    return parts[0] + parts[1]


def alerts(parts: tuple[float, float, float]) -> int:
    return sum(1 for mark in ALERTS if used(parts) >= mark)


def book(parts: tuple[float, float, float]):
    data, deleted, free = (round(p, 3) for p in parts)
    return ledger("What fills the 100 TB", "TB", [("Data", data), ("Deleted, not yet collected", deleted), ("Free", free)], "The whole appliance", "arithmetic")


CALM = store(ADVISED, 0)
NEARLY = store(ADVISED, 14)
FULL = store(ADVISED, 15)
DELETED = delete(FULL, OLD_VOLUME)
COLLECTED = collect(DELETED)
BACK = collect(delete(COLLECTED, 2 * OLD_VOLUME))


def _step(label: str, when: str, prose: dict[str, str], parts: tuple[float, float, float], *, was_full: bool, hungry: str, tank: str, collector: str, space: str, hold: int = 3) -> dict:
    data, deleted, free = parts
    open_ = may_write(free, was_full)
    rung = alerts(parts)
    writing = "good" if open_ else "warn"
    working = collector not in ("idle",)
    looks = [
        look("hungry", hungry, tone=writing),
        look("others", f"{SERVERS - 1} {'write' if open_ else 'refused'}", tone=writing, cells=[(writing, SERVERS - 1)]),
        look("write-doors", "all open" if open_ else "all shut", tone=writing, cells=[(writing, SERVERS)]),
        look("read-door", "open", tone="good"),
        look("tank", tank, tone="on", cells=[("good", int(free)), ("second", int(deleted)), ("on", int(data))]),
        look("bell", f"{rung} of {len(ALERTS)}", tone="warn", cells=[("warn", rung)]),
        look("collector", collector, tone="second" if working else "off"),
        look("system-space", space, tone="second" if working else "off"),
        look("drives", "none added", tone="off"),
    ]
    lines = [line("hungry", "write-doors", tone=writing, moving=open_, weight=0.6), line("others", "write-doors", tone=writing, moving=open_, weight=0.3),
             line("tank", "read-door", tone="good", weight=0.3), line("read-door", "others", tone="good", weight=0.3)]
    if open_:
        lines.append(line("write-doors", "tank", tone="good", weight=0.6))
    if working:
        lines += [line("tank", "collector", tone="second", weight=0.4), line("system-space", "collector", tone="second", weight=0.2)]
    return step(L, ACT_PHASE, label, prose, when=when, looks=looks, lines=lines, hold=hold, book=book(parts),
                lit=["hungry", "others", "write-doors", "read-door", "tank", "bell", *(["collector", "system-space"] if working else [])],
                readouts=[readout("volumes that can be written to", f"{SERVERS if open_ else 0} of {SERVERS}"), readout("free", f"{free:g} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One box for everybody's data", dict(
            novice="A PowerStore is a box full of fast drives in a machine room. Servers keep their data in it over the network, each in a part of its own, called a volume. Here 25 servers share "
                   "100 terabytes. One small square in the tank stands for one terabyte.",
            standard="A PowerStore appliance keeps the data of 25 servers, each in a volume of its own. The space behind the volumes is shared: 100 TB, one square for each.",
            expert="One appliance, 25 thin volumes, 100 TB usable. One cell per TB."),
             when="any weekday", lit=["tank", "others", "hungry"],
             looks=[look("tank", f"{CAPACITY} TB", tone="off")]),
        step(L, SETUP, "Two doors, and alerts on the way up", dict(
            novice="Each volume can be written to and read from. Writing needs free space and reading doesn't. As the box fills, it sends warnings: at 70, 80 and 90 percent, and then at every percent "
                   "from 95 to 99.",
            standard="Writing needs free space, and reading doesn't. The appliance raises alerts at 70, 80 and 90 percent and at each percent from 95 to 99. That makes eight.",
            expert="Alerts at 70/80/90 and 95 to 99% physical."),
             when="the same day", lit=["write-doors", "read-door", "bell"],
             looks=[look("write-doors", "writing", tone="off"), look("read-door", "reading", tone="off"), look("bell", "silent", tone="off")]),
        _step("As full as Dell advises", "in spring", dict(
            novice="85 terabytes are in use and 15 are free. This is the highest level that Dell recommends. Two warnings have come. It sounds early, with so much room left. All 25 servers store and "
                   "read as they like.",
            standard="85 TB used, 15 free: the most that Dell advises. Two alerts have been raised, and all 25 volumes can be written to.",
            expert="85% used, the advised ceiling. Two alerts."),
              CALM, was_full=False, hungry="stores a lot", tank="15 TB free", collector="idle", space="unused"),
        _step("The eighth alert", "in autumn", dict(
            novice="One server has stored 14 more terabytes. 99 are in use, and the box has warned eight times. Nothing is slower and nobody is stopped, so it is easy to put the warning aside. One "
                   "terabyte is left for all 25.",
            standard="One server has added 14 TB. All eight alerts have been raised, and everybody can still write. 1 TB is left for all of them.",
            expert="99% used, all alerts out, 1 TB left. I/O still normal."),
              NEARLY, was_full=False, hungry="+14 TB", tank="1 TB free", collector="idle", space="unused"),
        _step("The last space is gone", "a Tuesday, 11:20", dict(
            novice="The last terabyte is used up. The box refuses every write from now on, from all 25 servers at once. 24 of them did nothing unusual. It can't take data for which it has no place, and it "
                   "doesn't choose whom to favor. What is stored stays safe, and it can still be read.",
            standard="At 100% the appliance goes into Write Protect Mode. All 25 volumes become read-only at once, the 24 that hardly grew as well. What is already stored is kept and can still be read.",
            expert="100%: WPM. All volumes read-only, every write I/O fails, regardless of which volume grew."),
              FULL, was_full=True, hungry="refused", tank="nothing free", collector="idle", space="unused", hold=5),
        _step("An old volume is deleted, and nothing opens", "11:50", dict(
            novice="Somebody finds an old volume of 5 terabytes that nobody needs and deletes it. That was the right thing, and still nobody can store anything. The deleted data, in blue, lie where they "
                   "were. They have to be collected first, and that takes hours. The collecting needs a little room of its own to keep its notes. If that were gone too, deleting would be forbidden.",
            standard="An old volume of 5 TB is deleted. Its space isn't free yet: it is collected in the background, and Dell says to wait several hours. The collecting itself needs some space for system "
                     "data. Until it has won back 16 GB, every volume stays read-only.",
            expert="5 TB deleted, 0 reclaimed. Background reclaim runs for hours and consumes system-data space first. Still WPM."),
              DELETED, was_full=True, hungry="refused", tank="5 TB waiting", collector="at work", space="in use", hold=4),
        _step("Collected, hours later", "late afternoon", dict(
            novice="The 5 terabytes have been collected and are free. 16 gigabytes, a three-hundredth of that, would have been enough to open the doors. All 25 servers can store again. The box is still at 95 "
                   "percent, so the same thing could happen tomorrow.",
            standard="The 5 TB are free, far more than the 16 GB it takes, and all volumes can be written to. At 95% the appliance is still well above the level that Dell advises.",
            expert="5 TB reclaimed against a 16 GB threshold: volumes back to read/write at 95%."),
              COLLECTED, was_full=True, hungry="writes again", tank="5 TB free", collector="idle", space="unused"),
        _step("Two more, one at a time", "by Friday", dict(
            novice="Two more old volumes go, one after the other, and each is collected before the next. The box is at 85 percent again. That was luck: there was something to throw away. The lasting answer "
                   "is more drives, and the time to order them was at the first warnings.",
            standard="Two more old volumes of 5 TB are deleted one at a time and collected. The appliance is back at 85%. Dell's first recommendation is to add drives, which also works when nothing can go.",
            expert="Two further 5 TB volumes, one at a time: back to 85%. Preferred fix is still drives."),
              BACK, was_full=True, hungry="writes again", tank="15 TB free", collector="idle", space="unused"),
    ])


def _answer(start: int, wanted: int, act: tuple[float, bool]):
    amount, waited = act
    parts = store(start, wanted)
    was_full = parts[2] <= 0
    if amount:
        parts = delete(parts, amount)
        parts = collect(parts) if waited else parts
    open_ = may_write(parts[2], was_full)
    stored = min(wanted, CAPACITY - start)
    short = f" Only {stored} of the {wanted} TB found a place." if stored < wanted else ""
    if open_ and was_full:
        said, tone = f"All 25 volumes can be written to again, with {parts[2]:g} TB free.{short}", "good"
    elif open_:
        said, tone = f"All 25 volumes can be written to. {parts[2]:g} TB {'is' if parts[2] == 1 else 'are'} free.", "good"
    elif not amount:
        said, tone = f"The appliance is full, and none of the 25 volumes can be written to.{short}", "warn"
    elif not waited:
        said, tone = f"Still nobody can write: {amount:g} TB are deleted, and none of it has been collected yet.", "warn"
    else:
        said, tone = f"Still nobody can write: {amount * 1000:g} GB are free again, and it takes 16.", "warn"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Fill it up, and try to get out again",
    L(novice="Choose how full the box is at the start, how much one server then wants to store, and what you do about it. See when the doors shut for everybody, and what opens them again.",
      standard="Choose the level at the start, what one server adds, and what is deleted. The doors shut at no free space and open again at 16 GB that have really been collected.",
      expert="Entry at 0 free, exit at 16 GB reclaimed. Deleted but not reclaimed counts as used."),
    [("start", "Used at the start", [(f"{n} TB", n) for n in (70, 80, 85, 95)], 2),
     ("wanted", "One server wants to store", [("nothing", 0), ("5 TB", 5), ("14 TB", 14), ("15 TB", 15), ("20 TB", 20), ("30 TB", 30)], 3),
     ("act", "Then you delete", [("nothing", (0, False)), ("5 TB, a moment ago", (5, False)), ("10 GB, hours ago", (0.01, True)), ("20 GB, hours ago", (0.02, True)),
                                 ("5 TB, hours ago", (5, True)), ("15 TB, hours ago", (15, True))], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Data",
    second="Deleted, and the work of collecting it",
    good="Free space, and doors that are open",
    warn="Alerts, and writes that are refused",
    off="Idle, or not there",
    ledger={"Data": "on", "Deleted, not yet collected": "second", "Free": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
