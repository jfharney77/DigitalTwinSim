"""One night's changes on an array, and the way each gigabyte takes to the backup store.

The ledger splits 2,400 GB into what a server carried, what went straight across,
what the store had already and what was not saved. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CELL_GB, KNOWN_PERCENT, NIGHT_GB, SHARES_GB, VOLUMES_GB
from .leveling import L

ACT_PHASE = "straight"
ACT_TITLE = "Send the porter home, and see what is still waiting"
INTRO = L(
    novice="Every night a company copies the day's changes to a second machine, the backup store. Usually a server stands in the middle and carries everything across, "
           "like a porter. Here the machine that holds the data sends it by itself. Watch what the porter no longer has to do, and what nobody does once the "
           "porter has gone home.",
    standard="A backup usually passes through a server. With Storage Direct Protection a PowerStore array sends its volumes to a Data Domain store by itself, and only "
             "the parts the store lacks. File shares cannot go that way.",
    expert="PowerStore to Data Domain over DD Boost, no backup host. Block only; NAS still needs a mover.")


def night(shares: int, known_percent: int, server: bool, direct: bool = True) -> tuple[int, int, int, int]:
    """One night of 2,400 GB, ``shares`` of it in file shares: gigabytes through the
    server, straight across, already in the store, and not saved."""
    volumes = NIGHT_GB - shares
    if not direct:
        return (NIGHT_GB, 0, 0, 0) if server else (0, 0, 0, NIGHT_GB)
    known = volumes * known_percent // 100
    return (shares if server else 0, volumes - known, known, 0 if server else shares)


def book(porter: int, straight: int, known: int, unsaved: int):
    return ledger("Where the night's changes are", "GB",
                  [("Through the server", porter), ("Straight across", straight), ("In the store already", known), ("Not saved", unsaved)],
                  "One night's changes", "illustrative")


def gb(n: int) -> str:
    return f"{n:,} GB"


def _cells(n: int) -> int:
    return n // CELL_GB


def _step(label: str, when: str, prose: dict[str, str], *, server: bool, direct: bool = True, known: int = KNOWN_PERCENT, server_text: str = "", hold: int = 3) -> dict:
    porter, straight, there, unsaved = night(SHARES_GB, known, server, direct)
    saved = porter + straight + there
    volumes_via_server = porter - SHARES_GB if porter > SHARES_GB else 0
    looks = [
        look("shares", "through the server" if server else "not saved", tone="second" if server else "warn", cells=[("second" if server else "warn", _cells(SHARES_GB))]),
        look("volumes", gb(VOLUMES_GB), tone="second" if volumes_via_server else "on",
             cells=[("second", _cells(volumes_via_server)), ("on", _cells(straight)), ("good", _cells(there))]),
        look("server", server_text or gb(porter), tone="second" if server else "off"),
        look("tonight", f"{saved:,} of {NIGHT_GB:,} GB", tone="warn" if unsaved else "good",
             cells=[("second", _cells(porter)), ("on", _cells(straight)), ("good", _cells(there)), ("off", _cells(unsaved))]),
    ]
    if direct:
        looks.append(look("known", gb(there), tone="good" if there else "warn"))
    lines = []
    if server:
        lines += [line("shares", "server", tone="second", weight=SHARES_GB / NIGHT_GB), line("server", "tonight", tone="second", weight=porter / NIGHT_GB)]
    if volumes_via_server:
        lines.append(line("volumes", "server", tone="second", weight=volumes_via_server / NIGHT_GB))
    if straight:
        lines.append(line("volumes", "tonight", f"{gb(straight)} straight across", tone="on", weight=straight / NIGHT_GB))
    lit = ["volumes", "shares", "tonight", *(["known"] if direct else []), *(["server"] if server else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(porter, straight, there, unsaved),
                readouts=[readout("over the network", gb(porter + straight)), readout("not saved", gb(unsaved))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One day's changes", dict(
            novice="On the left is the machine that holds a company's data, called an array. It keeps two kinds of things. Volumes are like whole disks that it lends to "
                   "servers, for a database for instance. File shares are folders that people open over the network. Since last night 2,400 gigabytes have changed. "
                   "Every small square is 25 of them.",
            standard="The array holds volumes, which servers use like disks, and file shares, which people open as folders. Since last night 2,000 GB changed in volumes "
                     "and 400 GB in shares. One square is 25 GB.",
            expert="Nightly delta: 2,000 GB block, 400 GB file. 25 GB a cell."),
             when="Monday, 22:00", lit=["volumes", "shares"],
             looks=[look("volumes", gb(VOLUMES_GB), cells=[("on", _cells(VOLUMES_GB))]), look("shares", gb(SHARES_GB), tone="second", cells=[("second", _cells(SHARES_GB))])]),
        step(L, SETUP, "Freeze it, then ask what is missing", dict(
            novice="First the array makes a snapshot: it notes how everything looks at this second, which costs it next to nothing. Then it asks the store on the right "
                   "which pieces it has seen before. A store of backups has seen a great deal, because most days look like the day before.",
            standard="The array takes a snapshot and holds it still. Then the two machines compare notes: the array names the pieces, and the store says which it holds "
                     "already. Only the others need to travel.",
            expert="Snapshot, then source-side dedupe over DD Boost: only unseen segments go on the wire."),
             when="a minute later", lit=["snapshot", "volumes", "tonight", "older"],
             looks=[look("snapshot", "taken", tone="good"), look("volumes", gb(VOLUMES_GB), cells=[("on", _cells(VOLUMES_GB))]), look("older", "asked", tone="good")],
             lines=[line("volumes", "tonight", "which of these are new?", weight=0.05)]),
        _step("The old way, through a server", "last year", dict(
            novice="This is how it used to go. A server fetches everything from the array, packs it and brings it to the store. All 2,400 gigabytes pass through this one "
                   "machine, every night. When it is ill, nothing is saved at all.",
            standard="A backup server reads all 2,400 GB from the array and carries them to the store. Everything depends on this one machine and on the two trips across the "
                     "network.",
            expert="Host-based backup: 2,400 GB through one mover."), server=True, direct=False),
        _step("The porter is sent home", "Monday, 22:01", dict(
            novice="Now the array sends its volumes itself. The store has three quarters of them already, in green, so only 500 gigabytes travel. The server isn't needed any "
                   "more, and somebody switches it off. Look at the orange squares. The file shares can't go the new way, and nobody has thought of them.",
            standard="The array sends its volumes straight across: 500 GB travel and 1,500 are in the store already. The server is switched off, and with it goes the only way "
                     "for 400 GB of file shares, which the direct way does not take.",
            expert="Direct: 500 GB sent, 1,500 deduped. Host retired, and 400 GB of NAS is now unprotected."), server=False, server_text="switched off", hold=5),
        _step("The server is back, for the shares", "Tuesday, 22:00", dict(
            novice="The server is switched on again with a much smaller job. It carries the file shares, 400 gigabytes, and nothing else. Everything is saved now. The price is "
                   "that there are two ways to look after and not one.",
            standard="The server returns for the 400 GB of shares only. All 2,400 GB are safe, and 900 cross the network where it was 2,400. The price is two ways of saving to "
                     "watch.",
            expert="Block direct, file via host: 900 GB on the wire, nothing missed, two workflows."), server=True),
        _step("The server breaks down at two", "Wednesday, 02:00", dict(
            novice="In the night the server fails. In the old days that was the end of the whole backup. Tonight the volumes don't notice. Only the shares have to wait until "
                   "somebody repairs it.",
            standard="The server fails in the night. The volumes are saved all the same, because they never pass through it. The 400 GB of shares are not.",
            expert="Host down: block unaffected, NAS misses its window."), server=False, server_text="broken"),
        _step("Four times the usual traffic", "Friday, 22:00", dict(
            novice="The server is well again, and something else is odd. All 2,000 gigabytes of the volumes have to travel, because the store recognises none of it. Somebody has "
                   "scrambled the data with a secret key. The backup is made, and it is a backup of scrambled data. A jump like this is worth an alarm.",
            standard="Somebody has encrypted what changed in the volumes. The store recognises none of it, so 2,000 GB travel where it was 500. The backup is complete, and useless. "
                     "The jump is a warning if a person watches for it; older copies in the store are what helps now.",
            expert="Ransomware pattern: dedupe drops to zero, 2,000 GB sent. Watch the ratio, restore from an older copy."), server=True, known=0, hold=4),
    ])


def _answer(shares: int, known: int, server: bool):
    porter, straight, there, unsaved = night(shares, known, server)
    if unsaved == NIGHT_GB:
        said, tone = "Nothing is saved. Everything is in file shares, and they cannot go straight.", "warn"
    elif unsaved:
        said, tone = f"{gb(unsaved)} of file shares are not saved, and the volumes look fine: {gb(straight)} went straight across.", "warn"
    elif not shares:
        said, tone = f"Everything is in volumes, so a backup server has nothing to carry. {gb(straight)} travel straight across.", "good"
    elif shares == NIGHT_GB:
        said, tone = "Everything goes through the server as before. The direct way changes nothing here.", "second"
    else:
        said, tone = f"All of it is saved. The server carries {gb(porter)} and the array sends {gb(straight)}.", "good"
    return book(porter, straight, there, unsaved), said, tone


WHAT_IF = what_if(
    "Your own night",
    L(novice="Choose how much of the night's 2,400 gigabytes is in file shares, how much the store has seen before, and whether you keep the server. Look for the one case in "
             "which it can really go.",
      standard="Choose how much of the 2,400 GB is in file shares, how much of the rest the store holds already, and whether the server stays. It can go only when there are no "
               "shares.",
      expert="NAS share, dedupe rate, host on or off. The host is redundant only at zero NAS."),
    [("shares", "In file shares", [(gb(n), n) for n in (0, 200, 400, 800, 1600, NIGHT_GB)], 2),
     ("known", "Of the volumes, in the store already", [("none", 0), ("half", 50), ("three quarters", 75), ("nine tenths", 90)], 2),
     ("server", "The backup server", [("kept", True), ("switched off", False)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Volumes, straight to the store",
    second="File shares, and the way through the server",
    good="In the store already, or safe",
    warn="Not saved, or nothing can be left out",
    ledger={"Through the server": "second", "Straight across": "on", "In the store already": "good", "Not saved": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
