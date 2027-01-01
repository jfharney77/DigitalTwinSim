"""A store of 100 terabytes, two locks in front of it, and three people who would like to open them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("thief", "person", "A thief with the password", (1, 1, 15, 13), dict(
        novice="Someone who has stolen the administrator's password and wants the backups gone before asking for ransom. Drawn here, and not a part of the machine.",
        standard="Drawn here, not a part: an intruder who signs in as the administrator.", expert="Intruder with admin credentials.")),
    _r("administrator", "person", "The administrator", (1, 16.5, 15, 13), dict(
        novice="The person who looks after the store. They can do almost everything on it. Opening a strict lock isn't among the things they can do.",
        standard="Drawn here, not a part: the rightful administrator. A strict lock treats them like anyone else.", expert="Admin role: no revert in compliance mode.")),
    _r("support", "person", "Dell's support", (1, 32, 15, 13), dict(
        novice="The people at Dell who help when something goes wrong. There is no master key for them either.",
        standard="Drawn here, not a part. Dell says that its support can't free space on a store full of strict locks.", expert="No vendor override.")),
    _r("backup-lock", "lock", "Lock on the backups", (22, 1, 14, 20.5), dict(
        novice="The lock on the 40 terabytes of backups. The reading says how long it was set for. There is no keyhole.",
        standard="A strict lock on the backups, for a year. It can be made longer and never shorter.", expert="Compliance lock, extend only.")),
    _r("test-lock", "lock", "Lock on the test data", (22, 24.5, 14, 20.5), dict(
        novice="The lock on the test data. It is the same kind of lock. It doesn't know that someone made a mistake.",
        standard="A strict lock on the test data. It holds for as long as was typed, and not for as long as was meant.", expert="Same mode, wrong period.")),
    _r("store", "storage", "The store, one square for each terabyte", (41, 1, 36, 44), dict(
        novice="The disks of the store. Yellow squares are locked backups. Orange squares are test data that were locked too long by mistake. Blue squares aren't locked. Dark squares are free.",
        standard="100 TB of room. Yellow: locked backups. Orange: test data locked by mistake. Blue: not locked. Dark: free.",
        expert="Yellow: locked. Orange: locked in error. Blue: unlocked. Dark: free."), grid=[10, 10]),
    _r("backup-program", "software", "Backup program", (83, 1, 16, 13), dict(
        novice="The program that copies the company's data here every night. It also tells the store how long each copy must be kept.",
        standard="The program that writes the backups and asks for their dates. When a lock runs out, it also has to do the deleting.", expert="Backup application; sets the date, and expires files later.")),
    _r("test-script", "software", "The test team's order", (83, 16.5, 16, 13), dict(
        novice="An order to keep the test data for a while, with a number and a word. The number is seven.",
        standard="The order that puts a date on the test data. One wrong unit in it is enough.", expert="The lock request for the test data.")),
    _r("longest-period", "rule", "Longest lock this folder takes", (83, 32, 16, 13), dict(
        novice="A limit that can be set for each folder. A lock that asks for more than this is refused. It must be set before the mistake, since it does nothing for a lock that already holds.",
        standard="The longest period of the folder tree. Dell requires one to be set, 70 years at most. A request beyond it is refused.",
        expert="max-retention-period of the MTree, up to 70 years.")),
    _r("clock", "clock", "The store's clock", (1, 49.5, 15, 9.5), dict(
        novice="The clock that decides whether a date has come. If someone could set it forward by ten years, every lock would open.",
        standard="The system clock, against which every date is read.", expert="System clock.")),
    _r("second-clock", "clock", "A second clock", (22, 49.5, 14, 9.5), dict(
        novice="Another clock, which only a second person, the security officer, can reset. If the two differ by two weeks within a year, the store shuts its files away and waits for a person.",
        standard="The security clock of the strict kind. At two weeks of difference within a year, the file system switches itself off.", expert="Security clock; two weeks' skew a year disables DDFS.")),
    _r("can-free", "ledger", "What the administrator could delete today", (41, 49.5, 36, 9.5), dict(
        novice="Not a part you can touch. The bar shows how many of the 100 terabytes the administrator could delete right now.",
        standard="Drawn here, not a part: the terabytes that aren't locked, which are all an administrator can delete.", expert="Deletable capacity. A count, not hardware."), gauge="right"),
    _r("more-disks", "shelf", "More disks", (83, 49.5, 16, 9.5), dict(
        novice="An extra shelf of disks. It costs money and opens no lock, but it makes room for tonight's backup.",
        standard="Added storage, the only quick way out of a store full of strict locks that loses nothing.", expert="Expansion shelf.")),
]

ANATOMY = IdeaAnatomy(
    id="retention-lock", name="Data Domain Retention Lock", tagline="A lock on backups that has a date and no key",
    height=60, left_caption="Those who want something deleted", right_caption="Those who write and set the dates",
    kind_labels={"person": "people", "lock": "locks", "storage": "the store", "software": "who sets the date", "rule": "limit of a folder", "clock": "clocks",
                 "ledger": "a count, not a part", "shelf": "extra disks"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company keeps copies of its data for the day the originals are lost. Whoever breaks in tries to delete those copies first. Retention Lock is Dell's answer. Each copy "
               "gets a date, and until that date nobody can delete it: not the thief, not the administrator, not Dell. The price shows on the day someone types the "
               "wrong date. The store then keeps the wrong thing just as faithfully, and all its owner can do is wait.",
        plain="A lock for backups that has a date and no key. Nobody can delete the backup before that date, not even its owner. That stops a thief. It also means that a wrong date "
              "can't be put right.",
        standard="Retention Lock is a feature of Dell's Data Domain backup stores. A file gets a date and can't be deleted or changed before it. In the strict kind, compliance, "
                 "nobody can take the lock off: not the administrator and not Dell's support. That protects backups from a thief with a password. It also means that a store "
                 "locked full by mistake can only wait or grow.",
        technical="Per-file retention on an MTree, 12 hours to 70 years. Governance locks can be reverted, compliance locks can't. Periods only extend. The MTree's longest period is "
                  "the guard against a mis-set date.",
        expert="DD Retention Lock: compliance mode has no revert, no vendor override and extend-only periods. Set max-retention-period per MTree to bound errors."),
    stats=[Stat(label="Shortest lock", value="12 hours"), Stat(label="Longest lock", value="70 years"), Stat(label="Who can open a strict one", value="nobody"),
           Stat(label="Who can open a mild one", value="the administrator"), Stat(label="Store in the story", value="100 TB, illustrative")],
)
