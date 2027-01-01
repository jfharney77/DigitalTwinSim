"""People on the left, keys next to them, doors behind the keys, and the cluster on the right.

Yellow is locked, blue is ordinary, orange is refused or in the wrong hands.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("tool", "person", "A tool that needs root", (1, 1, 17, 12), dict(
        novice="A program the IT team would like to use. It only works with the master key. Drawn here, and not a part of the cluster.",
        standard="Drawn here, not a part: a maintenance tool that can only run as root.", expert="Root-only tooling.")),
    _r("thief", "person", "A thief", (1, 16.5, 17, 12), dict(
        novice="Someone who has stolen the best password in the house and wants to delete everything.",
        standard="Drawn here, not a part: an intruder with the administrator's password.", expert="Attacker with compadmin.")),
    _r("owner", "person", "The owner", (1, 32, 17, 12), dict(
        novice="The company that bought the cluster. It said yes to the strict mode on the first day, and that yes can't be taken back.",
        standard="Drawn here, not a part: the rightful owner. To the lock the owner is one more person without a key.", expert="Customer.")),
    _r("root", "key", "Root, the master key", (25, 1, 17, 12), dict(
        novice="The account that may do everything. In the strict mode it is switched off for good, so nobody can use it, steal it or give it back.",
        standard="The account that can do everything. The strict mode disables it, and nothing brings it back, not even removing the license.",
        expert="UID 0. Login disabled in compliance mode.")),
    _r("compadmin", "key", "Administrator, called compadmin", (25, 16.5, 17, 27.5), dict(
        novice="The account that takes root's place. It has a list of things it may do. Deleting a locked file isn't on the list.",
        standard="compadmin, the administrator of a strict cluster. It may run a fixed list of commands and can't delete a locked file before its time.",
        expert="compadmin, sudo-limited.")),
    _r("clock", "folder", "The lock's own clock", (49, 1, 14, 12), dict(
        novice="Decides whether six years have passed. Nobody can set it forward to open the lock sooner.",
        standard="A separate clock for the locks. Neither root nor compadmin can change it.", expert="Compliance clock.")),
    _r("archive", "folder", "Door to the records", (49, 16.5, 14, 12), dict(
        novice="The records that the law wants kept. The door opens for reading. For deleting it stays shut until the time is over.",
        standard="Folders with locked files. They can be read, and not changed or deleted until their time is over.", expert="Compliance SmartLock directory, WORM.")),
    _r("ordinary", "folder", "Door to ordinary files", (49, 32, 14, 12), dict(
        novice="Everyday files with no lock on them. People change them all the time, and a thief can delete them.",
        standard="Regular folders without a lock. The strict mode does nothing for them.", expert="Regular directories, unprotected.")),
    _r("store", "cluster", "The cluster, a square for 10 TB", (69, 1, 30, 43), dict(
        novice="All the room there is, 300 terabytes. Yellow squares are locked records, blue ones are ordinary files, dark ones are free.",
        standard="A PowerScale cluster with 300 TB. Yellow: locked. Blue: ordinary files. Dark: free.", expert="300 TB. Yellow WORM, blue regular, dark free."), grid=[6, 5]),
    _r("license", "paper", "License", (1, 48, 17, 9.5), dict(
        novice="The paper that says the lock has been paid for. It must be there on the first day. Taking it away later doesn't open anything.",
        standard="The SmartLock license. It is needed when the mode is chosen. Removing it later doesn't bring root back.", expert="SmartLock license.")),
    _r("mode", "switch-once", "The cluster's mode", (25, 48, 17, 9.5), dict(
        novice="A switch that can be moved once, on the first day. After that it stays where it is.",
        standard="Ordinary or strict, which Dell calls enterprise and compliance. Chosen during the first setup, and strict is final.", expert="Enterprise or compliance; one-way.")),
    _r("backup", "copy", "Copy of ordinary files", (49, 48, 14, 9.5), dict(
        novice="A copy of the everyday files, kept somewhere else. The lock doesn't protect those files, so they need it.",
        standard="A backup of the unlocked files outside this cluster.", expert="External backup.")),
    _r("second-cluster", "copy", "A second cluster", (69, 48, 30, 9.5), dict(
        novice="Another file store, an ordinary one. It is the way out for an owner who has changed their mind. The other would be to erase the first one with all its records.",
        standard="A new cluster in the ordinary mode. The way out, since the first one can't be changed back.", expert="Enterprise-mode cluster.")),
]

ANATOMY = IdeaAnatomy(
    id="smartlock-compliance", name="PowerScale SmartLock compliance mode", tagline="A file store that gives up its master key on the first day",
    height=58.5, left_caption="Those who want something", right_caption="What it is about",
    kind_labels={"person": "people and their tools", "key": "accounts, the keys", "folder": "folders and the clock", "cluster": "the cluster", "paper": "license", "switch-once": "the mode",
                 "copy": "copies elsewhere"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Some companies must keep records in such a way that nobody can delete them, not even the company. A lock alone doesn't do that, because on every computer there is an account called root that can "
               "take locks apart. Dell's PowerScale file stores have a strict mode that switches root off on the first day, for good. A thief with the best password then can't touch a locked file. Neither can "
               "the owner, and there is no way back to an ordinary store. Dell itself says to choose it only if a law asks for it.",
        plain="A strict mode for a file store. It switches off the all-powerful account for good, so nobody can delete a locked file before its time. It is chosen on the first day and can't be undone.",
        standard="SmartLock is the file lock of Dell's PowerScale clusters. In its compliance mode the cluster also gives up its root account, while it is being set up. An account with a fixed list of rights "
                 "takes over, and the lock gets a clock that nobody can set. Locked files are then safe from a stolen password and from their owner. There is no way back, so Dell advises it only where a "
                 "law requires it.",
        technical="Compliance mode disables root at initial configuration, adds compadmin with sudo-limited commands and an immutable compliance clock. Committed files can't be deleted before expiry. The mode "
                  "can't be reverted, and removing the license doesn't restore root.",
        expert="WORM with no superuser: root off, compadmin plus sudo list, compliance clock. Irreversible. For SEC 17a-4(f) obligations only, by Dell's own advice."),
    stats=[Stat(label="Chosen", value="once, during the first setup"), Stat(label="Way back", value="none"), Stat(label="Who can delete a locked file early", value="nobody"),
           Stat(label="Administrator's account", value="compadmin"), Stat(label="Made for", value="SEC rule 17a-4(f)"), Stat(label="Cluster in the story", value="300 TB, illustrative")],
)
