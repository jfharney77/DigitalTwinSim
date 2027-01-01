"""100 computers and one storage box: whose line is sealed, whose can be read, and who is turned away.

Encryption needs two. A computer that doesn't know SMB3 is either let in as
before or refused, and a second setting decides which.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COMPUTERS, OLD, RECONNECTED, SHARES, SIDE_SHARES
from .leveling import L

ACT_PHASE = "seal"
ACT_TITLE = "Switch on encryption, and count who is sealed"
INTRO = L(
    novice="Files travel from a storage box to the desks over the network, and anybody who listens on the way can read them. One setting seals them. But sealing takes two, and some old machines don't know how. Watch what becomes of them "
           "when the setting is on.",
    standard="SMB encryption on a PowerScale box seals the traffic of every computer that speaks SMB3. Older ones can't, and the first setting lets them in as before. A second setting turns them away.",
    expert="support-smb3-encryption against reject-unencrypted-access: who stays in clear text.")


def fate(old: int, encrypt: bool, reject: bool, reconnected: int | None = None, computers: int = COMPUTERS) -> tuple[int, int, int]:
    """Computers sealed, open and turned away. ``reconnected`` counts those with a session newer than the setting."""
    if not encrypt:  # The second setting has no effect on its own.
        return 0, computers, 0
    sealed = min(computers - old, computers if reconnected is None else reconnected)
    rest = computers - sealed
    return (sealed, 0, rest) if reject else (sealed, rest, 0)


def reachable(open_computers: int, side_door: bool) -> int:
    """Shares that somebody can use over a line that can be read."""
    return 0 if not open_computers else SIDE_SHARES if side_door else SHARES


def book(parts: tuple[int, int, int]):
    return ledger("The 100 computers", "computers", [("Sealed", parts[0]), ("Open, anyone can read along", parts[1]), ("Turned away", parts[2])], "All computers", "arithmetic")


def _step(label: str, when: str, parts: tuple[int, int, int], prose: dict[str, str], *, encrypt: bool, reject: bool, side: bool = False, hold: int = 3) -> dict:
    sealed, open_, away = parts
    shares = reachable(open_, side)
    main_open = open_ > 0 and not side
    looks = [
        look("computers", f"{sealed} sealed" if sealed else "none sealed", tone="good" if sealed else "warn", cells=[("good", sealed), ("warn", open_), ("second", away)]),
        look("scanner", "turned away" if away else "works, in the open", tone="second" if away else "warn"),
        look("encrypt", "on" if encrypt else "off", tone="on" if encrypt else "off"),
        look("reject", ("on here" if side else "on") if reject else "off", tone="on" if reject else "off"),
        look("sealed-line", f"{sealed} computers" if sealed else "nobody", tone="good" if sealed else "off"),
        look("open-line", f"{open_} computers" if open_ else "nobody", tone="warn" if open_ else "off"),
        look("main-zone", f"open lines reach {'all' if main_open else 'none'}", tone="warn" if main_open else "good", cells=[("warn" if main_open else "good", SHARES)]),
        look("side-zone", "open lines reach this one" if side else "not set up", tone="warn" if side else "off", cells=[("warn" if side else "off", SIDE_SHARES)]),
    ]
    lines = []
    if sealed:
        lines += [line("computers", "sealed-line", tone="good", weight=sealed / COMPUTERS), line("sealed-line", "main-zone", tone="good", weight=sealed / COMPUTERS)]
    if open_:
        few = max(0.12, open_ / COMPUTERS)
        lines += [line("scanner", "open-line", tone="warn", weight=0.12), line("open-line", "side-zone" if side else "main-zone", tone="warn", weight=few)]
        if open_ > OLD:
            lines.append(line("computers", "open-line", tone="warn", weight=few))
    if away:
        lines.append(line("scanner", "open-line", tone="second", weight=0.12, moving=False))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["computers", "scanner", "encrypt", "reject", "sealed-line", "open-line", "main-zone", *(["side-zone"] if side else [])], looks=looks, lines=lines, hold=hold,
                book=book(parts), readouts=[readout("shares that an open line can reach", f"{shares} of {SHARES}"), readout("computers turned away", str(away))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A box of files, and 100 computers", dict(
            novice="On the right is a storage box. It holds the files of a whole company in twelve shared folders. On the left are 100 computers, one square for each, that open files from it all day. A scanner in the hall stores its pictures there too.",
            standard="A PowerScale storage box with twelve shared folders, and 100 computers that use them over the network. The protocol between them is called SMB. A scanner in the hall belongs to the 100.",
            expert="OneFS cluster, 12 SMB shares, 100 clients."),
             when="Friday", lit=["computers", "scanner", "main-zone"]),
        step(L, SETUP, "Eight of them are old", dict(
            novice="To seal what travels, the box and the computer have to agree on a secret first. Newer machines know how. It came with a version of the language called SMB3, in Windows 8 and Windows Server 2012. Eight machines here are older, and the "
                   "scanner is one of them. They have no word for it.",
            standard="Encryption came with SMB3, which Windows has had since Windows 8 and Windows Server 2012. Eight of the 100 are older, the scanner among them. They speak SMB2 or SMB1, where sealing doesn't exist.",
            expert="92 SMB3-capable, 8 limited to SMB2 or SMB1."),
             when="the same day", lit=["computers", "scanner"],
             looks=[look("computers", f"{OLD} don't know SMB3", tone="warn", cells=[("off", COMPUTERS - OLD), ("warn", OLD)]), look("scanner", "one of the eight", tone="warn")]),
        _step("As delivered", "Monday, 08:00", fate(OLD, False, False), dict(
            novice="Nothing has been set yet. All the files travel in the open, like postcards. Anybody who gets into the network between the desks and the box can read them.",
            standard="Encryption is off as delivered. All 100 computers send and receive in the open, and whoever listens on the network can read every share.",
            expert="Default: no SMB encryption. 100 in clear text."), encrypt=False, reject=False),
        _step("Encryption is switched on", "Monday, 08:10", fate(OLD, True, False, RECONNECTED), dict(
            novice="The administrator switches encryption on. Not much happens at first. The setting counts for new connections, and many computers are still holding an old one. A third have connected again and are sealed.",
            standard="Encryption is switched on. It counts for new connections. After a few minutes a third of the computers have one, and the others go on in their old session as before.",
            expert="Enabled; existing sessions persist. 33 renegotiated."), encrypt=True, reject=False),
        _step("The setting is on, and eight are open", "Monday, 12:00", fate(OLD, True, False), dict(
            novice="By noon everybody has connected again, and 92 computers are sealed. The settings page says that encryption is on. It is, for those who can. The other eight were let in as before, and what they send and fetch can still be read, from "
                   "every one of the twelve folders. Nobody gets a message about it.",
            standard="By noon all have connected anew. 92 are sealed. The eight old ones can't be, and the setting lets them in as before, to all twelve shares. Dell's own name for it says so, if one reads to the end: encryption \"on "
                     "encryption-capable SMB clients\".",
            expert="92 encrypted, 8 in clear on all shares. \"Both encrypted and unencrypted clients are allowed access.\""), encrypt=True, reject=False, hold=5),
        _step("Nothing unsealed gets in", "Tuesday, 08:00", fate(OLD, True, True), dict(
            novice="There is a second setting: turn away everything that isn't sealed. Now no line can be read any more. The price stands in the hall. The scanner can't store its pictures, and the seven others can't reach the box either.",
            standard="The second setting, Reject Unencrypted Access, turns away whoever can't encrypt. Nothing on the network can be read now. The eight old machines are out, and the scanner in the hall has stopped working.",
            expert="reject-unencrypted-access on: 0 in clear, 8 refused."), encrypt=True, reject=True, hold=4),
        _step("A side door with one folder", "Wednesday", fate(OLD, True, False), dict(
            novice="The administrator makes a second entrance, called an access zone, with its own settings and a single folder behind it. The eight go there. Their lines can still be read, and the count is the same as on Monday. But a listener now gets one "
                   "folder and not twelve. What is in that folder has to be fit for a postcard.",
            standard="The eight get an access zone of their own, where unencrypted access is allowed, with one folder in it. The main zone goes on turning away what isn't sealed. The count is the same as on Monday at noon. What an open line can reach has "
                     "shrunk from twelve shares to one.",
            expert="Separate access zone, reject off, one share. Exposure down from 12 shares to 1."), encrypt=True, reject=True, side=True, hold=4),
    ])


def _answer(old: int, encrypt: str, others: str):
    on = encrypt == "on"
    sealed, open_, away = parts = fate(old, on, others == "away")
    who = lambda n: f"{n} computer{'' if n == 1 else 's'}"  # noqa: E731
    if not on:
        said, tone = ("Everything can be read. Turning away what isn't sealed has no effect while encryption is off." if others == "away" else f"Everything can be read, from all {SHARES} shares." if others == "in" else
                      "Everything can be read. A zone of its own for the old ones helps nobody while encryption is off."), "warn"
    elif not old:
        said, tone = "All 100 are sealed. Nobody is old, so the second setting turns nobody away and can be on from the start.", "good"
    elif others == "away":
        said, tone = f"Nothing can be read, and {who(away)} can't get in at all.", "second"
    elif others == "zone":
        said, tone = f"{who(open_)} can still be read along with, and {'it reaches' if open_ == 1 else 'they reach'} one folder and not {SHARES}.", "warn"
    else:
        said, tone = f"{sealed} are sealed. {who(open_)} can still be read along with, and {'it reaches' if open_ == 1 else 'they reach'} all {SHARES} shares.", "warn"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Set up your own box",
    L(novice="Choose how many old machines there are, whether encryption is on, and what happens to those who can't encrypt. Look for the setting that leaves nobody readable, and for what it costs.",
      standard="Choose the number of old machines and both settings, and look once everybody has connected anew. Try the second setting while encryption is off.",
      expert="Legacy count, encryption, and policy for unencrypted clients; steady state after reconnects."),
    [("old", "Computers without SMB3", [(str(n), n) for n in (0, 1, OLD, 20, 50)], 2),
     ("encrypt", "Encryption", [("off, as delivered", "off"), ("on", "on")], 1),
     ("others", "Whoever can't encrypt", [("comes in as before", "in"), ("is turned away", "away"), ("gets a zone of its own", "zone")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A setting that is on",
    second="Turned away at the entrance",
    good="Sealed, nobody can read along",
    warn="Open, anyone on the line can read along",
    off="Off, or nobody there",
    ledger={"Sealed": "good", "Open, anyone can read along": "warn", "Turned away": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
