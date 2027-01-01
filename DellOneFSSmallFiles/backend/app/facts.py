"""What the Small File Storage Efficiency twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's example file and how small files are kept: the file and two more copies.
FILE_KB = 24
COPIES = 3
#: Dell's round figure for packed data: 80 percent of the space is data. Drawn as
#: eight slices of files and two of protection.
DATA_SLICES, SPARE_SLICES = 8, 2
#: Nothing younger than this is packed.
WAIT_HOURS = 24
#: The story. Illustrative.
FILES_MILLION = 10
GONE = 0.25

_READ = "2026-12-30"
_PAPER = ("Dell Info Hub, PowerScale OneFS Small File Storage Efficiency for Archive",
          "https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1")
_REDUCTION = ("Dell Info Hub, PowerScale OneFS Data Reduction and Storage Efficiency",
              "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-data-reduction-and-storage-efficiency")

FACTS = [
    from_dell("\"Files smaller than 128 KB are unable to fill a stripe unit, so are mirrored rather than FEC protected.\" Mirrored means kept as whole copies. Dell's example is a file of 24 KB that takes 72 KB with two "
              "more copies. This and the next six facts were read in a copy of the paper from 2026-11-04.", *_PAPER, _READ),
    from_dell("Packed files lie in containers, which are protected by calculated pieces. That will \"typically provide storage efficiency of 80% or greater\".", *_PAPER, _READ),
    from_dell("Only files that haven't been touched for a while are packed, 24 hours unless somebody changes it. The nightly job for this runs at 10 pm by default.", *_PAPER, _READ),
    from_dell("As delivered it packs files of up to about 1 MB. Dell calls a file small below 512 KB.", *_PAPER, _READ),
    from_dell("Deleting and overwriting leave holes in the containers. The job that closes them is switched off as delivered.", *_PAPER, _READ),
    from_dell("\"This is a storage efficiency product, not a performance product.\" Reading a packed file takes a little longer. No figure is given.", *_PAPER, _READ),
    from_dell("When SyncIQ copies files to another cluster they travel unpacked, and packing has to be set up there as well. A file so small that it fits into its own directory entry isn't packed at all.", *_PAPER, _READ),
    from_dell("Packing needs no license. A packed file isn't looked at by the system's inline search for duplicates.", *_REDUCTION, _READ),
    worked_out("Ten million times 24 KB are 240 GB. Three copies are 720. Packed, 240 GB are eight tenths of 300, so 60 are protection. With a quarter deleted, 180 GB lie in boxes that still take 300. Closed up they take 225."),
    worked_out("Unpacked files give all three copies back when they are deleted, and packed ones give nothing back until the boxes are tidied. So if more than 58 percent is deleted and nobody tidies, packing has cost room."),
    illustrative("Ten million files of 24 KB, a quarter of them deleted a year later, a second cluster of the same size, and ten slices to a container. How many slices there really are depends on the number of nodes "
                 "and on the level of protection."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellOneFSSmallFiles.md, and why.
CHANGES = [
    "The ledger has four rows and not three. Protection and holes are kept apart, because one is wanted and the other isn't.",
    "The spec wasn't sure whether files are packed up to 512 KB or 1 MB. The paper's default is about 1 MB, and 512 KB is its definition of a small file.",
    "The spec asked for which files packing is worth it when tiny ones can live in their directory entry. Dell's paper says that such files are left out of the packing. How small they have to be was not found.",
    "The panel under the map shows a turning point that the spec doesn't have: from 58 percent deleted, untidied boxes take more room than three copies would.",
    "How much longer reading takes, and whether the gain adds to compression on all-flash nodes, is still open. The twin makes no claim about it.",
]
