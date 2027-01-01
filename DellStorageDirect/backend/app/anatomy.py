"""An array, a backup store and the two ways between them, drawn as blocks. No picture of this was found on a Dell page."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("array", "array", "PowerStore array", (2, 2, 36, 53), dict(
        novice="The machine that holds the company's data: a box full of fast drives that many servers share. It is the one being copied.",
        standard="A PowerStore storage array. It lends volumes to servers and can offer file shares as well. From version 3.5 of its software it can send backups by itself.",
        expert="PowerStore, PowerStoreOS 3.5 or later.")),
    _r("shares", "files", "File shares", (4, 6, 32, 11), dict(
        novice="Folders that people open over the network. They live on the same machine as the volumes, and still they can't take the new way to the store.",
        standard="File systems on the array. Dell's direct backup does not take them, so a backup program has to fetch them. One square is 25 GB of changes.",
        expert="NAS file systems: no Storage Direct, NDMP or a file-level mover instead. 25 GB a cell."), parent="array", grid=[8, 2]),
    _r("snapshot", "snapshot", "Snapshots", (4, 20, 32, 6), dict(
        novice="A note of how everything looked at one second. The array copies from the note, so people can go on working meanwhile. A database is caught as if someone had "
               "pulled the plug.",
        standard="The frozen view that is sent. Dell calls it crash-consistent: a database in it looks as it would after a power cut, because the array does not talk to it first.",
        expert="Crash-consistent, no application integration."), parent="array"),
    _r("volumes", "storage", "Volumes", (4, 29, 32, 24), dict(
        novice="Pieces of the array that a server uses as if they were its own disks. Databases and virtual machines live here. These are what the array can send by itself. A yellow "
               "square travels straight, a green one is in the store already, a blue one goes through the server.",
        standard="Block volumes and groups of them. Yellow squares travel straight to the store, green ones are there already and stay at home, blue ones go through the server.",
        expert="Block volumes and volume groups. Yellow: sent. Green: deduped. Blue: via host."), parent="array", grid=[10, 8]),
    _r("server", "server", "Backup server", (45, 7, 13, 18), dict(
        novice="The porter. A computer whose only work is to fetch data from one machine and bring it to the other, night after night.",
        standard="The machine in the middle of an ordinary backup. It reads from the array and writes to the store, and everything it carries depends on it.",
        expert="Backup host or media server.")),
    _r("known", "ledger", "In the store already", (43, 45, 17, 10), dict(
        novice="Not a part you can touch. It counts the pieces that need no trip, because the store has seen the same piece on an earlier night.",
        standard="Drawn here, not a part: the changes that the store recognises. They stay at home, and the store only notes that they belong to tonight as well.",
        expert="Deduplicated at source. A count, not hardware.")),
    _r("store", "appliance", "Data Domain store", (65, 2, 33, 53), dict(
        novice="The second machine, which holds nothing but backups. It keeps every piece only once, however often it turns up.",
        standard="A Data Domain, Dell's store for backups, as a machine or as software. It keeps each piece of data once.",
        expert="PowerProtect Data Domain or DDVE, DD Boost target.")),
    _r("tonight", "backup", "Tonight's copy", (67, 6, 29, 36), dict(
        novice="What the store can give back from tonight. Each square is again 25 gigabytes, in the colour of the way it came. A black square is missing.",
        standard="Tonight's changes as the store holds them, coloured by the way they came: blue through the server, yellow straight, green from earlier nights. Black is missing.",
        expert="Tonight's restore point, coloured by path. Black: unprotected."), parent="store", grid=[8, 12]),
    _r("older", "backup", "Earlier nights", (67, 45, 13.5, 8), dict(
        novice="Copies from the nights before. They are what the new pieces are compared with, and what helps when tonight's copy is spoiled.",
        standard="Older copies, kept for as long as the rules say. New pieces are compared with them, and after an attack they are the ones to go back to.",
        expert="Retained copies: dedupe pool and clean restore points."), parent="store"),
    _r("instant", "recovery", "Open in place", (82.5, 45, 13.5, 8), dict(
        novice="A copy can be opened right here, in the store, to look inside or to take out one thing, without carrying it all back first.",
        standard="Dell calls it instant access: a server opens a copy from the store without bringing it back to the array first.",
        expert="Instant access to DD-resident snapshots."), parent="store"),
]

ANATOMY = IdeaAnatomy(
    id="storage-direct", name="Storage Direct Protection for PowerStore", tagline="Backups that go from the array to the store with no server in between",
    height=57, left_caption="The data", right_caption="The backups",
    kind_labels={"array": "the array", "files": "file shares", "snapshot": "the frozen view", "storage": "volumes", "server": "the server in the middle",
                 "ledger": "a count, not a part", "appliance": "the store", "backup": "copies", "recovery": "a way back"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Companies copy their data every night to a second machine that holds nothing but backups. Usually a server stands in between and carries everything, like a porter. "
               "Here the machine that holds the data does it alone. It asks the store what is new and sends only that. The porter can go home, for one kind of data at least. Shared "
               "folders on the same machine still need carrying. If the server is switched off without a look, they are no longer saved, and the rest looks fine.",
        plain="An array that sends its own backups to the store, without a server in the middle, and sends only what the store lacks. It works for volumes. File shares still need the "
              "old server.",
        standard="Storage Direct Protection lets a PowerStore array back up its volumes straight to a Data Domain store. No backup server stands in between, and only pieces the store "
                 "lacks travel. File systems on the same array are not included. They still need a server or another way, and it is easy to forget that when the server is retired.",
        technical="PowerStoreOS 3.5 or later, DD Boost over IP to Data Domain or DDVE, volumes and volume groups only, crash-consistent. File systems need NDMP or a file-level backup. "
                  "Run it from the array or from Data Manager, never both.",
        expert="Hostless block backup, PowerStore to DD, source dedupe. No NAS, no app consistency."),
    stats=[Stat(label="Takes", value="Volumes and volume groups"), Stat(label="Does not take", value="File systems"), Stat(label="Needs", value="PowerStoreOS 3.5 or later"),
           Stat(label="Store", value="Data Domain, machine or software"), Stat(label="Network", value="Ethernet, DD Boost"),
           Stat(label="Copies", value="Crash-consistent"), Stat(label="Run by", value="The array or Data Manager, not both")],
)
