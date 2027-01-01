"""One small file, one container and all the disk space, before and after packing."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("files", "frame", "One small file on the disks", (2, 2, 32, 17), dict(
        novice="One single file, looked at closely. It stands for ten million others.",
        standard="How one file of 24 KB lies on the disks before it is packed.",
        expert="One 24 KB file, 3× mirrored.")),
    _r("copy-1", "file", "The file", (3.2, 6, 9, 11.8), dict(
        novice="The file itself, a small picture of 24 kilobytes.", standard="The file, 24 KB.", expert="Data, 3 × 8 KB blocks."), parent="files"),
    _r("copy-2", "file", "2nd copy", (13.5, 6, 9, 11.8), dict(
        novice="The whole file once more, on another disk, in case the first one breaks.", standard="A second whole copy, on another machine.", expert="Mirror 2."), parent="files"),
    _r("copy-3", "file", "3rd copy", (23.8, 6, 9, 11.8), dict(
        novice="And once more, in case two disks break in the same week.", standard="A third whole copy. Two failures are covered.", expert="Mirror 3."), parent="files"),
    _r("job", "clock", "Nightly job for files at rest", (39, 2, 17, 17), dict(
        novice="A program that runs every night at ten. It takes files that nobody has touched for a day and puts them into boxes. A file that changes all the time is left alone, because it would only leave holes.",
        standard="The job that packs files that have been left alone for 24 hours. It runs nightly at 10 pm unless somebody changes it. Closing the holes is a second job, drawn here too, and it is off as delivered.",
        expert="SmartPools job, minimum age 24 h. Defrag is separate and off by default."), gauge="up"),
    _r("box", "container", "One container, cut into ten slices", (61, 2, 37, 17), dict(
        novice="A large box with thousands of small files in it, cut into ten slices. Yellow slices hold files. The two blue ones are calculated from the others and replace any two that get lost. Orange ones are holes left by deleted files.",
        standard="A container, which Dell calls a shadow store. Yellow slices hold files, blue ones are calculated protection, orange stands for holes. The number of slices is an example.",
        expert="Shadow store, FEC protected, drawn as 8+2. Orange: unreferenced blocks."), grid=[10, 1]),
    _r("disks", "disks", "All the disk space, 5 GB to a square", (2, 24, 54, 31), dict(
        novice="All the disks of the store together, 720 gigabytes. Yellow is files. Blue is what is kept so that nothing gets lost. Orange is holes, and dark is free.",
        standard="The cluster's 720 GB, one square for 5 GB. Yellow is files, blue is copies or protection, orange is holes, dark is free. The real pieces are spread over all machines.",
        expert="Physical capacity, 720 GB: data, mirrors or FEC, holes, free."), grid=[16, 9]),
    _r("second-site", "disks", "Copy in another town, 10 GB each", (61, 24, 37, 20), dict(
        novice="A second store in another town, for the day when the first one burns down. Its files arrive outside their boxes. The colors mean the same as on the left, but a square is twice as much.",
        standard="A second PowerScale cluster that is kept in step. Files arrive there unpacked. One square is 10 GB.",
        expert="SyncIQ target, 720 GB. Unpacked in transit."), grid=[12, 6]),
    _r("names", "list", "What the folders show", (61, 48, 37, 7), dict(
        novice="What people see when they open their folders: the names of their files. Packing changes nothing here.",
        standard="The names in the folders. A packed file keeps its name and its place.",
        expert="Namespace: unchanged by packing.")),
]

ANATOMY = IdeaAnatomy(
    id="onefs-small-files", name="PowerScale Small File Storage Efficiency", tagline="A nightly job on a file server that packs small files into large containers",
    height=57, left_caption="The first store", right_caption="Its containers, and a second store",
    kind_labels={"frame": "a closer look", "file": "copies of one file", "clock": "nightly job", "container": "container", "disks": "disk space", "list": "folders"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="PowerScale is Dell's file server made of several machines. If one machine breaks, no file may be lost. A large file is cut into pieces, and a few calculated extra pieces protect it cheaply. A tiny file can't be cut, so it is kept three times. "
               "That is wasteful if you have ten million of them. This function puts tiny files into large boxes at night, and a box can be cut. The files stay as large as they were, and more than half of the space comes free. "
               "If you delete files later, holes stay in the boxes until somebody has them tidied up.",
        plain="A file server keeps each tiny file three times, because it can't cut it into pieces. At night this function packs tiny files into large boxes, which can be cut and need far less protection. Deleted files leave holes in the boxes.",
        standard="PowerScale protects a large file with calculated pieces and a small one, under 128 KB, with whole copies. Small File Storage Efficiency packs files that nobody has touched for a day into containers, which are protected like large files. "
                 "In the example 720 GB become 300 with the same 240 GB of files. Deleting leaves holes, and the job that closes them is off as delivered. On the way to another cluster the files are unpacked.",
        technical="Files under 128 KB are mirrored. SFSE containerizes files older than 24 hours, up to about 1 MB by default, into shadow stores with erasure coding at 80% or better. Small extra read latency. Deletes and overwrites fragment the containers, and defragmentation is off by default. SyncIQ unpacks.",
        expert="SFSE: 3× mirrors to FEC shadow stores, 33% to 80%+. Archive only: deletes fragment, defrag off by default, SyncIQ rehydrates."),
    stats=[Stat(label="A 24 KB file on disk", value="72 KB, three copies"), Stat(label="Packed", value="80% or more is data"), Stat(label="Waits for", value="24 hours without a change"), Stat(label="Packs files up to", value="about 1 MB, by default"),
           Stat(label="Tidying up", value="off as delivered"), Stat(label="License", value="none needed"), Stat(label="Reading", value="a little slower")],
)
