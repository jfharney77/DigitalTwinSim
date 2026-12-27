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

from twinkit.glossary import term

from .leveling import L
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
                details=L(
                    standard=(
                        "Dell's definition: "
                        + term("write-back", "the controller sends a completion signal to the host when the controller cache has received all the data in a transaction")
                        + ". The drives are "
                        "written afterwards. Dell's guide says write-back "
                        "caching is used under all conditions in which the "
                        "energy pack is present and in good condition. In the "
                        "twin a write-back acknowledgement takes 30 "
                        "microseconds (illustrative), and the engine refuses "
                        "to give one unless the pack holds the energy for a "
                        "full save, with margin."
                    ),
                    novice=(
                        "The cache is a small, fast memory on the controller. In "
                        "write-back mode the controller tells the server 'your data is "
                        "saved' as soon as the data is in that memory, and writes it to "
                        "the drives a moment later. That is Dell's own definition. It "
                        "makes saving feel fast. It is only honest because of the energy "
                        "pack, a small store of electricity that can rescue the memory if "
                        "the power fails. Dell's guide says write-back is used whenever "
                        "the pack is present and in good condition. In the twin a "
                        "write-back answer takes 30 millionths of a second (an "
                        "illustrative figure), and the engine refuses to give that early "
                        "answer unless the pack holds enough energy for a full rescue, "
                        "with some to spare."
                    ),
                    expert=(
                        "Dell: completion is signalled once the controller cache holds "
                        "the whole transaction; drives follow. Used whenever the energy "
                        "pack is present and good. Twin: 30 µs per acknowledgement "
                        "(illustrative), refused unless the pack covers a full save with "
                        "margin."
                    ),
                ),
            ),
            CatalogOption(
                id="write-through",
                name="Write-through",
                summary="Acknowledge only when the drives have the data. The honest cost of having no energy in reserve.",
                details=L(
                    standard=(
                        "Dell's definition: "
                        + term("write-through", "the controller signals completion when the disk subsystem has received all the data")
                        + ". "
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
                    novice=(
                        "In write-through mode the controller only tells the server 'your "
                        "data is saved' once the drives really have it. That is Dell's "
                        "definition. Nothing the controller has promised is ever sitting "
                        "only in its own memory, so nothing needs rescuing in a power "
                        "cut. The price is that every save is slower. On RAID 5, a way of "
                        "spreading data over several drives so one can fail, a single "
                        "small save means two reads and two writes on the drives before "
                        "the server hears back. The controller switches to this mode by "
                        "itself when its energy pack has failed, is missing or is not "
                        "charged enough, and switches back when that is fixed (Dell's "
                        "guide). The twin uses 240 millionths of a second per write, an "
                        "illustrative figure; with today's NVMe drives the gap is much "
                        "smaller than it was with spinning disks. This repo's PhysicsME5 "
                        "app works through that cost as arithmetic."
                    ),
                    expert=(
                        "Dell: completion when the disk subsystem holds the data, so "
                        "nothing needs rescue. RAID 5 small write is two reads and two "
                        "writes before the ack. Entered automatically on pack failed, "
                        "missing or below threshold, and reverted when cleared. Twin: 240 "
                        "µs (illustrative). See PhysicsME5 for the write penalty."
                    ),
                ),
            ),
            CatalogOption(
                id="force-write-back",
                name="Force write-back",
                summary="Acknowledge from cache even with no usable energy pack. Fast, and unprotected.",
                details=L(
                    standard=(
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
                    novice=(
                        "This setting makes the controller give the fast, early 'your "
                        "data is saved' answer even when its energy pack cannot back that "
                        "answer up. Dell's guide offers the setting and defines it that "
                        "way. The guide adds a caution: a backup power system is "
                        "recommended, so that no data is lost if the server suddenly "
                        "loses power. The twin plays its story this way as a comparison. "
                        "The same saves and the same power cut, with no stored energy, "
                        "lose 20,480 writes that the server had been told were safe. A "
                        "backup power unit (a UPS) moves the risk but does not remove it. "
                        "A failed power supply or a cord pulled out inside the rack still "
                        "cuts the power."
                    ),
                    expert=(
                        "Dell: ack from cache even with the pack below threshold; a power "
                        "backup system is recommended. Twin contrast: same writes, same "
                        "cut, no stored energy, 20,480 acknowledged writes lost. A UPS "
                        "moves the risk; an in-rack cut remains."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The energy pack is the controller's own small store of "
                        "electricity, kept for emergencies. On the H975i, Dell's guide "
                        "lists it as a supercapacitor. Compared with a battery of the "
                        "same size, a supercapacitor holds far less energy, but it gives "
                        "that energy up quickly, charges fast and can be charged and "
                        "emptied a great many times. Dell says it usually recharges "
                        "within a few minutes. It also drains within hours or days when "
                        "the server is off, which does no harm once the data has been "
                        "copied to flash, a kind of memory that keeps its contents with "
                        "no power. Dell does not publish how much energy it holds. The "
                        "twin assumes 800 joules usable when new and 70% of that when "
                        "aged, against 307 joules needed for a full rescue; both figures "
                        "are illustrative. Broadcom's own cards with this chip have the "
                        "supercapacitor on the card. Dell's sits in a holder inside the "
                        "server."
                    ),
                    expert=(
                        "H975i energy pack per Dell's guide. Low energy, high power, fast "
                        "charge, long cycle life; recharges in minutes, self-discharges "
                        "in hours to days when off, harmless once data is in flash. No "
                        "published capacity; twin assumes 800 J new, 70% aged, against a "
                        "307 J save (illustrative). Dell mounts it in a holder in the "
                        "server."
                    ),
                ),
            ),
            CatalogOption(
                id="battery-perc12",
                name="Lithium-ion battery (PERC 12 H965i, for contrast)",
                summary="The previous generation's pack: more energy, slower to charge, shorter-lived.",
                details=L(
                    standard=(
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
                    novice=(
                        "The older controller, the PERC 12 H965i, used a rechargeable "
                        "lithium-ion battery as its emergency energy store, according to "
                        "Dell's guide. The same guide gives the difference in numbers. A "
                        "fully empty battery can take 2 to 4 hours to recharge. Its learn "
                        "cycle, the routine in which the controller tests how much the "
                        "pack can really hold, runs every 90 days and takes 4 to 8 hours. "
                        "The supercapacitor needs only minutes for both. The two packs do "
                        "the same job: powering one short copy of the memory into flash. "
                        "So the battery's extra energy buys nothing that job needs. It is "
                        "listed here only for comparison. You cannot choose it on the "
                        "H975i."
                    ),
                    expert=(
                        "H965 series pack per Dell's guide. Recharge 2 to 4 hours from "
                        "flat; learn cycle every 90 days, 4 to 8 hours, against minutes "
                        "for the supercapacitor. Same job, a flash save, so the extra "
                        "energy is unused. Contrast only; not an H975i option."
                    ),
                ),
            ),
            CatalogOption(
                id="learn-cycle",
                name="Transparent learn cycle",
                summary="The controller measures its own pack, so the threshold means something.",
                details=L(
                    standard=(
                        "A charge reading is only useful if the capacity "
                        "behind it is known, and capacity fades. Dell's guide "
                        "describes a transparent learn cycle in which "
                        + term("learn cycle", "the pack is discharged to calibrate and gauge its capacity and then charged back up")
                        + ". For the "
                        "supercapacitor it runs after every cold boot and "
                        "every 24 hours and typically completes within 5 to "
                        "10 minutes, and virtual disks stay in write-back "
                        "mode during it. If the pack's state of health is "
                        "found wanting, the pack is declared failed and "
                        "write-back virtual disks go to write-through until "
                        "it is replaced."
                    ),
                    novice=(
                        "Knowing the pack is 'fully charged' only helps if you also know "
                        "how much a full charge holds, and that amount shrinks as the "
                        "pack ages. So the controller tests its own pack. Dell's guide "
                        "calls this a transparent learn cycle: the pack is drained in a "
                        "controlled way to measure what it can hold, then charged up "
                        "again. For the supercapacitor it runs after every start from "
                        "cold and every 24 hours, and usually finishes within 5 to 10 "
                        "minutes. The drives keep working in the fast mode, write-back, "
                        "while it runs. If the test finds the pack in poor health, the "
                        "pack is declared failed, and the controller moves to the slower, "
                        "safe mode, write-through, until the pack is replaced."
                    ),
                    expert=(
                        "Charge is meaningless without known capacity. Dell's transparent "
                        "learn cycle discharges to calibrate, then recharges: after every "
                        "cold boot and every 24 hours, 5 to 10 minutes, write-back "
                        "retained. Poor state of health fails the pack and moves "
                        "write-back virtual disks to write-through until replacement."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The cache is the controller's fast working memory. Dell does not "
                        "say how big it is on the H975i. Dell's specification table says "
                        "only 'Integrated RAID cache' for the H975i, and '8 GB DDR4 3200 "
                        "MT/s cache' for the older H965 series. Its text says the H965 "
                        "cards carry their own memory chips while the H975 cards have the "
                        "cache built in. Broadcom, which makes the chip, says the cache "
                        "is fully integrated and needs no separate memory on the board. "
                        "Some shops list the H975i with 8 GB of DDR4; they appear to have "
                        "read the wrong column, and this twin could not confirm any size. "
                        "The twin's energy sum uses 8 GB as a worst case and labels it "
                        "illustrative. Dell's table also lists no read-ahead for the "
                        "H975i, so the cache settings to choose from are write-back, "
                        "write-through and force write-back."
                    ),
                    expert=(
                        "Dell's table: 'Integrated RAID cache' for the H975i, 8 GB DDR4 "
                        "for the H965. Broadcom: fully integrated, no on-board DDR. "
                        "Reseller 8 GB listings look like the wrong column; no size "
                        "confirmed. Twin uses 8 GB as a worst case (illustrative). No "
                        "read-ahead listed; policies are write-back, write-through, force "
                        "write-back."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "This is the rescue. Flash is a kind of memory that keeps its "
                        "contents with no power, like the storage in a phone. Dell's "
                        "guide says that if the controller is holding data in its cache "
                        "when the power fails or the server is shut down badly, power "
                        "from the energy pack is used to copy that data into flash, where "
                        "it stays until power is back and the server is started. Broadcom "
                        "lists this power-fail backup as a feature of the chip. "
                        "StorageReview reports that the saved copy is encrypted. The twin "
                        "copies the whole 8 GB at 400 MB a second, which takes 20.5 "
                        "seconds at 15 watts. All three of those figures are "
                        "illustrative."
                    ),
                    expert=(
                        "Dell: on outage or improper shutdown the pack powers a cache "
                        "transfer to non-volatile flash, held until restart. Broadcom "
                        "lists ONFI backup at power fail; StorageReview reports the "
                        "offload is encrypted. Twin: 8 GB at 400 MB/s, 20.5 s at 15 W, "
                        "all illustrative."
                    ),
                ),
            ),
            CatalogOption(
                id="indefinite-retention",
                name="Indefinite retention",
                summary="The outage can last as long as it likes.",
                details=L(
                    standard=(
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
                    novice=(
                        "Once the data is in flash, it does not matter how long the power "
                        "stays off. Dell's guide says this non-volatile cache, meaning "
                        "memory that keeps its contents with no power, lets the data be "
                        "stored indefinitely. It also says the supercapacitor running "
                        "down while the server is off puts nothing at risk, because what "
                        "was written to flash stays there. The older design, a "
                        "battery-backed cache, worked differently: the battery kept the "
                        "memory itself switched on, and the data lasted only as long as "
                        "the battery did. Dell PowerMax does the same thing for a whole "
                        "storage array and calls it vault to flash; this repo's "
                        "DellPowerMax twin has a tour stop on it."
                    ),
                    expert=(
                        "Dell: the non-volatile cache holds data indefinitely, and "
                        "supercapacitor discharge while off is no risk. A battery-backed "
                        "cache held data only while the battery lasted. PowerMax's vault "
                        "to flash is the same idea at array scale; see the DellPowerMax "
                        "tour."
                    ),
                ),
            ),
            CatalogOption(
                id="flash-wear",
                name="Flash wear is watched",
                summary="If the flash can no longer hold a save, write-back goes away.",
                details=L(
                    standard=(
                        "The flash is part of the promise, so its health is a "
                        "condition too. Dell's guide lists an event for "
                        "non-volatile cache capacity too low to support data "
                        "backup, on which write-back virtual disks are "
                        "converted to write-through. The rule is the same one "
                        "as for the pack: if the save cannot be completed, "
                        "the early acknowledgement is not given."
                    ),
                    novice=(
                        "Flash memory wears out a little every time it is written. The "
                        "rescue depends on the flash, so the controller watches the "
                        "flash's health as well as the energy pack's. Dell's guide lists "
                        "a warning for the case where the flash no longer has room to "
                        "hold a backup. When that happens, drives in the fast mode, "
                        "write-back, are moved to the slower, safe mode, write-through. "
                        "It is the same rule as for the pack: if the rescue could not be "
                        "finished, the controller stops giving the early 'saved' answer."
                    ),
                    expert=(
                        "Flash health is a condition too. Dell lists an event for "
                        "non-volatile cache capacity too low for backup, which converts "
                        "write-back virtual disks to write-through. Same rule as the "
                        "pack: no completable save, no early ack."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "This is the chip that runs the controller. Dell lists it as a "
                        "Broadcom RAID-on-chip, the SAS5132W, where the older H965 series "
                        "used the SAS4116W. Broadcom's description says it has a two-core "
                        "Arm processor, a built-in cache and a flash backup for power "
                        "failures, and that it is aimed at solid-state drives. Broadcom "
                        "claims up to 14 million read or write operations a second and up "
                        "to 58 GB a second through a 16-lane PCIe Gen 5 connection. Those "
                        "are Broadcom's numbers for the chip, not Dell's numbers for the "
                        "card. Dell's guide also notes that the controller appears to the "
                        "server as four separate PCIe devices."
                    ),
                    expert=(
                        "Broadcom SAS5132W RAID-on-chip per Dell (H965: SAS4116W). "
                        "Dual-core Arm, integrated cache, flash backup, SSD-oriented. "
                        "Broadcom's silicon figures, not Dell's: up to 14M IOPS and 58 "
                        "GB/s over PCIe Gen 5 x16. Presents four PCIe functions to the "
                        "host."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The older PERC 12 H965 came in several shapes: a plug-in card, a "
                        "front card, a modular version and one for drives outside the "
                        "server. Dell's guide lists the H975i in one shape only, a front "
                        "controller. It sits at the front of the server with connectors "
                        "to the backplane, the board the drives plug into, and it talks "
                        "to the server over 16 lanes of PCIe Gen 5 (the H965 used the "
                        "older Gen 4). The R770AP spec sheet names a front version for "
                        "Dell's DC-MHS modular server design. The guide's steps for the "
                        "R770 mention a first and a second controller, and StorageReview "
                        "tested two in one server, but Dell's guide does not say how many "
                        "a server can take."
                    ),
                    expert=(
                        "Front controller only in Dell's guide, with backplane connectors "
                        "and a PCIe Gen 5 x16 host interface (H965: Gen 4, four form "
                        "factors). R770AP lists a DC-MHS front variant. Two per server "
                        "appear in the R770 procedures and StorageReview's test; no "
                        "per-server count is published."
                    ),
                ),
            ),
            CatalogOption(
                id="supported-servers",
                name="17th-generation PowerEdge servers",
                summary="R670, R770, R770AP, R6715, R6725, R7715, R7725 (Dell's support matrix).",
                details=L(
                    standard=(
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
                    novice=(
                        "Dell's support list says which servers can take this controller: "
                        "the PowerEdge R670, R770, R770AP, R6715, R6725, R7715 and R7725. "
                        "It is not supported in the R570 or R470. The R770's spec sheet "
                        "lists the Front PERC H975i among the controllers that go inside "
                        "it. This repo's DellPowerEdgeR770 twin follows that server as it "
                        "powers on. There, the management card checks the server's "
                        "built-in software before the main processor board is given "
                        "power, and the controller shown here starts up after that."
                    ),
                    expert=(
                        "Dell's matrix: R670, R770, R770AP, R6715, R6725, R7715, R7725; "
                        "not R570 or R470. The R770 spec sheet lists the Front PERC "
                        "H975i. In the DellPowerEdgeR770 twin's power-on the controller "
                        "comes up after firmware verification."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "NVMe is the modern, fast way for a solid-state drive to connect, "
                        "using the same PCIe links as other parts inside a computer. "
                        "Dell's specification table lists only NVMe drives for the H975i, "
                        "at three speed generations (8, 16 and 32 GT/s) and with at most "
                        "two lanes to each drive. Older SAS and SATA drives need a "
                        "different PERC model. The chip itself can run SAS drives; "
                        "leaving them out is Dell's choice for this product. "
                        "Business-grade NVMe drives also protect, through a power cut, "
                        "the writes they have already accepted. That is a separate "
                        "promise from the controller's. The drive protects what has "
                        "reached it. The controller protects what has not reached a drive "
                        "yet."
                    ),
                    expert=(
                        "NVMe only in Dell's table: 8, 16 and 32 GT/s, two lanes per "
                        "drive maximum. SAS/SATA need another PERC (the chip supports "
                        "SAS; the restriction is Dell's). Drive power-loss protection "
                        "covers what reached the drive; the controller covers what has "
                        "not."
                    ),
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
                details=L(
                    standard=(
                        "RAID 5 spreads data across the drives with one "
                        "strip of parity per stripe, so any single drive can "
                        "fail. A small write must read the old data and old "
                        "parity and write new data and new parity. The cache "
                        "helps in two ways. It hides that cost from the host. "
                        "And it closes the write hole: "
                        + term("write hole", "if power fails between writing data and writing parity, the stripe is inconsistent on the drives")
                        + ", and the controller "
                        "still holds the new data to finish it at the next "
                        "start. Dell's guide warns that if the offload "
                        "fails, write journals may be lost on parity arrays."
                    ),
                    novice=(
                        "RAID 5 spreads data across several drives and adds one extra "
                        "piece per row, called parity, which is worked out from the "
                        "others. If any one drive fails, its contents can be rebuilt from "
                        "the rest. The cost is that a small save needs four steps on the "
                        "drives: read the old data and the old parity, then write the new "
                        "data and the new parity. The cache helps in two ways. It hides "
                        "that wait from the server. And it closes what is called the "
                        "write hole. If the power fails after the data is written but "
                        "before the parity is, the row on the drives no longer adds up. "
                        "The controller still holds the new data in its rescued cache, so "
                        "it can finish the job at the next start. Dell's guide warns that "
                        "if the rescue to flash fails, those records of unfinished writes "
                        "may be lost on drive groups that use parity."
                    ),
                    expert=(
                        "Single parity strip per stripe; a small write is read data, read "
                        "parity, write data, write parity. The cache hides that cost and "
                        "closes the write hole: a cut between data and parity is "
                        "completed from preserved cache at restart. Dell warns that a "
                        "failed offload may lose write journals on parity arrays."
                    ),
                ),
            ),
            CatalogOption(
                id="raid6",
                name="RAID 6",
                summary="Two parities, two drive failures tolerated, six operations per small write.",
                details=L(
                    standard=(
                        "RAID 6 keeps two independent parity strips per "
                        "stripe. A small write is three reads and three "
                        "writes, so write-through costs more here and "
                        "write-back hides more. The exposure during a power "
                        "cut is the same shape as RAID 5's."
                    ),
                    novice=(
                        "RAID 6 keeps two separate parity pieces for every row of data, "
                        "so two drives can fail and nothing is lost. Parity is extra "
                        "information worked out from the data, used to rebuild a missing "
                        "drive. The price is more work on each small save: three reads "
                        "and three writes on the drives. So the slow, safe mode "
                        "(write-through) costs more here than on RAID 5, and the fast "
                        "mode (write-back) hides more. In a power cut the danger is the "
                        "same kind as on RAID 5."
                    ),
                    expert=(
                        "Dual parity: three reads and three writes per small write, so "
                        "write-through costs more and write-back hides more. Power-cut "
                        "exposure has the same shape as RAID 5."
                    ),
                ),
            ),
            CatalogOption(
                id="raid10",
                name="RAID 1 and RAID 10",
                summary="Mirrors: two writes per write, no parity to compute.",
                details=L(
                    standard=(
                        "Mirroring writes every strip twice and reads "
                        "nothing first. Write-through is cheaper than on "
                        "parity levels, though two copies written at "
                        "different instants can still disagree after a cut, "
                        "so the cache still has work to do."
                    ),
                    novice=(
                        "Mirroring means keeping two identical copies of everything on "
                        "different drives. Every save is written twice, and nothing has "
                        "to be read first, because there is no parity to work out. That "
                        "makes the slow, safe mode (write-through) cheaper here than on "
                        "RAID 5 or RAID 6. The cache is still needed, though. The two "
                        "copies are written at slightly different moments, so after a "
                        "power cut they can disagree, and the controller has to put that "
                        "right."
                    ),
                    expert=(
                        "Two writes per write, no read-modify-write. Write-through is "
                        "cheaper than on parity levels, but mirror halves written at "
                        "different instants can still diverge after a cut."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "iDRAC is the small management computer built into a Dell server, "
                        "used to watch and control it from a distance. Dell's guide says "
                        "the energy pack's condition is reported there, in Dell's "
                        "OpenManage software and in the controller's own setup screen. "
                        "The warnings include energy pack failed, energy pack degraded, "
                        "energy pack charging, and write policy changed to write-through. "
                        "The guide advises waiting until the pack shows ready or optimal "
                        "before putting real work on the server. The exact message codes "
                        "were not checked for this twin. This repo's DellIDRAC twin shows "
                        "the management computer that carries those warnings."
                    ),
                    expert=(
                        "Pack status is reported in iDRAC, OpenManage and the "
                        "configuration utility: failed, degraded, charging, write policy "
                        "changed to write-through. Wait for ready or optimal before "
                        "production load. Message IDs not verified. See the DellIDRAC "
                        "twin."
                    ),
                ),
            ),
            CatalogOption(
                id="policy-change-alert",
                name="The write-through alert is a performance alert",
                summary="Data is safe when it fires. Throughput is what changed.",
                details=L(
                    standard=(
                        "A virtual disk that drops to write-through has lost "
                        "nothing; it has become slower. That makes the alert "
                        "easy to ignore and worth watching, because the "
                        "application's latency has changed with no change to "
                        "the application. The twin's first three steps show "
                        "the same state at every cold start, for the minutes "
                        "the supercapacitor takes to charge."
                    ),
                    novice=(
                        "When a group of drives drops to the slow, safe mode, "
                        "write-through, no data has been lost. The server has only become "
                        "slower. That makes the warning easy to ignore. It is still worth "
                        "watching, because the application now waits longer for each save "
                        "even though nobody changed the application. The twin's first "
                        "three steps show this same state. It happens at every start from "
                        "cold, for the few minutes the supercapacitor needs to charge."
                    ),
                    expert=(
                        "A drop to write-through loses nothing; it costs latency with no "
                        "application change, which is why the alert gets ignored. The "
                        "twin's first three steps show the same state at every cold start "
                        "while the supercapacitor charges."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "A server can have two power supplies fed from two separate "
                        "lines, and a UPS, a battery unit that keeps things running for a "
                        "while when the mains fails. Together they remove most causes of "
                        "a sudden power cut. They do not remove all of them. A breaker "
                        "can trip inside the rack. A power board inside the server can "
                        "fail. Faulty built-in software can switch the power off. A "
                        "person can pull the wrong cord. The energy pack covers only the "
                        "controller, and only for seconds, but it works whatever the "
                        "cause. Dell PowerStore makes the same promise for a whole "
                        "storage array using a mirrored pair of special memory drives; "
                        "this repo's DellPowerStore twin follows that."
                    ),
                    expert=(
                        "Dual feeds and a UPS remove most cuts, not an in-rack breaker, a "
                        "failed power distribution board, a firmware fault or a person. "
                        "The pack covers the controller alone, for seconds, regardless of "
                        "cause. PowerStore's mirrored NVRAM is the array-scale "
                        "equivalent."
                    ),
                ),
            ),
        ],
    ),
]
