"""Component catalog for the PowerEdge C6600 twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
multi-node servers: Dell vocabulary (sled, 2U4N, iDRAC, BOSS, OCP, PERC,
E3.S, DLC, EIPT) is spelled out on first use. Counts and ratings are Dell's
where the sources in anatomy.py give them, or StorageReview's where noted;
anything else is illustrative and says so.

The categories are ordered to make the twin's argument: what the enclosure
shares comes first and is short, and what each sled owns comes after and is
long."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_CPU = [f"cpu-s{i}" for i in range(1, 5)]
_IDRAC = [f"idrac-s{i}" for i in range(1, 5)]
_NIC = [f"nic-s{i}" for i in range(1, 5)]
_DRIVES = [f"drives-s{i}" for i in range(1, 5)]
_FANS = [f"fan-{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="enclosure",
        name="Enclosure",
        blurb=(
            L(
                standard=(
                    "The 2U box itself: sheet metal, two midplanes, a power "
                    "distribution board, a chassis management board, and the front "
                    "bays. It is chosen by its drive backplane."
                ),
                novice=(
                    "This is the box itself, which is two rack units tall (2U). It "
                    "is the metal case, the two boards the sleds plug into "
                    "(midplanes), a board that hands out electricity, a small "
                    "chassis management board, and the drive slots at the front. A "
                    "buyer chooses between versions of it by the kind of drive "
                    "board, called the backplane, at the front."
                ),
                expert=(
                    "The 2U chassis: midplanes, PDB, CM board, front bays. Selected "
                    "by backplane."
                ),
            )
        ),
        limits="Four sled slots; every slot holds a sled or a blank",
        region_ids=["power-dist", "cm-board"],
        options=[
            CatalogOption(
                id="c6600-16sff",
                name="C6600 with sixteen 2.5-inch bays",
                summary=(
                    "Sixteen front bays, four cabled to each sled, for "
                    "SAS/SATA, NVMe, or a universal backplane that takes both."
                ),
                details=(
                    L(
                        standard=(
                            "The enclosure the map draws. Dell's guide lists three "
                            "2.5-inch backplanes: SAS/SATA, NVMe, and a universal "
                            "backplane that accepts either drive type in a bay. In "
                            "each, the bays are split evenly between the sleds and "
                            "cabled straight to them, as StorageReview's review "
                            "describes. A sled sees its own bays and no others. Dell "
                            "notes that a universal-backplane system must be ordered "
                            "with at least one SAS/SATA drive and one NVMe drive for "
                            "full factory validation."
                        ),
                        novice=(
                            "This is the version of the box that the map draws. Dell's "
                            "guide lists three kinds of drive board, or backplane, for "
                            "2.5-inch drives. One takes the older SAS and SATA drives, one "
                            "takes the faster NVMe drives, and a universal one accepts "
                            "either kind in any bay. In all three the bays are divided "
                            "equally between the sleds and wired straight to them, as the "
                            "review by StorageReview describes. A sled sees its own bays "
                            "and no others. Dell adds one note. A system with the universal "
                            "backplane has to be ordered with at least one SAS or SATA "
                            "drive and at least one NVMe drive, so that the factory can "
                            "test both kinds fully."
                        ),
                        expert=(
                            "As drawn. Three 2.5-inch backplanes: SAS/SATA, NVMe, "
                            "universal. Bays split evenly and cabled directly per sled "
                            "(StorageReview). Universal-backplane orders need at least one "
                            "SAS/SATA and one NVMe drive for full factory validation."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="c6600-e3s",
                name="C6600 with eight E3.S bays",
                summary=(
                    "Eight E3.S NVMe bays, two per sled, with more of the "
                    "front left open to air."
                ),
                details=(
                    L(
                        standard=(
                            "E3.S is a newer solid-state drive shape from the EDSFF "
                            "(Enterprise and Datacenter Standard Form Factor) family, "
                            "slimmer than a 2.5-inch drive and built for NVMe. This "
                            "enclosure gives each sled two bays. StorageReview tested "
                            "this version with PCIe Gen5 drives. Fewer bays leave "
                            "more open area at the front, and Dell's thermal tables "
                            "allow hotter processors in the E3.S and no-backplane "
                            "enclosures than in the 2.5-inch ones."
                        ),
                        novice=(
                            "E3.S is a newer shape of solid-state drive. It belongs to a "
                            "family of shapes called EDSFF, which stands for Enterprise and "
                            "Datacenter Standard Form Factor. It is slimmer than a 2.5-inch "
                            "drive and designed for NVMe, the fast way of connecting "
                            "solid-state drives. This version of the box gives each sled "
                            "two bays. StorageReview tested it with drives that use the "
                            "newest generation of that connection, PCIe Gen5. Having fewer "
                            "bays leaves more of the front open for air to come in. Dell's "
                            "cooling tables allow hotter processors in this version and in "
                            "the version with no bays than in the 2.5-inch versions."
                        ),
                        expert=(
                            "E3.S (EDSFF) NVMe, two bays per sled; StorageReview tested "
                            "with PCIe Gen5 drives. More open front area, and Dell's "
                            "thermal tables allow hotter processors here and in the "
                            "no-backplane enclosure than with 2.5-inch bays."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="c6600-diskless",
                name="C6600 with no backplane",
                summary=(
                    "No front bays: each sled boots from its own internal "
                    "drives or the network."
                ),
                details=(
                    L(
                        standard=(
                            "Dell's guide shows a diskless front. With no backplane "
                            "the enclosure shares even less than the map draws: the "
                            "sleds boot from their own BOSS-N1 modules or over the "
                            "network, and the whole front is intake. It is the "
                            "configuration with the most thermal headroom in Dell's "
                            "tables, and a common choice for compute clusters whose "
                            "data lives elsewhere."
                        ),
                        novice=(
                            "Dell's guide shows a version of the box with no drive bays at "
                            "the front at all. Without the drive board, the sleds share "
                            "even less than the map draws. Each one starts up from its own "
                            "internal boot card (BOSS-N1) or over the network, and the "
                            "whole front of the box is an opening for cool air. In Dell's "
                            "tables this is the version with the most room to spare on "
                            "cooling. It is a common choice for compute clusters, where the "
                            "data is kept somewhere else."
                        ),
                        expert=(
                            "Diskless front: boot from BOSS-N1 or the network, full-face "
                            "intake, the most thermal headroom in Dell's tables. Common for "
                            "compute clusters with data elsewhere."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=(
            L(
                standard=(
                    "Two hot-swap supplies feed all four sleds. With cooling, this "
                    "is one of the two things the sleds share."
                ),
                novice=(
                    "Two power supplies feed all four sleds, and either can be "
                    "replaced while the servers keep running. Power is one of only "
                    "two things the sleds share. The other is cooling."
                ),
                expert=(
                    "Two hot-swap PSUs for four sleds; shared, like cooling."
                ),
            )
        ),
        limits="Two supplies, matched; redundant only while the enclosure's draw fits within one",
        region_ids=["psu-1", "psu-2", "power-dist"],
        options=[
            CatalogOption(
                id="psu-2400",
                name="2,400 W Platinum",
                summary=(
                    "The supply the trace assumes: 100 to 240 V AC, or 240 V DC."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "Dell lists a 2,400 W supply rated 80 PLUS Platinum that "
                                "accepts 100 to 240 V AC. The trace's four sleds peak near "
                                "1,030 W at the wall (illustrative), so one supply carries the "
                                "enclosure and the second is a true spare. That is the meaning "
                                "of 1+1 redundancy: "
                                + term("1+1 redundancy", "either supply can fail or be swapped with the sleds running")
                                + "."
                            )
                        ),
                        novice=(
                            "Dell lists a 2,400 watt supply with an efficiency grade called "
                            "80 PLUS Platinum, which works on wall voltages from 100 to 240 "
                            "volts. In the playback the four sleds together draw about "
                            "1,030 watts from the wall at their busiest, an illustrative "
                            "figure. So one supply alone can run the whole box, and the "
                            "second is a true spare. That is what 1+1 redundancy means. "
                            "Either supply can fail, or be pulled out and replaced, while "
                            "the sleds keep running."
                        ),
                        expert=(
                            "2,400 W 80 PLUS Platinum, 100 to 240 V AC. The trace peaks "
                            "near 1,030 W at the wall (illustrative), so one supply carries "
                            "the enclosure: true 1+1."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="psu-1800",
                name="1,800 W Titanium",
                summary="The smallest listed supply, 200 to 240 V AC only.",
                details=(
                    L(
                        standard=(
                            "Titanium is the highest 80 PLUS efficiency grade. An "
                            "1,800 W pair suits four modest sleds. With four heavily "
                            "specified sleds the enclosure can ask for more than "
                            "1,800 W, and then the pair still powers the box but is "
                            "no longer redundant. This is why Dell's guide warns, in "
                            "capitals, that customers must size supplies with its "
                            "Enterprise Infrastructure Planning Tool (EIPT) before "
                            "ordering."
                        ),
                        novice=(
                            "Titanium is the top grade in the 80 PLUS scheme, which rates "
                            "how little electricity a power supply wastes. A pair of 1,800 "
                            "watt supplies suits four modestly equipped sleds. Four heavily "
                            "equipped sleds can ask for more than 1,800 watts between them. "
                            "When that happens the two supplies together still power the "
                            "box, but neither one could do it alone, so there is no longer "
                            "a spare. This is why Dell's guide warns, in capital letters, "
                            "that customers must work out the right supply size before "
                            "ordering, using its Enterprise Infrastructure Planning Tool "
                            "(EIPT)."
                        ),
                        expert=(
                            "Top 80 PLUS grade; an 1,800 W pair suits four modest sleds. "
                            "Above 1,800 W of draw the pair still powers the box but is no "
                            "longer redundant, hence Dell's capitalised instruction to size "
                            "with EIPT before ordering."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="psu-2800-3200",
                name="2,800 W Titanium or 3,200 W",
                summary=(
                    "The large supplies, for four dual-socket sleds at high "
                    "processor wattage."
                ),
                details=(
                    "Dell lists a 2,800 W Titanium supply (200 to 240 V AC, "
                    "or 240 V DC) and a 3,200 W supply for 277 V AC or "
                    "336 V DC, the latter sold only in North America by "
                    "Dell's note. Four C6620 sleds with two 350 W processors "
                    "each are the case these exist for. Dell's table gives "
                    "heat dissipation of up to 12,000 BTU per hour for the "
                    "3,200 W unit, calculated from the rating."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=(
            L(
                standard=(
                    "Four shared fans move air through all four sleds. The sleds "
                    "have none of their own for their processors."
                ),
                novice=(
                    "Four fans, shared by the whole box, push air through all four "
                    "sleds. The sleds have no fans of their own to cool their "
                    "processors."
                ),
                expert=(
                    "Four shared fans; no per-sled CPU fans."
                ),
            )
        ),
        limits="Four fans, not hot swappable; every sled, drive, supply and boot slot filled or blanked",
        region_ids=[*_FANS, "cm-board"],
        options=[
            CatalogOption(
                id="air",
                name="Air cooling",
                summary=(
                    "Shared fans and a heatsink and air shroud on each sled."
                ),
                details=(
                    L(
                        standard=(
                            "Dell's guide lists up to four fans, not hot swappable, and "
                            "shows 80 mm fan cages inside the chassis. Each sled carries "
                            "heatsinks and an air shroud and relies on the enclosure "
                            "for moving air. The rated range is 10 to 35 °C inlet, "
                            "with long tables of restrictions by processor wattage "
                            "and backplane. Shared fans are the one way a sled is "
                            "felt by its neighbours: the fans run for the hottest "
                            "sled (the twin's reading; Dell does not publish the "
                            "arbitration), and a reseller notes that a sled that "
                            "does not match the others drives the fans to full speed."
                        ),
                        novice=(
                            "Dell's guide lists up to four fans, which cannot be changed "
                            "while the box is running, in holders 80 millimetres across inside "
                            "the case. Each sled carries heatsinks, the metal fins that "
                            "draw heat off a chip, and a plastic cover that steers air over "
                            "them, called an air shroud. For the moving air itself each "
                            "sled depends on the box. The air coming in must be between 10 "
                            "and 35 °C, and Dell publishes long tables of extra limits that "
                            "depend on how powerful the processors are and which drive "
                            "board is fitted. The shared fans are the one way a sled can be "
                            "felt by the sleds next to it. The fans run to suit the hottest "
                            "sled. That is this twin's reading, because Dell does not "
                            "publish how the choice is made. A reseller also notes that a "
                            "sled which does not match the others drives the fans to full "
                            "speed."
                        ),
                        expert=(
                            "Up to four fans (not hot swappable) in 80 mm cages; each sled has "
                            "heatsinks and a shroud only. 10 to 35 °C inlet, with "
                            "restrictions by processor wattage and backplane. Fans follow "
                            "the hottest sled (twin's reading; arbitration unpublished); a "
                            "reseller notes a mismatched sled forces full speed."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="dlc",
                name="Direct liquid cooling (C6620)",
                summary=(
                    "Cold plates on both processors of each Intel sled, with "
                    "leak sensors; the fans stay for everything else."
                ),
                details=(
                    L(
                        standard=(
                            "DLC (direct liquid cooling) replaces the processor "
                            "heatsinks on a C6620 sled with cold plates fed by "
                            "rubber tubes that leave through the rear of the sled. "
                            "Dell's drawings label each plate with a leak sensor. It "
                            "is how the enclosure carries processors at the top of "
                            "the range, including Intel's Xeon Max. Liquid takes the "
                            "processor heat only: memory, drives and network cards "
                            "still need the shared fans. The trace in this twin is "
                            "air cooled. The IR7000 and PhysicsCDU apps in this repo "
                            "cover the loop such plates connect to."
                        ),
                        novice=(
                            "DLC stands for direct liquid cooling. On a C6620 sled it takes "
                            "away the metal fins on the processors and fits cold plates in "
                            "their place. A cold plate is a metal block with liquid flowing "
                            "through it. Rubber tubes bring the liquid in and carry it out "
                            "through the back of the sled. Dell's drawings show a leak "
                            "sensor on each plate. This is how the box manages the most "
                            "powerful processors in the range, including Intel's Xeon Max. "
                            "The liquid carries away only the processors' heat. The memory, "
                            "the drives and the network cards still need the shared fans. "
                            "The playback in this twin uses air cooling. Two other apps in "
                            "this repo, IR7000 and PhysicsCDU, cover the liquid loop that "
                            "such plates connect to."
                        ),
                        expert=(
                            "Cold plates replace the CPU heatsinks on a C6620 sled, tubed "
                            "out the rear, a leak sensor per plate. Enables top-of-range "
                            "processors including Xeon Max. Liquid takes CPU heat only; "
                            "memory, drives and NICs still need the shared fans. This trace "
                            "is air cooled; see IR7000 and PhysicsCDU for the loop."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sled",
        name="Sled type",
        blurb=(
            L(
                standard=(
                    "The server itself. From here down, everything in the catalog "
                    "is bought four times and shared by nobody."
                ),
                novice=(
                    "This is the server itself, the part called a sled. From this "
                    "point down the list, every item is bought four times, once for "
                    "each sled, and no sled shares it with another."
                ),
                expert=(
                    "The sled. Everything below is per sled, four times over, "
                    "unshared."
                ),
            )
        ),
        limits="Four sleds of one type per enclosure; AMD and Intel sleds are not mixed",
        region_ids=_CPU,
        options=[
            CatalogOption(
                id="c6615",
                name="C6615: one AMD EPYC 8004",
                summary=(
                    "Single-socket sled with up to 64 cores and six DDR5 "
                    "DIMMs; the sled the map draws."
                ),
                details=(
                    L(
                        standard=(
                            "The C6615 carries one AMD EPYC 8004 processor (the "
                            "family AMD code-named Siena, built for performance per "
                            "watt and not peak speed) with up to 64 cores, and six "
                            "DDR5 memory slots running at up to 4,800 MT/s. "
                            "StorageReview tested four sleds with the 64-core EPYC "
                            "8534P and 576 GB each (six 96 GB modules). One socket "
                            "and six memory channels keep a sled's draw low, which "
                            "is what lets four of them sit behind two supplies with "
                            "room to spare."
                        ),
                        novice=(
                            "The C6615 sled carries one AMD EPYC 8004 processor. AMD's "
                            "working name for this family was Siena, and it was designed to "
                            "do a lot of work for each watt of electricity, not to reach "
                            "the highest possible speed. It has up to 64 cores, the units "
                            "that do the computing. The sled has six slots for DDR5 memory "
                            "modules, running at up to 4,800 MT/s, a measure of how fast "
                            "memory moves data. The review site StorageReview tested four "
                            "sleds, each with the 64-core EPYC 8534P and 576 GB of memory "
                            "made up of six 96 GB modules. Having one processor and six "
                            "memory modules keeps each sled's electricity use low. That is "
                            "what lets four of them run behind two power supplies with room "
                            "to spare."
                        ),
                        expert=(
                            "One EPYC 8004 (Siena, performance per watt), up to 64 cores; "
                            "six DDR5 slots at up to 4,800 MT/s. StorageReview: four sleds, "
                            "EPYC 8534P, 576 GB each (6 x 96 GB). One socket, six channels: "
                            "low draw, so four fit behind two supplies with headroom."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="c6620",
                name="C6620: two Intel Xeon Scalable",
                summary=(
                    "Dual-socket sled with sixteen DDR5 DIMMs, air or liquid "
                    "cooled."
                ),
                details=(
                    L(
                        standard=(
                            "The C6620 carries two 4th or 5th generation Intel Xeon "
                            "Scalable processors, up to 64 cores each and up to "
                            "350 W each by Dell's guide, with eight DDR5 slots per "
                            "processor at up to 5,600 MT/s. It also accepts Intel's "
                            "Xeon Max, the variant with high-bandwidth memory inside "
                            "the processor package. Four such sleds are eight "
                            "sockets in 2U, and the supply and cooling choices above "
                            "become real constraints."
                        ),
                        novice=(
                            "The C6620 sled carries two Intel Xeon Scalable processors of "
                            "the 4th or 5th generation. By Dell's guide each can have up to "
                            "64 cores and can use up to 350 watts. Each processor has eight "
                            "slots for DDR5 memory modules, running at up to 5,600 MT/s, a "
                            "measure of how fast memory moves data. The sled also accepts "
                            "Intel's Xeon Max, a version that has very fast memory built "
                            "into the processor's own package. Four of these sleds put "
                            "eight processors into a box two rack units tall. At that point "
                            "the choices of power supply and cooling described above stop "
                            "being details and become real limits."
                        ),
                        expert=(
                            "Two 4th or 5th generation Xeon Scalable, up to 64 cores and "
                            "350 W each; eight DDR5 slots per socket at up to 5,600 MT/s. "
                            "Accepts Xeon Max (in-package HBM). Eight sockets in 2U make "
                            "the PSU and cooling choices binding."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            standard=(
                "DDR5 registered DIMMs, per sled. No sled can lend memory to another."
            ),
            novice=(
                "Memory modules of the DDR5 generation, in the buffered kind "
                "that servers use (registered DIMMs). Each sled has its own, "
                "and no sled can lend memory to another."
            ),
            expert=(
                "DDR5 RDIMMs, per sled, unshared."
            ),
        ),
        limits="6 slots per C6615; 16 per C6620, one DIMM per channel",
        region_ids=_CPU,
        options=[
            CatalogOption(
                id="ddr5-c6615",
                name="Six DDR5 RDIMMs (C6615)",
                summary="One DIMM per memory channel, up to 4,800 MT/s.",
                details=(
                    "The EPYC 8004 has six memory channels, and the C6615 "
                    "gives each one slot. StorageReview lists a 576 GB "
                    "maximum, six 96 GB RDIMMs (registered DIMMs, the "
                    "buffered memory modules servers use). Empty slots take "
                    "blanks, which Dell's guide requires so that shared "
                    "airflow goes over the modules that are there."
                ),
            ),
            CatalogOption(
                id="ddr5-c6620",
                name="Sixteen DDR5 RDIMMs (C6620)",
                summary="Eight channels per socket, up to 5,600 MT/s.",
                details=(
                    "Dell's guide lists 5,600 MT/s RDIMMs up to 128 GB and "
                    "4,800 MT/s RDIMMs up to 256 GB. The largest modules "
                    "are excluded from the hot-aisle (ASHRAE A3/A4) "
                    "configurations in Dell's thermal tables."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives and controllers",
        blurb=(
            L(
                standard=(
                    "Each sled's boot drives ride on the sled; its data drives sit "
                    "in the front bays cabled to it."
                ),
                novice=(
                    "Each sled has two sets of drives. The ones it starts up from "
                    "are fitted on the sled itself. The ones that hold its data sit "
                    "in the bays at the front of the box that are wired to that "
                    "sled."
                ),
                expert=(
                    "Boot on the sled; data in the sled's own cabled front bays."
                ),
            )
        ),
        limits="Bays are split evenly between sleds and are not reassignable",
        region_ids=[*_DRIVES, *_CPU],
        options=[
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1 boot module",
                summary=(
                    "Two mirrored M.2 NVMe sticks on the sled, for the "
                    "operating system."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "BOSS stands for Boot Optimized Storage Solution: "
                                + term("BOSS", "a small card with two M.2 drives in a hardware mirror (RAID 1)")
                                + ". It keeps the operating system off the front bays and on the "
                                "sled, so a sled that is moved to another enclosure takes its "
                                "boot volume with it."
                            )
                        ),
                        novice=(
                            "BOSS stands for Boot Optimized Storage Solution. It is a small "
                            "card holding two M.2 drives, which are solid-state drives the "
                            "shape of a stick of gum. The card keeps the two drives as "
                            "identical copies of each other, an arrangement called a mirror "
                            "or RAID 1, so that one can fail without harm. The card holds "
                            "the operating system, the software the server starts up into. "
                            "That keeps the operating system on the sled itself and off the "
                            "bays at the front. So a sled that is moved to another box "
                            "takes its start-up drive along with it."
                        ),
                        expert=(
                            "Two M.2 drives in a hardware RAID 1 on the sled. Keeps the OS "
                            "off the front bays, so a relocated sled carries its boot "
                            "volume."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="front-nvme",
                name="Front NVMe bays, direct",
                summary="NVMe drives cabled to the sled with no RAID card between.",
                details=(
                    L(
                        standard=(
                            "NVMe drives connect over PCIe from the sled through "
                            "the backplane. StorageReview describes the drives as "
                            "cabled directly to each node and split evenly. Software "
                            "on the sled, or Dell's S160 software RAID, handles "
                            "protection. If a sled is pulled its bays go dark; the "
                            "drives are intact but no neighbour can reach them. "
                            "This is the opposite of a PowerFlex or VxRail node, "
                            "whose drives are part of a pool."
                        ),
                        novice=(
                            "NVMe drives are fast solid-state drives. They connect to the "
                            "sled over PCIe, the same kind of link that expansion cards "
                            "use, by way of the drive board at the front. StorageReview "
                            "describes the drives as wired directly to each sled and "
                            "divided equally. No separate card stands between the sled and "
                            "its drives to protect the data. Software on the sled, or "
                            "Dell's own S160 software RAID, does that job. If a sled is "
                            "pulled out, its bays go dark. The drives themselves are "
                            "unharmed, but no neighbouring sled can reach them. This is the "
                            "opposite of a PowerFlex or VxRail server, where the drives "
                            "belong to a shared pool."
                        ),
                        expert=(
                            "NVMe over PCIe through the backplane, cabled directly per sled "
                            "and split evenly (StorageReview). Protection by host software "
                            "or S160 software RAID. Pull the sled and its bays go dark, "
                            "drives intact but unreachable; the opposite of a pooled "
                            "PowerFlex or VxRail node."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="perc",
                name="PERC or HBA for SAS/SATA bays",
                summary="A RAID controller or pass-through adapter, one per sled.",
                details=(
                    "PERC is the PowerEdge RAID Controller family. "
                    "StorageReview lists the H755N and H355 RAID "
                    "controllers and the HBA355i pass-through adapter for "
                    "the C6615. Each sled that wants one carries its own; "
                    "there is no enclosure-level RAID."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking",
        blurb=(
            L(
                standard=(
                    "Every sled has its own ports and its own cables. The enclosure "
                    "contains no switch and no shared uplink."
                ),
                novice=(
                    "Every sled has its own network sockets and its own cables. The "
                    "box has no network switch inside it, and no outgoing "
                    "connection that the sleds share."
                ),
                expert=(
                    "Per-sled ports and cabling; no enclosure switch, no shared "
                    "uplink."
                ),
            )
        ),
        limits="Per sled: one OCP 3.0 slot and up to two low-profile PCIe slots",
        region_ids=_NIC,
        options=[
            CatalogOption(
                id="ocp3",
                name="OCP 3.0 network card",
                summary=(
                    "The sled's main network adapter, in the Open Compute "
                    "Project's standard card slot."
                ),
                details=(
                    L(
                        standard=(
                            "OCP 3.0 is a standard small card shape for network "
                            "adapters that slides in from the rear. Dell's guide "
                            "lists 25 GbE cards among others, and StorageReview's "
                            "sleds each carried a four-port 25 GbE card. Sixteen "
                            "ports for four sleds means sixteen cables to the "
                            "top-of-rack switch: the price of independence is paid "
                            "in cabling."
                        ),
                        novice=(
                            "OCP 3.0 is a standard shape for a small network card, set by "
                            "the Open Compute Project, an industry group. The card slides "
                            "into the sled from the back. Dell's guide lists cards that run "
                            "at 25 gigabits per second, among others, and each sled in "
                            "StorageReview's test carried a card with four such ports. That "
                            "makes sixteen ports for four sleds, and so sixteen cables "
                            "running to the network switch at the top of the rack. Keeping "
                            "the sleds independent has a price, and the price is paid in "
                            "cables."
                        ),
                        expert=(
                            "Rear-insertable standard NIC form factor. Dell lists 25 GbE "
                            "cards among others; StorageReview's sleds each had a four-port "
                            "25 GbE card. Sixteen ports, sixteen cables to the top-of-rack "
                            "switch: independence is paid in cabling."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="pcie-riser",
                name="PCIe Gen5 riser slots",
                summary="Up to two low-profile x16 slots for faster or different networks.",
                details=(
                    "Each sled has up to two low-profile PCIe Gen5 x16 "
                    "slots on risers. High-performance computing sites fit "
                    "InfiniBand or 100 GbE and faster adapters here. If the "
                    "four sleds are clustered, this is where the cluster's "
                    "network lives, and it runs through the rack's switch, "
                    "not through the enclosure."
                ),
            ),
            CatalogOption(
                id="lom",
                name="Embedded 1 GbE port",
                summary="One onboard port per sled, which can also carry iDRAC traffic.",
                details=(
                    L(
                        standard=(
                            (
                                "Each sled has one embedded 1 GbE port. Dell's shared LOM (LAN "
                                "on motherboard) feature "
                                + term("shared LOM", "lets the iDRAC use this port in place of its dedicated one")
                                + ", at the cost of mixing management and host traffic on one "
                                "cable. Note what 'shared' means there: shared between a sled "
                                "and its own iDRAC, never between sleds."
                            )
                        ),
                        novice=(
                            "Each sled has one network port built onto its main board, "
                            "running at 1 gigabit per second. Such a port is called a LOM, "
                            "for LAN on motherboard. Dell has a feature called shared LOM "
                            "that lets the iDRAC, the sled's small management computer, use "
                            "this port in place of its own dedicated one. The cost is that "
                            "management traffic and the server's ordinary traffic then "
                            "travel on the same cable. Notice what the word shared means in "
                            "that name. The port is shared between one sled and that sled's "
                            "own iDRAC. It is never shared between sleds."
                        ),
                        expert=(
                            "One embedded 1 GbE port per sled. Shared LOM lets the iDRAC "
                            "use it in place of its dedicated port, mixing management and "
                            "host traffic. Shared with the sled's own iDRAC, never between "
                            "sleds."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=(
            L(
                standard=(
                    "One iDRAC9 per sled. There is no chassis console, so four "
                    "sleds are managed as four servers."
                ),
                novice=(
                    "Each sled has its own iDRAC9, a small always-on computer for "
                    "watching and controlling that one server from a distance. The "
                    "box has no control panel of its own. So four sleds are looked "
                    "after as four separate servers."
                ),
                expert=(
                    "One iDRAC9 per sled; no chassis console."
                ),
            )
        ),
        limits="Four controllers, four addresses, four logs",
        region_ids=[*_IDRAC, "cm-board"],
        options=[
            CatalogOption(
                id="idrac9",
                name="iDRAC9, one per sled",
                summary=(
                    "Each sled's own baseboard management controller, with "
                    "its own rear port."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "The iDRAC9 gives each sled remote power control, a remote "
                                "console, sensor readings, firmware updates and an event log, "
                                "over a web page, a command line, or the Redfish API (an "
                                "industry-standard management interface). Dell's guide lists "
                                "iDRAC Direct, "
                                + term("iDRAC Direct", "a USB port for a laptop at the rack")
                                + ", on each sled. StorageReview notes the chassis has no "
                                "dedicated management of its own. The DellIDRAC twin in this "
                                "repo follows one controller's bring-up."
                            )
                        ),
                        novice=(
                            "The iDRAC9 lets an administrator look after one sled without "
                            "standing in front of it. Through it they can switch the sled "
                            "on and off, see its screen and type on its keyboard remotely, "
                            "read its temperature and other sensors, update its built-in "
                            "software (firmware), and read its record of events. They can "
                            "reach it through a web page, by typed commands, or through "
                            "Redfish, an industry-standard way for programs to manage "
                            "servers. Dell's guide also lists iDRAC Direct on each sled, a "
                            "USB port that a technician standing at the rack can plug a "
                            "laptop into. StorageReview notes that the box has no "
                            "management of its own. Another twin in this repo, DellIDRAC, "
                            "follows one of these controllers as it starts up."
                        ),
                        expert=(
                            "Per sled: remote power, console, sensors, firmware update and "
                            "event log over web UI, CLI or Redfish; iDRAC Direct USB at the "
                            "rack. No chassis-level management (StorageReview). See the "
                            "DellIDRAC twin for the controller's bring-up."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="openmanage",
                name="OpenManage Enterprise",
                summary=(
                    "Dell's fleet console, which groups the four iDRACs "
                    "back into one view."
                ),
                details=(
                    L(
                        standard=(
                            "Because the enclosure offers no single point of "
                            "management, fleet software provides one. OpenManage "
                            "Enterprise discovers each iDRAC and applies firmware "
                            "baselines and configuration templates across them. "
                            "The grouping is a convenience in software: the four "
                            "controllers remain independent, and a sled moved to "
                            "another enclosure is the same server it was."
                        ),
                        novice=(
                            "The box gives an administrator no single place from which to "
                            "manage all four sleds. So software for managing many servers "
                            "at once provides one. OpenManage Enterprise finds each sled's "
                            "iDRAC on the network. It can then bring all of them to the "
                            "same versions of built-in software (firmware baselines) and "
                            "apply the same saved settings (configuration templates). This "
                            "grouping is only a convenience inside that software. The four "
                            "management controllers remain independent of each other. A "
                            "sled that is moved to a different box is still the same server "
                            "it was before."
                        ),
                        expert=(
                            "With no chassis management point, fleet software supplies one: "
                            "OpenManage Enterprise discovers each iDRAC and applies "
                            "firmware baselines and configuration templates. A software "
                            "grouping only; the controllers stay independent and a moved "
                            "sled is the same server."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="What makes four sleds a system",
        blurb=(
            L(
                standard=(
                    "Nothing in the enclosure. If the sleds are to cooperate, "
                    "software on them does it over the rack's network."
                ),
                novice=(
                    "Nothing in the box makes the four sleds into one system. If "
                    "they are going to work together, software running on the sleds "
                    "has to arrange it, and it does so over the rack's ordinary "
                    "network."
                ),
                expert=(
                    "Nothing in the enclosure does; any cooperation is software "
                    "over the rack network."
                ),
            )
        ),
        limits="The enclosure neither helps nor hinders",
        region_ids=[],
        options=[
            CatalogOption(
                id="standalone",
                name="Four standalone servers",
                summary="Four operating systems, four owners, one box.",
                details=(
                    L(
                        standard=(
                            "The plainest use, and the one the trace shows. Each "
                            "sled is a separate server that happens to share a "
                            "case. A hosting provider can rent the four to four "
                            "customers, because no customer's sled can see "
                            "another's drives, memory or management controller. "
                            "What they share, power and air, carries no data."
                        ),
                        novice=(
                            "This is the simplest way to use the box, and it is the one the "
                            "playback shows. Each sled is a separate server that happens to "
                            "live in the same case as three others. A hosting company can "
                            "rent the four sleds to four different customers. That works "
                            "because no customer's sled can see another's drives, memory or "
                            "management controller. The things they do share are electrical "
                            "power and moving air, and neither of those carries any data."
                        ),
                        expert=(
                            "The trace's case: four separate servers in one chassis. "
                            "Rentable to four tenants, since no sled sees another's drives, "
                            "memory or BMC; shared power and air carry no data."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="hpc-cluster",
                name="A compute cluster (HPC)",
                summary=(
                    "A scheduler treats every sled as a node; the enclosure "
                    "is only where the nodes live."
                ),
                details=(
                    L(
                        standard=(
                            "High-performance computing (HPC) is the workload Dell "
                            "names first for this platform. A job scheduler hands "
                            "work to sleds, and the sleds talk over InfiniBand or "
                            "Ethernet adapters in their own slots. A sled that "
                            "fails takes its running jobs with it, and the "
                            "scheduler reruns them elsewhere. The enclosure's "
                            "isolation is what makes that failure small."
                        ),
                        novice=(
                            "High-performance computing, or HPC, means running very large "
                            "calculations across many servers at once. It is the first use "
                            "Dell names for this product. Software called a job scheduler "
                            "hands pieces of work to the sleds. The sleds talk to each "
                            "other through fast network cards, InfiniBand or Ethernet, "
                            "fitted in their own slots. When a sled fails, the jobs running "
                            "on it are lost, and the scheduler runs them again somewhere "
                            "else. The way the box keeps its sleds apart is what keeps that "
                            "failure small."
                        ),
                        expert=(
                            "Dell's first-named workload. A scheduler dispatches to sleds, "
                            "which communicate over their own InfiniBand or Ethernet "
                            "adapters. A failed sled loses its jobs and the scheduler "
                            "reruns them; enclosure isolation keeps the failure small."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="scale-out-software",
                name="Scale-out or hyperconverged software",
                summary=(
                    "Software such as a distributed store pools the sleds' "
                    "drives over the network."
                ),
                details=(
                    L(
                        standard=(
                            "Software-defined storage or a hyperconverged stack can "
                            "run on four sleds and pool their drives. The pooling "
                            "then happens in software, over each sled's network "
                            "ports. One caution follows from the anatomy: four "
                            "sleds in one enclosure share two power supplies, so "
                            "software that spreads copies across nodes should treat "
                            "the enclosure as one failure domain for power. The "
                            "PowerFlex twin's fault sets are the mechanism for "
                            "saying so."
                        ),
                        novice=(
                            "Two kinds of software can run across four sleds and gather "
                            "their drives into one shared pool. One is software-defined "
                            "storage. The other is a hyperconverged stack, which combines "
                            "storage and computing on the same servers. Either way the "
                            "pooling happens in the software, over each sled's own network "
                            "ports, and not in the box. The way the box is built calls for "
                            "one caution. The four sleds in a box depend on the same two "
                            "power supplies. So software that spreads copies of data across "
                            "servers should treat a whole box as one group that could lose "
                            "power together, called a failure domain. The PowerFlex twin "
                            "shows the feature used to say so, which it calls fault sets."
                        ),
                        expert=(
                            "SDS or HCI can pool the four sleds' drives, in software, over "
                            "the sleds' own ports. Caveat from the anatomy: one enclosure "
                            "shares two PSUs, so replica placement should treat it as one "
                            "power failure domain. PowerFlex fault sets are the mechanism."
                        ),
                    )
                ),
            ),
        ],
    ),
]
