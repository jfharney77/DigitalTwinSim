"""100 TB of backups, a switch that is turned, and what lies open behind it.

The ledger splits the store into data that lie open, data under the first key
and data under the second. Turning encryption on moves none of it. New backups
do that, a tenth a month, or one long cleaning does it at once.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import RENEWED, STORE
from .leveling import L

ACT_PHASE = "from-now-on"
ACT_TITLE = "Turn encryption on, and see what a thief could still read"
INTRO = L(
    novice="A backup store keeps copies of a company's data for months. Somebody turns on its encryption, and from then on the screen says that it is on. Most people take that to mean that everything is locked. Watch what is really "
           "locked a month later, and what it takes to lock the rest.",
    standard="Encryption on a Data Domain works from the moment it is turned on, for what comes in afterwards. The old backups stay open on the disks until they are replaced, or until a second command has the next cleaning write them "
             "all again.",
    expert="DARE applies to new ingest only. Existing containers need apply-changes and a full cleaning cycle.")


def after(months: int, renewed: float = RENEWED) -> float:
    """Terabytes that have been replaced by newer backups, the oldest first."""
    return min(STORE, months * renewed)


def switched_on(months: int, renewed: float = RENEWED) -> tuple[float, float, float]:
    """Open, first key and second key, if nothing else is done."""
    locked = after(months, renewed)
    return STORE - locked, locked, 0


def cleaned(parts: tuple[float, float, float]) -> tuple[float, float, float]:
    """The command was given, and the long cleaning has locked what lay open."""
    open_, first, second = parts
    return 0, first + open_, second


def new_key(parts: tuple[float, float, float], months: int, renewed: float = RENEWED) -> tuple[float, float, float]:
    """A second key for whatever comes in now. The oldest data go, and they have the first."""
    fresh = after(months, renewed)
    return parts[0], parts[1] - fresh, parts[2] + fresh


def key_replaced(parts: tuple[float, float, float]) -> tuple[float, float, float]:
    """The first key was marked as no longer safe, and a cleaning wrote its data again under the second."""
    return parts[0], 0, parts[1] + parts[2]


def book(parts: tuple[float, float, float]):
    return ledger("The 100 TB on the disks", "TB", [("Lies open", parts[0]), ("Locked with the first key", parts[1]), ("Locked with the second key", parts[2])], "The whole store", "arithmetic")


OFF = switched_on(0)
ON = switched_on(1)
ALL = cleaned(ON)
SECOND = new_key(ALL, 1)


def _step(label: str, when: str, prose: dict[str, str], parts: tuple[float, float, float], *, display: str, incoming: int, cleaning: str = "as usual", word: str = "known", hold: int = 3) -> dict:
    """``incoming`` is the key that new backups get: 0 for none, 1 or 2."""
    open_, first, second = (int(p) for p in parts)
    lost = word == "lost"
    on = "warn" if not incoming else "on" if incoming == 1 else "second"
    long = cleaning != "as usual"
    looks = [
        look("display", display, tone="good" if incoming else "off"),
        look("incoming", "none come in" if lost else f"{RENEWED} TB a month", tone="off" if lost else on),
        look("gate", "not used" if lost else "no lock" if not incoming else "first key" if incoming == 1 else "second key", tone="off" if lost else on),
        # the newest backups stand in the top row
        look("store", f"{open_} TB open" if open_ else "all locked", tone="warn" if open_ else "good", cells=[("second", second), ("on", first), ("warn", open_)]),
        look("cleaning", cleaning, tone="on" if long else "off"),
        look("keys", "none" if not incoming else "1 key" if incoming == 1 else "2 keys", tone=on if incoming else "off", cells=[("on", 1 if incoming else 0), ("second", 1 if incoming == 2 else 0)]),
        look("word", word if incoming else "not needed", tone="warn" if lost else "good" if incoming else "off"),
        look("thief", f"{open_} TB" if open_ else "nothing", tone="warn" if open_ else "good", fill=open_ / STORE),
        look("owner", "nothing" if lost else "all of it", tone="warn" if lost else "good", fill=0 if lost else 1),
    ]
    lines = []
    if not lost:
        lines += [line("incoming", "gate", tone=on, weight=0.3), line("gate", "store", tone=on, weight=0.3)]
    if long:
        lines += [line("store", "cleaning", tone="warn", weight=0.6), line("cleaning", "store", tone="on", weight=0.6)]
    if open_:
        lines.append(line("store", "thief", tone="warn", weight=open_ / STORE))
    if not lost:
        lines.append(line("store", "owner", tone="good", weight=0.5))
    return step(L, ACT_PHASE, label, prose, when=when, looks=looks, lines=lines, hold=hold, book=book(parts),
                lit=["display", "store", "thief", "owner", *([] if lost else ["incoming", "gate"]), *(["cleaning"] if long else []), *(["keys", "word"] if incoming else [])],
                readouts=[readout("open to a thief", f"{open_} TB"), readout("open to the owner", "nothing" if lost else f"{STORE} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A store for copies", dict(
            novice="A Data Domain is a store for backups. Every night a company sends it a copy of its data, and it keeps these copies for months. This one has 100 terabytes on its disks. One small square stands for one terabyte. New "
                   "copies come in on the left and stand in the top row, and the oldest are at the bottom.",
            standard="A Data Domain keeps a company's backups. 100 TB are on its disks, one square for each. New ones come in on the left and stand in the top row, with the oldest at the bottom.",
            expert="DD system, 100 TB post-compression, one cell per TB, newest on top."),
             when="last year", lit=["store", "incoming"], looks=[look("store", f"{STORE} TB", tone="off", cells=[("off", STORE)])]),
        step(L, SETUP, "The old goes, and the house is cleaned", dict(
            novice="Each month about 10 terabytes of new backups come in, and the 10 oldest are no longer needed. A cleaning run goes through the store, usually once a week, and carries them out. Otherwise nothing that is there gets "
                   "touched.",
            standard="Each month the oldest 10 TB are replaced by new ones. A regular cleaning run removes what has expired and leaves the rest as it is.",
            expert="10 TB monthly churn. Scheduled cleaning reclaims expired segments only."),
             when="every month", lit=["incoming", "cleaning"], looks=[look("incoming", f"{RENEWED} TB a month", tone="off"), look("cleaning", "as usual", tone="off")],
             lines=[line("store", "cleaning", tone="off", weight=0.3)]),
        _step("Nothing is locked", "January", dict(
            novice="Encryption is off. Whoever carried off the disks of this store could read all 100 terabytes, with some skill. That is how many stores stand there, and as long as nobody gets into the room nothing happens.",
            standard="Encryption is off. The disks of this store would give a thief all 100 TB.",
            expert="No encryption at rest: 100 TB readable from the disks."),
              OFF, display="off", incoming=0),
        _step("The screen says on", "February, a month later", dict(
            novice="Somebody turned encryption on a month ago, and the screen says so. Each backup that came in since then got a lock, in yellow. That is 10 terabytes. The other 90 came earlier, and nobody has touched them. They lie "
                   "there as open as before. On means from now on.",
            standard="Encryption has been on for a month. What came in since is locked with the first key, 10 TB. The other 90 were there before and still lie open, because turning it on doesn't touch them.",
            expert="Enabled 1 month ago: 10 TB of new ingest encrypted, 90 TB of existing containers untouched."),
              ON, display="on", incoming=1, hold=5),
        _step("A second command, and one long cleaning", "a weekend in March", dict(
            novice="Now somebody gives the second command: lock what is already there too. The next cleaning picks up every single piece, unpacks it, packs it again, locks it and puts it back. That takes far longer than usual and needs "
                   "free space. At the end no square is orange any more.",
            standard="With a second command the next cleaning reads everything that lies open, encrypts it and writes it out again. That takes much longer than usual and needs free space, or backups may get into trouble. After it all "
                     "100 TB are locked.",
            expert="apply-changes, then a full cleaning: read, decompress, compress, encrypt, rewrite. 100 TB under key 1."),
              ALL, display="on", incoming=1, cleaning="locks it all", hold=4),
        _step("A new key for what is new", "April", dict(
            novice="Keys are changed from time to time, as a precaution. A month ago a second key was made. What came in since has the new one, in blue, and everything else still has the old one. So the old key may not be thrown "
                   "away: 90 terabytes can be opened only with it.",
            standard="A month ago a second key was brought in. It too works from now on: 10 TB have it, and 90 still have the first. The first key has to stay for as long as anything is locked with it.",
            expert="Key rotated a month ago: 10 TB under key 2, 90 TB under key 1, which stays read-only."),
              SECOND, display="on", incoming=2),
        _step("Locked for the move, and the word is lost", "June", dict(
            novice="The store is to move to another building. For the journey it was locked as a whole, with a passphrase that isn't written anywhere on it. That protects it from thieves. Now nobody knows the passphrase. The keys are in a box "
                   "that it alone opens, and Dell has no second way in. The data are safe from everybody, the owner included.",
            standard="For a move the store was locked as a whole, and its passphrase is no longer on it. Now nobody knows it. Without it the keys can't be used, and Dell says that there is no back door. A thief gets nothing, and "
                     "neither does the owner.",
            expert="File system locked for transport, passphrase lost: keys unusable, data gone. No back door."),
              SECOND, display="locked", incoming=2, word="lost", hold=4),
    ])


def _answer(months: int, renewed: int, deed: str):
    parts = switched_on(months, renewed)
    if deed != "nothing":
        parts = cleaned(parts)
    if deed in ("rotated", "replaced"):
        parts = new_key(parts, 1, renewed)
    if deed == "replaced":
        parts = key_replaced(parts)
    open_, first, second = parts
    if open_ == STORE:
        said, tone = "Encryption was turned on today, and all 100 TB still lie open.", "warn"
    elif open_:
        left = -(-open_ // renewed)
        said, tone = f"The screen says on, and {open_} of 100 TB lie open. Left alone, it takes {left} more {'month' if left == 1 else 'months'}.", "warn"
    elif deed == "nothing":
        said, tone = "Everything is locked, because every old backup has been replaced by now.", "good"
    elif deed == "cleaning":
        said, tone = "Everything is locked with the first key, after one long cleaning.", "good"
    elif deed == "rotated":
        said, tone = f"Everything is locked, and the first key has to stay for the sake of {first} TB.", "good"
    else:
        said, tone = "Everything is locked with the second key, and the first one can be deleted. It took a second long cleaning.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Turn it on, and wait or clean",
    L(novice="Choose how long ago encryption was turned on, how much is replaced each month, and what else was done. Look how long it takes if one only waits.",
      standard="Choose the months since it was turned on, the monthly replacement and what else was done. Waiting locks everything only after the last old backup has gone.",
      expert="Months since enable, monthly churn, and apply-changes, rotation or re-encryption."),
    [("months", "Turned on", [("today", 0), ("a month ago", 1), ("3 months ago", 3), ("6 months ago", 6), ("10 months ago", 10), ("20 months ago", 20)], 1),
     ("renewed", "Replaced each month", [(f"{n} TB", n) for n in (5, 10, 20)], 1),
     ("deed", "And then", [("nothing else", "nothing"), ("the command and a long cleaning", "cleaning"), ("the same, and a month with a new key", "rotated"),
                           ("the same, and the old key replaced", "replaced")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The first key, and what it locks",
    second="The second key, and what it locks",
    good="As it should be",
    warn="Open to a thief, or shut to the owner",
    off="Off, or nothing special",
    ledger={"Lies open": "warn", "Locked with the first key": "on", "Locked with the second key": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
