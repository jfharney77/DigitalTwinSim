"""Configuration catalog for the PERC H975i twin — backend data, not frontend
code. Categories map onto the block map via ``region_ids`` so the UI can
light up where an option lives. A RAID controller is one card, so few
"options" here are ordered separately: some are parts of the card, some are
policies an administrator sets, and one is the policy the controller picks
for itself when its energy pack cannot back an early acknowledgement. Copy is
written for a technically skilled reader new to RAID controllers; vocabulary
(write-back, write-through, parity, stripe, write hole, supercapacitor, learn
cycle, preserved cache) is spelled out on first use. Figures are Dell's,
Broadcom's or StorageReview's where cited; everything else is illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_DRIVES = ["drive-1", "drive-2", "drive-3", "drive-4"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="cache-policy",
        name="Write cache policy",
        blurb=(
            "When does the controller tell the host a write is done? This "
            "one setting is the twin's subject, and one of its three values "
            "is chosen by the controller, not by you."
        ),
        limits="Set per virtual disk; write-back is the default (Dell). The controller overrides it to write-through when the energy pack cannot back it",
        region_ids=["cache", "roc", "energy-pack"],
        options=[
            CatalogOption(
                id="write-back",
                name="Write-back",
                summary="Acknowledge when the cache has the data. Fast, and backed by the energy pack.",
                details=(
                    "Dell's definition: the controller sends a completion "
                    "signal to the host when the controller cache has "
                    "received all the data in a transaction. The drives are "
                    "written afterwards. Dell's guide says write-back "
                    "caching is used under all conditions in which the "
                    "energy pack is present and in good condition. In the "
                    "twin a write-back acknowledgement takes 30 "
                    "microseconds (illustrative), and the engine refuses "
                    "to give one unless the pack holds the energy for a "
                    "full save, with margin."
                ),
            ),
            CatalogOption(
                id="write-through",
                name="Write-through",
                summary="Acknowledge only when the drives have the data. The honest cost of having no energy in reserve.",
                details=(
                    "Dell's definition: the controller signals completion "
                    "when the disk subsystem has received all the data. "
                    "Nothing acknowledged is ever held only by the "
                    "controller, so no rescue is needed. The price is paid "
                    "on every write: on RAID 5 a small write is two reads "
                    "and two writes on the drives before the host hears "
                    "back. The controller moves write-back virtual disks "
                    "here by itself when the pack has failed, is missing, "
                    "or is below its charge threshold, and moves them back "
                    "when the condition clears (Dell's guide). The twin "
                    "uses 240 microseconds per write (illustrative; on "
                    "NVMe the gap is much smaller than it was on spinning "
                    "disks). This repo's PhysicsME5 app works through the "
                    "RAID write penalty and write-through as arithmetic."
                ),
            ),
            CatalogOption(
                id="force-write-back",
                name="Force write-back",
                summary="Acknowledge from cache even with no usable energy pack. Fast, and unprotected.",
                details=(
                    "Dell's guide offers this setting and defines it: "
                    "completion is signalled when the cache has the data, "
                    "even if the energy pack is below the threshold "
                    "charge. It carries a caution that a power backup "
                    "system is recommended, to ensure there is no loss of "
                    "data if the system suddenly loses power. The twin "
                    "runs its trace this way as a contrast: the same "
                    "writes and the same cut, with no stored energy, lose "
                    "20,480 acknowledged writes. An uninterruptible power "
                    "supply moves the risk; it does not remove it, since "
                    "a failed power supply or a pulled cord inside the "
                    "rack is still a cut."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="energy-pack",
        name="Energy pack",
        blurb=(
            "A small store of energy that pays for one thing: copying the "
            "cache to flash when the server's power is gone."
        ),
        limits="One pack per controller; capacity, voltage and hold-up time not published by Dell",
        region_ids=["energy-pack"],
        options=[
            CatalogOption(
                id="supercapacitor",
                name="Supercapacitor (PERC 13 H975i)",
                summary="Charges in minutes, lasts for years, stores little. That is enough.",
                details=(
                    "Dell's guide lists the H975i's energy pack as a "
                    "supercapacitor. A supercapacitor stores far less "
                    "energy than a battery of the same size and delivers "
                    "it readily, charges fast and tolerates many cycles. "
                    "Dell says it typically recharges within a few "
                    "minutes, and discharges within hours to days when "
                    "the system is off, which presents no risk once the "
                    "data is in flash. Dell publishes no capacity. The "
                    "twin assumes 800 J usable when new and 70% of that "
                    "when aged, against 307 J for a full save: both "
                    "illustrative. Broadcom's own adapters on this chip "
                    "embed the supercapacitor on the card; Dell's sits in "
                    "a holder in the server."
                ),
            ),
            CatalogOption(
                id="battery-perc12",
                name="Lithium-ion battery (PERC 12 H965i, for contrast)",
                summary="The previous generation's pack: more energy, slower to charge, shorter-lived.",
                details=(
                    "Dell's guide lists the H965 series' energy pack as a "
                    "battery. The same guide gives the contrast in "
                    "numbers: a fully discharged lithium-ion pack may "
                    "need 2 to 4 hours to recharge, and its learn cycle "
                    "runs every 90 days and takes 4 to 8 hours, against "
                    "minutes for the supercapacitor. Both packs do the "
                    "same job, a flash save, so the battery's extra "
                    "energy buys nothing the save needs. It is listed "
                    "here for the comparison; it is not an option on the "
                    "H975i."
                ),
            ),
            CatalogOption(
                id="learn-cycle",
                name="Transparent learn cycle",
                summary="The controller measures its own pack, so the threshold means something.",
                details=(
                    "A charge reading is only useful if the capacity "
                    "behind it is known, and capacity fades. Dell's guide "
                    "describes a transparent learn cycle in which the "
                    "pack is discharged to calibrate and gauge its "
                    "capacity and then charged back up. For the "
                    "supercapacitor it runs after every cold boot and "
                    "every 24 hours and typically completes within 5 to "
                    "10 minutes, and virtual disks stay in write-back "
                    "mode during it. If the pack's state of health is "
                    "found wanting, the pack is declared failed and "
                    "write-back virtual disks go to write-through until "
                    "it is replaced."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cache-memory",
        name="Cache memory",
        blurb=(
            "Where an acknowledged write lives until the drives have it. "
            "Fast, and empty the instant it loses power."
        ),
        limits="Size not published for the H975i",
        region_ids=["cache"],
        options=[
            CatalogOption(
                id="integrated-cache",
                name="Integrated RAID cache (H975i)",
                summary="Dell gives no size. The 8 GB in some listings is the H965i's.",
                details=(
                    "Dell's specification table reads 'Integrated RAID "
                    "cache' for the H975i and '8 GB DDR4 3200 MT/s cache' "
                    "for the H965 series, and its text says the H965 "
                    "cards contain local DRAM while the H975 cards "
                    "contain integrated RAID cache. Broadcom says of the "
                    "chip that its RAID cache is fully integrated and "
                    "needs no on-board DDR. Reseller listings that give "
                    "the H975i 8 GB of DDR4 appear to have read the wrong "
                    "column; this twin could not confirm any size. Its "
                    "energy sum uses 8 GB as a worst case and labels it "
                    "illustrative. Dell's table also lists no read-ahead "
                    "for the H975i: the cache policy choices are "
                    "write-back, write-through and force write-back."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="flash-backup",
        name="Flash backup",
        blurb=(
            "Non-volatile memory on the controller. Written only in an "
            "emergency, and then it holds the cache for as long as it "
            "takes."
        ),
        limits="Must hold the whole cache; size and write rate not published",
        region_ids=["flash", "cache"],
        options=[
            CatalogOption(
                id="nand-offload",
                name="Cache offload to NAND flash",
                summary="The save: cache to flash, on the pack, in seconds.",
                details=(
                    "Dell's guide: if the controller has data in cache "
                    "during a power outage or improper shutdown, power "
                    "from the energy pack is used to transfer the cache "
                    "data to non-volatile flash storage, where it remains "
                    "until power is restored and the system is started. "
                    "Broadcom lists backup at power fail over the Open "
                    "NAND Flash Interface for the chip. StorageReview "
                    "reports that the offloaded cache is encrypted. The "
                    "twin copies the whole 8 GB image at 400 MB/s, 20.5 "
                    "seconds at 15 W; all three figures are illustrative."
                ),
            ),
            CatalogOption(
                id="indefinite-retention",
                name="Indefinite retention",
                summary="The outage can last as long as it likes.",
                details=(
                    "Dell's guide says the non-volatile cache allows "
                    "controller cache data to be stored indefinitely, "
                    "and that a supercapacitor discharging while the "
                    "server is off presents no risk of data loss, because "
                    "data already written to flash stays there. A "
                    "battery-backed cache, the older design, kept the "
                    "memory itself powered and held data only while the "
                    "battery lasted. Dell PowerMax does the same thing at "
                    "array scale and calls it vault to flash; this repo's "
                    "DellPowerMax twin has a tour beat on it."
                ),
            ),
            CatalogOption(
                id="flash-wear",
                name="Flash wear is watched",
                summary="If the flash can no longer hold a save, write-back goes away.",
                details=(
                    "The flash is part of the promise, so its health is a "
                    "condition too. Dell's guide lists an event for "
                    "non-volatile cache capacity too low to support data "
                    "backup, on which write-back virtual disks are "
                    "converted to write-through. The rule is the same one "
                    "as for the pack: if the save cannot be completed, "
                    "the early acknowledgement is not given."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="raid-on-chip",
        name="RAID-on-chip",
        blurb=(
            "The controller's processor. It runs the array on server "
            "power, and runs the save on the pack."
        ),
        limits="One per controller",
        region_ids=["roc"],
        options=[
            CatalogOption(
                id="sas5132w",
                name="Broadcom SAS5132W",
                summary="The chip Dell's guide names for the H975i.",
                details=(
                    "Dell lists the H975i's processor as a Broadcom "
                    "RAID-on-chip, SAS5132W chipset, where the H965 "
                    "series uses the SAS4116W. Broadcom's brief describes "
                    "a dual-core Arm processor, a fully integrated RAID "
                    "cache and flash backup at power fail, and says the "
                    "part is aimed at solid-state drives. Broadcom "
                    "claims up to 14 million IOPS and up to 58 GB/s "
                    "through a 16-lane PCIe Gen 5 interface for the chip; "
                    "those are Broadcom's figures for the silicon, not "
                    "Dell's for the card. Dell's guide notes that the "
                    "controller presents itself to the host as four PCIe "
                    "functions."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host-interface",
        name="Host interface and placement",
        blurb=(
            "A front controller: it mounts on the drive backplane and "
            "reaches the processors over PCIe, with no rear card slot "
            "used."
        ),
        limits="16-lane PCIe Gen 5 to the host (Dell)",
        region_ids=["host-link", "host", "backplane"],
        options=[
            CatalogOption(
                id="front-x16",
                name="PERC H975i Front",
                summary="The only H975i form Dell's guide lists.",
                details=(
                    "The PERC 12 H965 came as an adapter card, a front "
                    "card, a modular version and an external version. "
                    "Dell's guide lists the H975i as a front controller "
                    "only, with connectors to the backplane and a 16-lane "
                    "PCIe Gen 5 host interface (the H965's is Gen 4). "
                    "The R770AP spec sheet names a DC-MHS front variant. "
                    "The guide's R770 procedures refer to a first and a "
                    "second controller, and StorageReview tested two in "
                    "one server; Dell's guide gives no per-server count."
                ),
            ),
            CatalogOption(
                id="supported-servers",
                name="17th-generation PowerEdge servers",
                summary="R670, R770, R770AP, R6715, R6725, R7715, R7725 (Dell's support matrix).",
                details=(
                    "Dell's support matrix marks the H975i series as "
                    "supported in the PowerEdge R670, R770, R770AP, "
                    "R6715, R6725, R7715 and R7725, and not in the R570 "
                    "or R470. The R770 spec sheet lists the Front PERC "
                    "H975i among its internal controllers. This repo's "
                    "DellPowerEdgeR770 twin follows that server's "
                    "power-on, in which the management card verifies "
                    "firmware before the processor board gets power; the "
                    "controller here comes up after that."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Drives",
        blurb=(
            "NVMe only. The drives are where every write must end up, "
            "and they stop with the server."
        ),
        limits="16 NVMe drives per controller; PCIe Gen 3, 4 or 5, at most 2 lanes per drive (Dell)",
        region_ids=[*_DRIVES, "backplane"],
        options=[
            CatalogOption(
                id="nvme",
                name="NVMe solid-state drives",
                summary="Gen 3, Gen 4 and Gen 5 NVMe, up to sixteen per controller.",
                details=(
                    "Dell's specification table lists only NVMe drive "
                    "types for the H975i, at 8, 16 and 32 GT/s and a "
                    "maximum of two lanes per drive. SAS and SATA drives "
                    "need a different PERC. The chip itself supports "
                    "SAS; the restriction is Dell's product. Enterprise "
                    "NVMe drives have their own power-loss protection "
                    "for writes they have accepted, which is a separate "
                    "promise from the controller's: the drive protects "
                    "what reached it, the controller protects what has "
                    "not reached a drive yet."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="raid-levels",
        name="RAID level",
        blurb=(
            "How data and redundancy are laid across the drives. Parity "
            "levels are where a cache earns its keep twice."
        ),
        limits="RAID 0, 1, 5, 6, 10, 50, 60 (Dell); 64 KB strip only",
        region_ids=[*_DRIVES, "roc"],
        options=[
            CatalogOption(
                id="raid5",
                name="RAID 5 (the trace)",
                summary="One drive's worth of parity; four drive operations per small write.",
                details=(
                    "RAID 5 spreads data across the drives with one "
                    "strip of parity per stripe, so any single drive can "
                    "fail. A small write must read the old data and old "
                    "parity and write new data and new parity. The cache "
                    "helps in two ways. It hides that cost from the host. "
                    "And it closes the write hole: if power fails "
                    "between writing data and writing parity, the stripe "
                    "is inconsistent on the drives, and the controller "
                    "still holds the new data to finish it at the next "
                    "start. Dell's guide warns that if the offload "
                    "fails, write journals may be lost on parity arrays."
                ),
            ),
            CatalogOption(
                id="raid6",
                name="RAID 6",
                summary="Two parities, two drive failures tolerated, six operations per small write.",
                details=(
                    "RAID 6 keeps two independent parity strips per "
                    "stripe. A small write is three reads and three "
                    "writes, so write-through costs more here and "
                    "write-back hides more. The exposure during a power "
                    "cut is the same shape as RAID 5's."
                ),
            ),
            CatalogOption(
                id="raid10",
                name="RAID 1 and RAID 10",
                summary="Mirrors: two writes per write, no parity to compute.",
                details=(
                    "Mirroring writes every strip twice and reads "
                    "nothing first. Write-through is cheaper than on "
                    "parity levels, though two copies written at "
                    "different instants can still disagree after a cut, "
                    "so the cache still has work to do."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="monitoring",
        name="Monitoring",
        blurb=(
            "The pack's health decides the cache policy, so somebody "
            "should be told when it changes."
        ),
        limits="Reported through iDRAC, OpenManage and the controller's own configuration utility (Dell)",
        region_ids=["idrac", "energy-pack"],
        options=[
            CatalogOption(
                id="idrac-pack-status",
                name="Energy pack status in iDRAC",
                summary="Charging, degraded, failed, ready.",
                details=(
                    "Dell's guide says the pack's status is reported in "
                    "iDRAC, OpenManage and the configuration utility, "
                    "with alerts including energy pack failed, energy "
                    "pack degraded, energy pack charging and write "
                    "policy changed to write-through, and advises "
                    "waiting for a ready or optimal status before "
                    "production load. The exact message identifiers "
                    "were not checked for this twin. This repo's "
                    "DellIDRAC twin shows the management controller "
                    "that carries those alerts."
                ),
            ),
            CatalogOption(
                id="policy-change-alert",
                name="The write-through alert is a performance alert",
                summary="Data is safe when it fires. Throughput is what changed.",
                details=(
                    "A virtual disk that drops to write-through has lost "
                    "nothing; it has become slower. That makes the alert "
                    "easy to ignore and worth watching, because the "
                    "application's latency has changed with no change to "
                    "the application. The twin's first three steps show "
                    "the same state at every cold start, for the minutes "
                    "the supercapacitor takes to charge."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="server-power",
        name="Server power",
        blurb=(
            "What the controller runs on until it is gone. Redundant "
            "supplies make a cut rare; they do not make it impossible."
        ),
        limits="Outside the controller; the pack covers the controller only, never the drives",
        region_ids=["server-power"],
        options=[
            CatalogOption(
                id="redundant-psu",
                name="Redundant power supplies and a UPS",
                summary="Fewer cuts. The pack is for the ones that still happen.",
                details=(
                    "Two power supplies on separate feeds and an "
                    "uninterruptible supply upstream remove most causes "
                    "of a sudden cut. They do not cover a tripped "
                    "breaker inside the rack, a failed power "
                    "distribution board, a firmware fault that drops the "
                    "rails, or a person. The energy pack covers the "
                    "controller alone, for seconds, whatever the cause. "
                    "Dell PowerStore makes the same promise at array "
                    "scale with mirrored NVRAM drives; this repo's "
                    "DellPowerStore twin follows that."
                ),
            ),
        ],
    ),
]
