"""What the ME5 tiering twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: How the array carries data, from Dell's paper.
PIECE_MB = 4
TRIP_MB = 80
TRIP_SECONDS = 5
#: The fast disks must be this full before anything is carried down.
MARK = 0.95

#: The array and the Monday in the story, in GB.
FAST_GB = 2000
SLOW_GB = 8000
PROJECT_GB = 1000
OTHER_COLD_GB = 4000

_PAPER = ("Dell PowerVault ME5 Series: Storage System Best Practices, H19551",
          "https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h19551-dell-powervault-me5-series-storage-system-best-practices-wp.pdf")
_WRITES = ("Dell PowerVault ME5 Administrator's Guide, Volume tier affinity strategies",
           "https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_ag/volume-tier-affinity-strategies?guid=guid-b6c3e4c9-16ac-4624-ad3d-69352b754726&lang=en-us")
_ABOUT = ("Dell PowerVault ME5 Administrator's Guide, About automated tiered storage",
          "https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_ag/about-automated-tiered-storage?guid=guid-493790f9-838a-415b-9cca-f82c10419566&lang=en-us")
_AFFINITY = ("Dell PowerVault ME5 Administrator's Guide, Volume tier affinity",
             "https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_ag/volume-tier-affinity?guid=guid-81370bfc-2eb8-4349-8391-3465e4e4f0d8&lang=en-us")

_SPEC = ("Dell PowerVault ME52xx spec sheet",
         "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/powervault-me52xx-spec-sheet.pdf")
_SHOP = ("Dell UK shop page, PowerVault storage", "https://www.dell.com/en-uk/shop/storage/sf/powervault")

FACTS = [
    from_dell("\"Tiering algorithm runs every 5 seconds.\" \"Only 80 MB of data is migrated every five seconds to avoid degrading system throughput.\" The data is cut into "
              "pieces of 4 MB, which Dell calls pages.", *_PAPER, "2026-12-30"),
    from_dell("Pieces are ranked by how much they are used. They go down only if a highly ranked piece needs the room, and the highest tier must be 95% full first. Each "
              "piece exists once, up or down.", *_PAPER, "2026-12-30"),
    from_dell("Dell advises two kinds of disk rather than three, and fast disks about as large as the data that is typically in use.", *_PAPER, "2026-12-30"),
    from_dell("Three tiers: Performance is SSDs, Standard is fast hard disks, Archive is large hard disks.", *_ABOUT, "2026-12-30"),
    from_dell("New data written here and there goes straight to the highest tier, SSDs included. New data written in one long run goes to the fastest hard disks.", *_WRITES, "2026-12-30"),
    from_dell("A volume can be set to prefer the fast or the slow disks. That is a preference, and \"not the same thing as pinning\".", *_AFFINITY, "2026-12-30"),
    from_dell("SSDs used as a read cache hold copies, and with tiering \"a single copy of specific blocks of data resides in either spinning disks or SSDs\".", *_PAPER, "2026-12-30"),
    from_dell("The boxes sold now have 12, 24 or 84 bays, and \"Auto-tiering Up to 3 primary (media-based) tiers\".", *_SPEC, "2026-12-30"),
    from_dell("Dell's shop calls them the ME5200 series: ME5212, ME5224 and ME5284.", *_SHOP, "2026-12-30"),
    worked_out("The 80 MB every five seconds are from Dell's paper of March 2023 on the first ME5 boxes, the ME5012, ME5024 and ME5084. That the ME5200 series keeps the same limit is assumed. "
               "Its spec sheet doesn't say."),
    worked_out("80 MB in 5 seconds is 16 MB a second, 57.6 GB an hour and 1,382 GB a day. 1,000 GB take 17.4 hours. Begun at nine in the morning, they are up at 02:22."),
    worked_out("That is the best case. It takes the array to know at once what the project is and to go on carrying all night with the ranks it gave during the day. What goes down is not "
               "counted in the 80 MB. Dell doesn't say, and if it is counted, everything takes twice as long."),
    worked_out("The busiest pieces have the highest rank, so they should go first. The project may then feel faster well before all of it is up. The twin counts gigabytes and not how it feels."),
    illustrative("2,000 GB of SSDs full of last month's work, 8,000 GB of hard disks, a project of 1,000 GB, and the two buyers."),
]

#: What was built differently from product_specs/DellME5AutoTiering.md, and why.
CHANGES = [
    "Dell's shop now sells the ME5200 series, where the spec has the first ME5 boxes. Automated tiering is on its spec sheet, so the twin was built, and the options name the new boxes. The limit of 80 MB is "
    "only known from the paper on the first ones.",
    "The spec's steps end with the next morning. A sixth step shows the following Monday, when the next project starts at the bottom again, so that the price comes after the gain.",
    "The spec asked whether new writes go to the fast disks at once. Dell's guide says that scattered writes do and long runs don't, so the story is about old files that are read.",
    "Whether what goes down counts in the 80 MB is still not known. Nor is whether pieces keep their rank through a night in which nobody reads them. Both are said beside the numbers.",
]
