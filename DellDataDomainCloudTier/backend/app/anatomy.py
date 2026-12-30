"""The box at home, the cloud, and the backups that need their pieces.

A square is a terabyte in both, at the same size. Its color says who needs it:
yellow the new backups, blue the old ones, green both.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("new", "backup", "New backups", (2, 10, 13, 18), dict(
        novice="The backups of the last two weeks. Each of them is only a list of the pieces it needs. The yellow and the green squares are on their lists.",
        standard="The backups that stay at home. They need the yellow pieces and the green ones, 85 TB.",
        expert="Files under the age threshold: 85 TB referenced.")),
    _r("home", "chunk", "The box at home: one square, one terabyte", (21, 2, 36, 36), dict(
        novice="The disks of the Data Domain. Yellow pieces are needed by new backups, blue ones by old backups, green ones by both. Orange ones are needed by nobody and "
               "wait to be swept out. Dark means free.",
        standard="The active tier, 100 TB. Yellow is needed by new backups, blue by old ones, green by both. Orange is dead and not yet cleaned, dark is free.",
        expert="Active tier, 100 TB. Shared segments in green."), grid=[10, 10]),
    _r("old", "backup", "Old backups", (62, 10, 9.5, 18), dict(
        novice="Backups older than the rule allows. They too are lists of pieces: the blue and the green squares. When they move, every piece on their lists has to be in the "
               "cloud.",
        standard="The backups that are to go. They need the blue pieces and the green ones, 60 TB.", expert="Aged files: 60 TB referenced.")),
    _r("cloud", "storage", "The cloud", (76, 2, 22, 36), dict(
        novice="Rented storage somewhere else, paid by the month. It knows nothing of what is in the box at home. Three squares side by side are one block, and a block is "
               "only deleted as a whole.",
        standard="The cloud unit, on rented object storage. It shares pieces only within itself. Three squares side by side stand for one block, which is deleted "
                 "only when everything in it is dead.",
        expert="Cloud unit: own dedupe domain, no copy-forward in GC."), grid=[6, 10]),
    _r("rule", "policy", "Age rule", (2, 42, 13, 10), dict(
        novice="The setting that says from what age a backup is sent away.", standard="The age from which a backup is moved, here 14 days. Set for each group of backups.",
        expert="Age-threshold data-movement policy.")),
    _r("cleanup", "reclaim", "Weekly clean-up", (21, 42, 17, 10), dict(
        novice="A job that goes through the box once a week and throws out the pieces nobody needs. Until it has run, moving something away gives you no room.",
        standard="The cleaning job, Tuesdays at 06:00 unless changed. Only this makes room. Moving does not.",
        expert="Active-tier GC, weekly, Tuesday 06:00.")),
    _r("bill-home", "ledger", "Paid for at home", (41, 42, 16, 10), dict(
        novice="The size of the box you bought. It costs the same whether it is full or not. Not a part, a figure.",
        standard="The box's own capacity, which is paid for full or empty. A figure, not a part.", expert="Active-tier capacity.")),
    _r("twice", "ledger", "Stored in both", (60, 42, 13, 10), dict(
        novice="The green squares after the move: they are in the box and in the cloud. A figure drawn here.",
        standard="Pieces that exist at home and in the cloud. A figure, not a part.", expert="Segments duplicated across tiers.")),
    _r("bill-cloud", "ledger", "Paid for in the cloud", (76, 42, 22, 10), dict(
        novice="How much storage you rent. It falls only when whole blocks are deleted.",
        standard="What the provider bills, month after month: everything in blocks that still hold something alive. A figure, not a part.",
        expert="Billed object capacity, dead segments in live regions included.")),
]

ANATOMY = IdeaAnatomy(
    id="dd-cloud-tier", name="Data Domain Cloud Tier", tagline="Moves old backups from a Data Domain to rented storage in the cloud",
    height=54, left_caption="At home", right_caption="Rented",
    kind_labels={"backup": "backups, as lists of pieces", "chunk": "the box", "storage": "the cloud", "policy": "a setting", "reclaim": "the clean-up", "ledger": "a figure, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A Data Domain is a box for backups. It saves room by keeping every piece of data only once, no matter how many backups contain it. When it is full, old backups "
               "can be sent to rented storage in the cloud. Many people expect that sending away sixty terabytes will free sixty terabytes. But most of those pieces are "
               "also in last night's backup, so they have to stay. The cloud needs them too, so they are now in both places. In this story sixty go up, "
               "fifteen come free, and both the box and the cloud have to be paid for.",
        plain="A Data Domain keeps every piece of data once. Old backups can be moved to the cloud. Pieces that newer backups also need have to stay at home, and the "
              "cloud needs a copy of them as well. So less room comes free than was sent.",
        standard="Cloud Tier moves backups above a certain age from a Data Domain to object storage. The box stores each piece once, so an old backup shares most of its "
                 "pieces with newer ones. Those stay. The cloud unit shares only within itself, so it gets a copy of every piece the old backups need. Here 60 TB go up "
                 "and 15 come free. The better a box is at saving room, the less it gains when something leaves.",
        technical="Policy-based movement of aged files to a cloud unit with its own dedupe domain. Active-tier gain equals segments referenced only by the moved files, and "
                  "appears after the weekly GC. Shared segments are stored in both tiers. Cloud GC frees only fully dead regions.",
        expert="Gain = aged-unique segments after GC; cloud holds the aged set in full. 60 up, 15 free, 45 in both tiers at this overlap."),
    stats=[Stat(label="The box, in this story", value="100 TB"), Stat(label="Sent to the cloud", value="60 TB"), Stat(label="Free at home afterwards", value="15 TB"),
           Stat(label="Clean-up at home", value="Tuesday 06:00, by default"), Stat(label="Clean-up in the cloud", value="after every fourth one at home"),
           Stat(label="Cloud units", value="two at most")],
)
