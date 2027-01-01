"""A store with a hundred squares, an entrance where new backups get a lock, and two people who would like to read them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("display", "screen", "What the screen says", (2, 2, 32, 9), dict(
        novice="What the administrator sees when they ask whether encryption is on. The answer is true. It just says nothing about the data that were there before.",
        standard="The state of encryption as the system reports it. On means that new data are encrypted, and it says nothing about the old ones.",
        expert="Encryption status. Enabled refers to new ingest, not to coverage.")),
    _r("incoming", "flow", "Nightly backups", (2, 16, 13, 20), dict(
        novice="What comes in each night: fresh copies of the company's data. In this story they add up to 10 terabytes a month after everything that is already there has been left out.",
        standard="The nightly backups. In this story 10 TB a month are left of them once duplicates have been taken out.",
        expert="Ingest, 10 TB a month post-dedupe.")),
    _r("gate", "flow", "The lock at the entrance", (21, 16, 13, 20), dict(
        novice="Here each new piece gets its lock before it is laid on the disks, if encryption is on. What is inside already doesn't pass here again.",
        standard="New data are freed of duplicates, packed, and then encrypted with the newest key. Only what comes in passes here.",
        expert="Inline path: dedupe, compress, encrypt with the active key.")),
    _r("store", "disks", "100 TB on the disks, newest on top", (40, 2, 36, 34), dict(
        novice="Everything the store holds, one square for each terabyte, with the newest in the top row. Orange lies open. Yellow is locked with the first key and blue with the second.",
        standard="The contents of the disks, one square for each TB. Orange is not encrypted, yellow has the first key, blue the second.",
        expert="Post-compression capacity by encryption state: clear, key 1, key 2."), grid=[10, 10]),
    _r("cleaning", "helper", "The cleaning run", (40, 42, 36, 10.5), dict(
        novice="A program that goes through the store regularly and carries out what has expired. When told to, it also takes every remaining piece, locks it and puts it back. That makes it far slower, and it needs free space for it.",
        standard="The regular cleaning. After the second command it also rewrites everything that isn't encrypted yet. It then takes much longer and needs enough free space.",
        expert="GC. With apply-changes pending it copies every clear container forward, encrypted.")),
    _r("keys", "key", "Bunch of keys", (2, 42, 15, 10.5), dict(
        novice="The keys the store has used so far. No key may go while something is still locked with it.",
        standard="All keys in use, the newest for writing and the older ones for reading. A key can go only when no data hang on it.",
        expert="Key table: one Activated-RW, the rest read-only."), grid=[2, 1]),
    _r("word", "key", "The passphrase", (21, 42, 13, 10.5), dict(
        novice="One long word that opens the box with all the keys. If the store is locked and nobody knows the word, the data are lost for good.",
        standard="The passphrase protects the keys themselves. If the system is locked and the passphrase is lost, the data are gone. Dell has no back door.",
        expert="System passphrase wrapping the keys. Lost while locked: unrecoverable.")),
    _r("thief", "reader", "A thief could read", (82, 2, 16, 22), dict(
        novice="What somebody could read who carried off all the disks of this store. It is a thought and not a part. It is the reason for encrypting at all.",
        standard="Drawn here, not a part: how much the disks of this store would give away to a thief who took them all.",
        expert="Exposure if the disks are stolen."), gauge="up"),
    _r("owner", "reader", "The owner can read", (82, 30, 16, 22.5), dict(
        novice="What the company itself can fetch back from its store. That should be everything, always.",
        standard="Drawn here, not a part: how much of its own backups the company can still read.",
        expert="Restorable data."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="data-domain-encryption", name="Data Domain encryption", tagline="Locks the backups on the disks, from the day it is turned on",
    height=54.5, left_caption="New backups come in", right_caption="Who can read them",
    kind_labels={"screen": "what is shown", "flow": "way in", "disks": "disks", "helper": "cleaning", "key": "keys and passphrase", "reader": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A Data Domain is a store for a company's backups. It can lock them, so that nobody who carries off the disks can read anything. But the switch for it works only from the moment it is turned. Everything that was there "
               "before stays as it was, and since backups are kept for months, that is nearly all of it. To lock the old ones too, somebody has to give a second command, and then a long cleaning run goes through the whole store. "
               "And whoever locks the store and loses the passphrase is locked out as well.",
        plain="Encryption on this backup store works only for what comes in after it was turned on. The old backups stay open until they are replaced, or until somebody orders a long cleaning that locks them too.",
        standard="Data Domain encrypts backups on its disks from the moment the function is turned on. What was there before stays open until it expires, or until a second command makes the next cleaning read, encrypt and rewrite "
                 "all of it. A new key works the same way, so old keys have to be kept. If a locked system loses its passphrase, the data are lost to the owner as well.",
        technical="Inline encryption after dedupe and compression, for new ingest only, after a file system restart. apply-changes queues existing containers for re-encryption in the next GC cycle. Rotation leaves old keys read-only. "
                  "Locked plus lost passphrase is final.",
        expert="Enabling DARE covers new writes. Coverage of existing data takes apply-changes and a full GC; key deletion needs re-encryption."),
    stats=[Stat(label="Works for", value="what comes in after it is turned on"), Stat(label="For what is there", value="a second command and a long cleaning"), Stat(label="Costs in space", value="roughly 1%"),
           Stat(label="Backups", value="5 to 20% slower, by kind"), Stat(label="Restores", value="5 to 20% slower"), Stat(label="Passphrase lost while locked", value="data lost")],
)
