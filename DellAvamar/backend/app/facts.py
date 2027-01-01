"""What the Avamar twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The branch of the story.
SERVER_GB = 1000
LINE_GB_PER_HOUR = 40
FILES = 500_000
SHARED_GB = 300          #: what headquarters knows from other machines before the first night
CHANGED_GB = 20          #: files that change in a day
NEW_GB = 2               #: what nobody has sent before, out of those
FILM_GB = 1

#: Dell's typical speeds on the machine that is being saved.
READ_GB_PER_HOUR = 100
FILES_PER_HOUR = 1_000_000

_THEORY = ("Dell support article 000019552, Avamar backup performance",
           "https://www.dell.com/support/kbdoc/en-bb/000019552/avamar-client-backup-performance-behavior-and-theory")
_CACHES = ("Dell support article 000014505, Avamar's file cache and hash cache",
           "https://www.dell.com/support/kbdoc/en-ae/000014505/esg94718-how-to-address-avtar-memory-utilization-by-controlling-hash-cache-and-f-cache")
_REMOTE = ("Avamar Operational Best Practices Guide, Backing up clients in remote offices",
           "https://www.dell.com/support/manuals/en-us/avamar-server/av_p_op_best_practices/backing-up-clients-in-remote-offices?guid=guid-cc0f3ffe-8563-4e52-bf47-6be04830ef6c&lang=en-us")
_SEED = ("Dell support article 000062988, Avamar over a wide area network",
         "https://www.dell.com/support/kbdoc/el-gr/000062988/avamar-best-practices-when-backing-up-remote-clients-via-a-wide-area-network-wan")
_SHEET = ("Avamar data sheet, October 2017",
          "https://www.delltechnologies.com/asset/en-za/products/data-protection/technical-support/h2568-emc-avamar-ds.pdf")
_HUB = ("Dell Avamar Info Hub", "https://www.dell.com/support/kbdoc/en-us/000287523/dell-avamar-info-hub")
_SHOP = ("Dell's web address for Avamar", "https://www.dell.com/en-nz/dt/data-protection/data-protection-suite/avamar-data-protection-software.htm")
_BOX = ("endoflife.ai, Avamar Data Store Gen5A", "https://endoflife.ai/dell-storage/Avamar-Data-Store-Gen5A")

FACTS = [
    from_dell("Two lists lie on the machine itself. A file found on the first is unchanged and isn't opened.", *_THEORY, "2026-12-30"),
    from_dell("For a piece that isn't on the second list, the program asks the server with a number of 20 bytes. A new piece is \"up to 64 KB in size\".", *_THEORY, "2026-12-30"),
    from_dell("Typical speeds: about 1 million files an hour to look through, about 100 GB an hour to read and cut. From 0 to 3% of the files change in a day.", *_THEORY, "2026-12-30"),
    from_dell("Without the lists, every file is opened, read and cut again before the program learns that it was sent already.", *_CACHES, "2026-12-30"),
    from_dell("\"The restore process does not perform deduplication on the restored data.\" It is compressed, sent and unpacked. Dell names a small Avamar server in the branch as "
              "the way to a quick restore.", *_REMOTE, "2026-12-30"),
    from_dell("For a thin line, Dell suggests carrying the first copy to headquarters on a portable disk.", *_SEED, "2026-12-30"),
    from_dell("\"Always perform a daily full backup\", with up to 99% less traffic.", *_SHEET, "2026-12-30"),
    from_dell("The newest guides are for version 19.12.", *_HUB, "2026-12-30"),
    from_dell("Dell's own web address for Avamar now shows another product, PowerProtect Data Manager, and does not mention Avamar. No Dell page read here says that "
              "Avamar is no longer sold, so ask before you plan with it.", *_SHOP, "2026-12-30"),
    from_other("The box that was sold with Avamar on it, the Data Store Gen5A, has not been sold since March 26, 2025. The software also runs as a virtual machine.", *_BOX, "2026-12-30"),
    worked_out("At 40 GB an hour, 2 GB take 3 minutes, 700 GB take 17.5 hours and 1,000 GB take 25. Compression makes both directions shorter and is left out."),
    illustrative("The branch: a server with 1,000 GB in 500,000 files, 20 GB of changed files a day of which 2 are new to headquarters, and a line that carries 40 GB an hour. "
                 "300 GB of the first copy are known from other machines."),
]

#: What was built differently from product_specs/DellAvamar.md, and why.
CHANGES = [
    "That a restore sends everything was from memory in the spec. Dell's best practices guide says so in a sentence, read on 2026-12-30.",
    "The tour's question asks what the second night sends, because a question has to stand just before its answer and the signature step is that night. The spec's question about "
    "the restore is answered two steps later.",
    "In the step with the film the figures are 979, 19 and 2 GB and not 979, 20 and 1: an ordinary day, with one more changed gigabyte that headquarters already has.",
    "The time to look through the files is shown too. Three minutes is the line's part of the night; on Dell's typical speeds the server itself is busy for 42 minutes.",
    "Left open: whether Avamar is still offered to new customers. Its web address leads to PowerProtect Data Manager, version 19.12 is current, and no Dell page gave an end.",
]
