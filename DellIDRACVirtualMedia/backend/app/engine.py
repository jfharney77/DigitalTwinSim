"""A disc of 6 GB that is read from a laptop far away, or from a shelf nearby.

The ledger splits the disc into what the server has read by way of the laptop,
what it has read from the share, and what it hasn't read yet.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DISC_GB, GB_PER_SQUARE, HALL_MBPS, HOME_MBPS, LID_SHUT_AT
from .leveling import L

ACT_PHASE = "disc"
ACT_TITLE = "Install a server from a file on your laptop, and shut the lid"
INTRO = L(
    novice="A new server is standing in another city, with nothing on it. You can install it from your kitchen. You open its screen in a browser, choose a file on your laptop, and the server takes "
           "that file for a disc in a drive of its own. Follow the 6 gigabytes of that disc, and see what happens when the laptop is shut.",
    standard="iDRAC Virtual Media lets a server start from a file on somebody's laptop as if it were a disc. Every byte the server reads comes over the laptop's line, and the disc is there only for "
             "as long as the window with the server's screen is open. A file on a share near the server is the other way.",
    expert="Client-side virtual media against Remote File Share: whose uplink carries the ISO, and what ends the mount.")


def minutes(gb: float, mbps: float) -> float:
    """How long ``gb`` gigabytes take on a line of ``mbps`` megabits a second."""
    return gb * 8000 / mbps / 60


def read_by(minute: float, mbps: float) -> float:
    """The gigabytes of the disc that have come across after ``minute`` minutes."""
    return min(DISC_GB, round(minute * 60 * mbps / 8000, 6))


def by_laptop(mbps: float, minute: float, lid_shut_at: float | None) -> float:
    """What the server has of a disc on the laptop. Once the lid is shut before the end, nothing counts."""
    if lid_shut_at is not None and lid_shut_at <= minute and lid_shut_at < minutes(DISC_GB, mbps):
        return 0.0
    return read_by(minute, mbps)


def book(laptop: float, share: float):
    return ledger("Where the 6 GB of the disc are", "GB",
                  [("Read by way of the laptop", laptop), ("Read from the share", share), ("Not read yet", round(DISC_GB - laptop - share, 6))], "The whole disc", "arithmetic")


def _squares(laptop: float, share: float) -> list:
    a, b = round(laptop / GB_PER_SQUARE), round(share / GB_PER_SQUARE)
    return [("on", a), ("second", b), ("off", round(DISC_GB / GB_PER_SQUARE) - a - b)]


def _step(label: str, when: str, prose: dict[str, str], *, laptop: float, share: float, minute: str, window: str, drive: str, drive_tone: str, own: str, own_tone: str, lit, looks=(), lines=(),
          hold: int = 3) -> dict:
    base = [
        look("window", window, tone="on" if window == "open" else "off"),
        look("drive", drive, tone=drive_tone, cells=_squares(laptop, share)),
        look("own-disks", own, tone=own_tone),
        look("clock", minute, tone="on"),
        *looks,
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["drive", "window", *lit], looks=base, lines=lines, hold=hold, book=book(laptop, share),
                readouts=[readout("the disc is on", "the share" if share or "share" in lit else "the laptop"), readout("read so far", f"{laptop + share:g} of {DISC_GB} GB")])


def simulate() -> list[IdeaState]:
    whole = minutes(DISC_GB, HOME_MBPS)
    near = minutes(DISC_GB, HALL_MBPS)
    half = by_laptop(HOME_MBPS, LID_SHUT_AT, None)
    held = line("window", "idrac", label="held open", tone="on", weight=0.1)
    copied = LID_SHUT_AT + whole
    return number([
        step(L, SETUP, "A server with nothing on it", dict(
            novice="On the right is a new server in a data centre, in another city. Its disks are empty, so it can't start. In the old days somebody travelled there with a disc in their bag. The small "
                   "computer inside the server, called iDRAC, is already awake and can be reached over the network.",
            standard="On the right, a new server in a data centre far away. Its disks are empty. Its iDRAC, a small computer that runs even when the server is off, already answers over the network.",
            expert="Bare-metal host, no OS. iDRAC reachable out of band."),
             when="Monday, 09:00", lit=["server", "idrac", "own-disks"], looks=[look("own-disks", "empty", tone="off"), look("idrac", "awake", tone="good")]),
        step(L, SETUP, "Its screen, on a laptop at home", dict(
            novice="On the left is a laptop on a kitchen table. In its browser is a window that shows the server's own screen. On the laptop also lies a file with everything that was once on an "
                   "installation disc. The function to use it from here is part of the dearer licences.",
            standard="On the left, a laptop on a kitchen table. A browser window shows the server's screen, and the installation disc is a file on the laptop. Using that file needs an Enterprise or "
                     "Datacenter licence for the iDRAC.",
            expert="Virtual console open, ISO local. Enterprise or Datacenter licence."),
             when="Monday, 09:05", lit=["laptop", "window", "file", "home-line"], lines=[line("window", "idrac", label="shows the screen", tone="on", weight=0.1)],
             looks=[look("window", "open", tone="on"), look("file", f"{DISC_GB} GB", tone="on"), look("home-line", f"{HOME_MBPS} Mb/s", tone="on")]),
        _step("The server takes a file for a disc", "minute 0", dict(
            novice="You choose the file and say that this is the disc. Inside the server a drive appears that doesn't exist. The server can't tell. It finds a disc in it and starts from it, although "
                   "nobody has brought one.",
            standard="The file is named as the disc. The iDRAC shows the server a DVD drive that isn't there, and the server starts from it. A server with nothing on it now runs from a disc that nobody "
                     "has brought.",
            expert="Local ISO mapped as a virtual CD/DVD; one-time boot from it."),
              laptop=0, share=0, minute="0", window="open", drive="a disc is in", drive_tone="on", own="empty", own_tone="off", lit=["file", "home-line", "idrac"],
              looks=[look("file", f"{DISC_GB} GB", tone="on"), look("first-try", "the drive", tone="on")], lines=[held, line("file", "home-line"), line("home-line", "idrac"), line("idrac", "drive")]),
        _step("Half of it has come across", f"minute {LID_SHUT_AT}", dict(
            novice="Every file that the server wants from the disc has to come from the kitchen table. It goes out over the home line, in the direction that is usually the slow one. After twenty minutes "
                   "half of the disc has arrived.",
            standard=f"Every byte the server reads leaves the laptop over the home line, in the slow direction. At {HOME_MBPS} megabits a second, {half:g} of the {DISC_GB} GB have arrived after "
                     f"{LID_SHUT_AT} minutes. The whole disc needs {whole:g}.",
            expert=f"Bound by the client's uplink: {half:g} GB in {LID_SHUT_AT} min at {HOME_MBPS} Mb/s."),
              laptop=half, share=0, minute=f"{LID_SHUT_AT}", window="open", drive=f"{half:g} of {DISC_GB} GB", drive_tone="on", own="half written", own_tone="warn", lit=["file", "home-line", "idrac"],
              looks=[look("file", f"{DISC_GB} GB", tone="on"), look("home-line", f"{HOME_MBPS} Mb/s", tone="on"), look("first-try", "the drive", tone="on")],
              lines=[held, line("file", "home-line"), line("home-line", "idrac"), line("idrac", "drive"), line("drive", "own-disks", tone="on")]),
        _step("The lid is shut", f"minute {LID_SHUT_AT}, a moment later", dict(
            novice="Someone needs the table and shuts the laptop. The window closes, and with it the disc is gone from the drive, in the middle of the work. The server is left half installed. Nothing in it "
                   "is broken, but it has to begin again from the start.",
            standard="The laptop is shut and the window with it. Dell's page says that the disc goes when the window goes. The installation loses its disc halfway and has to begin again, so the "
                     f"{half:g} GB that had come across are worth nothing.",
            expert="Console session ends, virtual media drops, install aborts. Zero carried over."),
              laptop=by_laptop(HOME_MBPS, LID_SHUT_AT, LID_SHUT_AT), share=0, minute=f"{LID_SHUT_AT}", window="closed", drive="no disc", drive_tone="warn", own="half written", own_tone="warn",
              lit=["laptop", "own-disks"], looks=[look("file", "asleep", tone="off"), look("home-line", "silent", tone="off"), look("first-try", "the drive", tone="off")],
              lines=[line("window", "idrac", label="cut", tone="warn", weight=0.1, moving=False)], hold=5),
        _step("The file goes to a share near the server", f"minute {copied:g}", dict(
            novice="Now you do it the other way. You open the laptop again and copy the file to another computer that stands near the server. Such a place for files is called a share. It is the same slow "
                   "line, so it takes the same forty minutes. But it has to be done only once, and after that the laptop may be shut.",
            standard=f"The file is copied to a share, a folder on another computer in the same data centre. Over the same line that takes the same {whole:g} minutes. It is needed once, however many servers "
                     "are to be installed, and then the laptop is no longer part of it.",
            expert=f"ISO staged on a CIFS, NFS or HTTP share in the hall. {whole:g} min once, over the same uplink."),
              laptop=0, share=0, minute=f"{copied:g}", window="closed", drive="no disc", drive_tone="off", own="half written", own_tone="warn", lit=["file", "home-line", "share"],
              looks=[look("file", f"{DISC_GB} GB", tone="on"), look("home-line", f"{HOME_MBPS} Mb/s", tone="on"), look("share", f"{DISC_GB} GB here", tone="second"),
                     look("first-try", "the drive", tone="off")], lines=[line("file", "home-line"), line("home-line", "share")]),
        _step("The server reads it from the share", f"minute {copied + near:g}", dict(
            novice="The iDRAC is told to use the file on the share. The same drive that doesn't exist now has a blue disc in it, and the road to it is short and wide. The disc is across in a minute. The "
                   "laptop can be on a train.",
            standard=f"The iDRAC takes the file from the share, in blue. At {HALL_MBPS} megabits a second the disc is read in {near:g} minute, and no window has to stay open. In real life the "
                     "server's own unpacking and writing takes longer than that.",
            expert=f"Remote File Share mount: {near:g} min at {HALL_MBPS} Mb/s, independent of the console session."),
              laptop=0, share=read_by(near, HALL_MBPS), minute=f"{copied + near:g}", window="closed", drive=f"{DISC_GB} of {DISC_GB} GB", drive_tone="second", own="installed", own_tone="good",
              lit=["share", "idrac", "own-disks"], looks=[look("file", "asleep", tone="off"), look("share", f"{DISC_GB} GB here", tone="second"), look("first-try", "the drive", tone="on")],
              lines=[line("share", "idrac", tone="second", weight=1), line("idrac", "drive", tone="second", weight=0.8), line("drive", "own-disks", tone="second")], hold=4),
        _step("The disc is still in the drive", "the next morning", dict(
            novice="A disc from a share doesn't go away by itself. It stays in the drive until somebody takes it out. If the server is told to look in the drive first, it starts the installation "
                   "again the next time it is switched on, and an installation that asks no questions would write over everything. So take the disc out when the work is done.",
            standard="The share stays connected until somebody disconnects it. A server that still tries the drive first will start the installer again at its next restart, and an unattended one would "
                     "begin to overwrite what is there. Dell recommends disconnecting the disc after the installation.",
            expert="RFS persists until detached. Leave optical first in the boot order and an unattended install loops."),
              laptop=0, share=DISC_GB, minute="next day", window="closed", drive="still in", drive_tone="warn", own="at risk", own_tone="warn", lit=["first-try", "share", "own-disks"],
              looks=[look("file", "asleep", tone="off"), look("share", "still tied", tone="second"), look("first-try", "the drive", tone="warn")],
              lines=[line("share", "idrac", tone="second", weight=0.2), line("idrac", "drive", tone="second", weight=0.2)], hold=4),
    ])


def _span(m: float) -> str:
    m = round(m, 1) if m < 10 else round(m)
    return f"{m:g} minute" + ("" if m == 1 else "s")


def _answer(place: str, mbps: int, lid: int | None):
    home = minutes(DISC_GB, mbps)
    near = minutes(DISC_GB, HALL_MBPS)
    if place == "ready":
        return book(0, DISC_GB), f"The server reads the whole disc in {_span(near)}, and neither the home line nor the lid matters. Take the disc out afterward.", "good"
    in_time = lid is None or lid >= home
    if place == "laptop":
        if in_time:
            return book(DISC_GB, 0), f"The disc is across after {_span(home)}, with the laptop open all the time.", "on"
        return book(0, 0), f"The lid is shut after {lid} minutes, and the disc needed {_span(home)}. It is gone from the drive, and the installation has to begin again.", "warn"
    if in_time:
        return book(0, DISC_GB), f"Copying takes {_span(home)}, and the server needs {_span(near)} more. After the copying, the laptop may be shut.", "good"
    return book(0, 0), f"The lid is shut after {lid} minutes, and copying needed {_span(home)}. There is no whole file on the share yet, so the server has nothing to read.", "warn"


WHAT_IF = what_if(
    "Choose the road, and when the lid is shut",
    L(novice="Choose where the disc lies, how fast your line sends, and when the laptop is shut. Look for the line that is just fast enough to be finished before the lid closes.",
      standard="Choose where the disc lies, how fast the laptop's line sends and when the lid is shut. The disc has 6 GB, and the hall carries 800 megabits a second.",
      expert="Mount type × client uplink × session length, for a 6 GB image."),
    [("place", "Where the disc is", [("on the laptop", "laptop"), ("on a share, copied from the laptop first", "copy"), ("on a share already", "ready")], 0),
     ("line", "The laptop's line sends", [(f"{n} Mb/s", n) for n in (5, 10, 20, 50, 100, 300)], 2),
     ("lid", "The lid is shut", [("after 5 minutes", 5), ("after 20 minutes", 20), ("after 45 minutes", 45), ("after 2 hours", 120), ("not at all", None)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The laptop and what comes from it",
    second="The share and what comes from it",
    good="Awake, or installed",
    warn="Cut off, half written, or at risk",
    off="Not read yet, or not in use",
    ledger={"Read by way of the laptop": "on", "Read from the share": "second", "Not read yet": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
