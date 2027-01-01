"""The store drawn as a rented machine with a small cabinet, and a warehouse beside it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("servers", "customer", "Servers to be backed up", (2, 2, 15, 28), dict(
        novice="The company's own computers. Every night a copy of what is on them is sent to the store. They may stand in the same cloud or far away.",
        standard="What is backed up. The figure is the size of all backups the store holds, as if none had been squeezed.", expert="Backup clients. Figure is logical TB.")),
    _r("old-backups", "customer", "Backups too old to keep", (2, 35, 15, 17), dict(
        novice="Copies that the company no longer needs, because newer ones exist. How long each copy is kept is the company's own decision.",
        standard="Backups past the date they were to be kept for. They take up room until the next cleaning.", expert="Expired backups, awaiting GC.")),
    _r("machine", "machine", "Rented machine in the cloud", (23, 2, 40, 50), dict(
        novice="A computer that is rented by the month and that nobody here ever sees. The store is a program that runs on it. Dell sells the program, and the cloud company rents out the machine and "
               "both kinds of storage.",
        standard="A virtual machine at a cloud company. Data Domain Virtual Edition is the software on it. The machine and both kinds of storage are on the cloud company's bill.",
        expert="DDVE instance; compute, block and object are billed by the cloud provider.")),
    _r("software", "software", "The store's software", (26, 7, 34, 12), dict(
        novice="The program itself. It cuts every copy into pieces, looks up which pieces it has already, and keeps only the new ones.",
        standard="Data Domain Virtual Edition. It finds the pieces it already has, sends the new ones to the warehouse and writes the list.", expert="DDVE: segment, fingerprint, dedupe, write."), parent="machine"),
    _r("alarm", "gauge", "Alarm at 80%", (26, 25, 13, 10), dict(
        novice="It goes off when the cabinet is four fifths full. It does not look at the warehouse, and that is why people misread it.",
        standard="Raised when the list passes 80% of its disks. Dell's advice is to add a disk at once.", expert="Metadata space alert at 80%."), parent="machine"),
    _r("cleaning", "job", "Weekly cleaning", (26, 39, 13, 10), dict(
        novice="Once a week the software goes through everything and throws out what no copy needs any more. Giving up a copy frees nothing until this has run.",
        standard="A job that Dell advises to run once a week. Only after it are the entries and pieces of dropped backups gone.", expert="Weekly GC."), parent="machine"),
    _r("cabinet", "cards", "Quick disks: the list", (42, 24, 18, 25), dict(
        novice="A cabinet of index cards, drawn as fifteen disks of 1 TB. The cards say which copy is made of which pieces, and on which shelf each piece lies. Yellow is written, green is free, "
               "and a dark place has no disk in it yet.",
        standard="Block disks for the list, which Dell calls metadata: one cell for each disk of 1 TB. Yellow is in use, green is free, dark is not bought. An orange reading means full.",
        expert="Local metadata, 1 TB block volumes. Dell sizes it at 10% of capacity for 10x."), parent="machine", grid=[3, 5]),
    _r("warehouse", "shelves", "Cheap storage: the pieces", (71, 2, 27, 50), dict(
        novice="A huge warehouse that belongs to the cloud company, drawn as a hundred shelves of 1 TB. It is cheap and slow, and you pay for what lies in it. Blue shelves are full, green ones "
               "are free.",
        standard="Object storage, one cell for each licensed TB. The pieces lie here, each one once. Blue is in use and green is free.", expert="Object store, 100 TB licensed; a cell is 1 TB."), grid=[5, 20]),
]

ANATOMY = IdeaAnatomy(
    id="ddve", name="PowerProtect Data Domain Virtual Edition", tagline="A backup store that is a program on a rented machine",
    height=54, left_caption="What is saved", right_caption="Where the pieces lie",
    kind_labels={"customer": "the company's side", "machine": "rented machine", "software": "the store's software", "gauge": "its alarm", "job": "its weekly job", "cards": "quick disks, dear",
                 "shelves": "object storage, cheap"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Companies make a spare copy of their data every night. This product is a store for such copies. It is not a box but a program, and it runs on a rented machine in a cloud. It keeps "
               "every piece of data only once, in a cheap warehouse, and writes index cards that say which copy needs which pieces. The cards lie in a small, dear cabinet. When the data squeezes "
               "very well, many copies fit into the warehouse, and each needs its cards. So the cabinet is full while the warehouse is half empty, and then no more copies are taken.",
        plain="A backup store that runs as a program in a cloud. The data lies in a cheap place and the list of it in a dear one. The better the data squeezes, the more copies there are to list, and "
              "the list can be full while half of the cheap place is empty.",
        standard="Data Domain Virtual Edition is a backup store that runs as software in a cloud. The pieces of data lie in cheap object storage, and the list of them lies on quick disks. Dell plans "
                 "the disks at a tenth of the licensed size, for data that squeezes ten to one. At twenty to one the list is full at half the warehouse, and no backup is taken until disks are added.",
        technical="DDVE keeps data segments in object storage and metadata on local block volumes, sized at 10% of licensed capacity for 10x deduplication. Metadata follows logical size, so at 20x it "
                  "reaches 100% with object at 50%, and ingest stops. Volumes of 1 TB can be added online.",
        expert="DDVE/ATOS: metadata 10% at 10x. Above 10x it is metadata-bound; size at 1% of logical, or expire sooner."),
    stats=[Stat(label="What it is", value="Software on a rented machine"), Stat(label="Largest in a cloud", value="256 TB"), Stat(label="Disks for the list", value="10% of the licence, for 10 to 1"),
           Stat(label="Alarm", value="At 80% of those disks"), Stat(label="In the example", value="100 TB licensed, 20 to 1")],
)
