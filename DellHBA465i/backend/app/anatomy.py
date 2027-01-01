"""One server drawn three times: a card that takes care, a card that doesn't, and the same card under software."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_X = {"a": 2, "b": 28, "c": 54}
_W = 22


def _disks(pic: str, what: dict[str, str]) -> IdeaRegion:
    return _r(f"disks-{pic}", "disks", "16 disks", (_X[pic], 34, _W, 20), what, grid=[8, 2])


REGIONS = [
    _r("view-a", "view", "What server 1 sees", (_X["a"], 2, _W, 11), dict(
        novice="The server is shown one large disk. It doesn't exist. The card makes it up, so that the server needn't know about the sixteen real ones.",
        standard="One disk of 56 TB, made up by the controller. The server doesn't learn which real disks lie behind it or how they are.",
        expert="One virtual disk, 56 TB."), grid=[1, 1]),
    _r("card-a", "card", "RAID controller", (_X["a"], 18, _W, 10.5), dict(
        novice="A card with a mind of its own. It spreads the files over all disks with something extra, and it can work out what was on a dead disk.",
        standard="A PERC such as the H965i: RAID done by the card, with 8 GB of memory that quickly takes in what is being written.",
        expert="H965i, RAID 6 here, 8 GB NV cache.")),
    _disks("a", dict(
        novice="Sixteen disks under the clever card. Green squares hold files, blue ones the something extra. In truth the two are mixed on every disk.",
        standard="16 disks in RAID 6. Green is files and blue is protection, two disks' worth. Really they are spread over all of them.",
        expert="14+2, rotated parity in reality.")),
    _r("view-b", "view", "What server 2 sees", (_X["b"], 2, _W, 11), dict(
        novice="The server is shown each of the sixteen disks by itself. Nobody here does anything with that knowledge.",
        standard="Every disk by itself. Nothing in this server keeps copies.",
        expert="16 raw block devices, no layer above."), grid=[16, 1]),
    _r("card-b", "card", "HBA465i", (_X["b"], 18, _W, 10.5), dict(
        novice="The card this page is about. It passes on what comes in, in both directions, and has no memory and no opinion.",
        standard="The HBA465i: no RAID and no cache. Up to 16 SAS or SATA drives are handed through one by one.",
        expert="HBA465i, 24G SAS, pass-through.")),
    _disks("b", dict(
        novice="Sixteen disks, each with files of its own. They are orange because nothing on them is kept anywhere else.",
        standard="16 disks, each used by itself. Orange means that a dead disk takes its files with it.",
        expert="16 independent disks.")),
    _r("view-c", "software", "Software on server 3", (_X["c"], 2, _W, 11), dict(
        novice="A program that runs on three servers together. It keeps every file on two of them and wants to know each disk by name.",
        standard="Storage software such as vSAN or Ceph, running on several servers together. It places the copies itself and wants to see every disk.",
        expert="Software-defined storage, 2-way replication here."), grid=[16, 1]),
    _r("card-c", "card", "HBA465i again", (_X["c"], 18, _W, 10.5), dict(
        novice="Exactly the same card as in the middle. It does exactly as little.",
        standard="The same HBA465i. Nothing about it is different here.",
        expert="Same HBA465i.")),
    _disks("c", dict(
        novice="Sixteen disks. Green squares hold this server's own files. Blue ones hold second copies for the neighbors.",
        standard="16 disks under the software. Green is this server's share of files, blue its share of copies for the others.",
        expert="Primary and replica data, half each.")),
    _r("server-2", "neighbor", "Neighbor A", (82, 2, 16, 24.5), dict(
        novice="The first neighbor, with the same card and the same disks. Some of its blue squares are copies of what lies on server 3.",
        standard="A second server with its own HBA465i and 16 disks. It holds copies for the others.",
        expert="Peer node."), grid=[4, 4]),
    _r("server-3", "neighbor", "Neighbor B", (82, 29.5, 16, 24.5), dict(
        novice="The other neighbor. With three servers the program can still keep two copies of everything while one is being repaired.",
        standard="One more server of the same kind. With server 3 and two neighbors, one can be away and the copies still have two homes.",
        expert="Peer node. Three is the usual minimum."), grid=[4, 4]),
]

ANATOMY = IdeaAnatomy(
    id="hba465i", name="PowerEdge HBA465i", tagline="A card that connects disks to a server and does nothing else",
    height=56, left_caption="With care on the card", right_caption="With care in the software",
    kind_labels={"view": "what the server sees", "card": "the card", "disks": "disks", "software": "software with copies", "neighbor": "neighboring servers"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Between a server and its disks sits a card. The usual kind, a RAID controller, spreads files over many disks and saves them when one breaks. The HBA465i doesn't. It shows the server every disk just as it is and does nothing more. "
               "Some programs want exactly that, because they keep every file on several servers and look after the disks themselves. Without such a program each disk is on its own, and nobody warns you. Then a dead disk takes its files with it.",
        plain="A card that shows the server each of its sixteen disks and does nothing to protect them. That is right under a program that keeps copies on other servers, and wrong if there is no such program.",
        standard="The HBA465i connects up to 16 SAS or SATA drives and has no RAID and no cache. A RAID controller such as the PERC H965i shows the server one large disk and repairs in secret. Software that keeps its own copies, vSAN or Ceph for example, wants to see each disk "
                 "itself, and for it this card is made. Used without such software, the disks have no protection at all.",
        technical="Series 12 host bus adapter, 24G SAS and SATA, 16 ports, PCIe Gen 4, no RAID, no cache. Meant for software-defined storage that needs raw devices. With JBOD use there is no redundancy. NVMe drives aren't supported by it.",
        expert="24G SAS HBA, pass-through only. Right under SDS, wrong as a cheap PERC."),
    stats=[Stat(label="Drives", value="up to 16, SAS or SATA"), Stat(label="Speed", value="up to 22.5 Gb/s a drive"), Stat(label="RAID", value="none"), Stat(label="Cache", value="none"), Stat(label="NVMe drives", value="not for this card"),
           Stat(label="Sister for outside", value="HBA465e")],
)
