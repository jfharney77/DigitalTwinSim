"""Ten disks with their keys, the order, the clock, and whoever wants to read, drawn as blocks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DISKS, FACTS, KEYED
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_KEY = dict(novice="The key that belongs to the disk under it. It was made inside the disk and never leaves it. It is drawn outside so that you can see it. Yellow is the key the data was written with, "
                   "blue is a new one.",
            standard="The disk's own key, drawn outside the disk and really kept inside it. Yellow is the key the data was written with, blue is its replacement.",
            expert="Internal media encryption key. Yellow original, blue regenerated.")
_NEW = dict(novice="A newer disk of 10 terabytes. Everything on it is scrambled with the key above. Yellow means that it can be read, blue that it is still there and is only noise.",
            standard="A 10 TB disk that encrypts everything it stores. Yellow can be read, blue is still there with its key gone.",
            expert="10 TB ISE drive. Yellow readable, blue cryptographically erased.")
#: The pitch that puts every disk, its key and its line to the reader on one vertical.
_X, _PITCH = 24.5, 7.0

REGIONS = [
    _r("reader", "reader", "Whoever wants to read the disks", (20.5, 2, 77, 10), dict(
        novice="Anyone who asks the disks for a file: the server itself, a colleague, or the person who buys the server. The lines show from which disks they get anything.",
        standard="Drawn here, not a part: the server's users today and the next owner tomorrow. A line means that a disk gives back something that can be read.",
        expert="Any reader, authorized or not. Lines are readable paths.")),
    *[_r(f"key-{i + 1}", "key", "Key", (_X + _PITCH * i, 18, 6, 6.5), _KEY) for i in range(KEYED)],
    *[_r(f"disk-{i + 1}", "disk", f"Disk {i + 1}", (_X + _PITCH * i, 30, 6, 24), _NEW, grid=[3, 10]) for i in range(KEYED)],
    _r(f"disk-{DISKS}", "disk", "Old", (_X + _PITCH * KEYED, 30, 6, 24), dict(
        novice="An older disk without a key. What is written to it lies there as it is, so the only way to be rid of it is to write something else over all of it. Orange is the part being written over.",
        standard="An older 10 TB disk without a key. It has to be written over from end to end. Orange is where that is going on, dark is done.",
        expert="Legacy 10 TB drive, no ISE. Full overwrite required."), grid=[3, 10]),
    _r("menu", "console", "The order: Repurpose or Retire", (2, 2, 14, 22.5), dict(
        novice="A menu built into the server. You reach it by pressing F10 while the server starts. It asks which disks to erase and warns several times before it begins. This is a drawing and not the real "
               "screen.",
        standard="The Lifecycle Controller's menu for giving a server away. It lists the disks, warns several times, restarts the server and does the work. Drawn as a block, not as the screen.",
        expert="Lifecycle Controller, Repurpose or Retire. Same engine as racadm systemerase.")),
    _r("clock", "timing", "Time since the order", (2, 30, 14, 24), dict(
        novice="A clock, not a part of the server. It is full after 13.9 hours, when the old disk is done.",
        standard="Drawn here, not a part. It fills up over the 13.9 hours that the old disk needs.",
        expert="Elapsed time, full scale 13.9 h."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="system-erase", name="PowerEdge System Erase", tagline="The part of a Dell server that empties its own disks before it is sold or sent back",
    height=56, left_caption="The order", right_caption="Nine newer disks and an old one",
    kind_labels={"reader": "whoever reads", "key": "keys inside the disks", "disk": "disks", "console": "the server's menu", "timing": "a clock, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Before a server is sold, everything on its disks has to go. On an old disk that means writing over all of it, which takes most of a day. Newer disks scramble whatever they store, "
               "with a key that never leaves the disk. To erase one, the server tells it to throw the key away. The data stays where it is, and nobody can read it any more. That takes "
               "seconds. It also means that a mistake takes seconds, and that nobody can take it back.",
        plain="Newer disks scramble all their data with a key kept inside. To erase such a disk you make it forget the key, which takes seconds however large it is. An old disk has to be written over for "
              "hours. Neither can be undone, and with the quick one there is no time to change your mind.",
        standard="PowerEdge System Erase clears a server's disks before it leaves. Disks that encrypt themselves drop their key and make a new one: the data stays, nobody can read it, and "
                 "90 TB are done in seconds. A disk without a key is written over, which takes 13.9 hours for 10 TB. The quick way has no moment at which you could still stop.",
        technical="Lifecycle Controller and racadm systemerase issue cryptographic erase to ISE and SED drives, independent of capacity, and overwrite SAS and SATA drives without it. NIST SP 800-88 purge for "
                  "the former. No abort window. Disable SEKM first.",
        expert="Crypto erase in O(1), overwrite in O(capacity). Purge level, irreversible, no abort window."),
    stats=[Stat(label="Disks", value="ten of 10 TB, nine with a key (illustrative)"), Stat(label="Disk with a key", value="seconds, at any size"),
           Stat(label="Disk without", value="13.9 hours for 10 TB at 200 MB/s"), Stat(label="Where", value="the server's own menu, or one command"),
           Stat(label="Afterwards", value="the server stays switched off"), Stat(label="Way back", value="none, except a backup")],
)
