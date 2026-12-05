"""Catalog for the PowerRack twin: backend data. Categories map to regions
of the site drawing via ``region_ids`` (checked in tests/test_catalog.py).
Dell's figures are labelled as Dell's; where Dell has published nothing the
entry says so."""

from __future__ import annotations

from twinkit.glossary import term

from .anatomy import LIQUID_RACKS, RACKS, device_ids, rack_regions
from .leveling import L
from .models import CatalogCategory, CatalogOption


def _named(prefix: str) -> list[str]:
    return [rid for rack in RACKS for rid in rack_regions(rack) if rid.startswith(prefix)]


_COMPUTE = device_ids("compute")
_SWITCHES = device_ids("network")
_STORAGE = device_ids("storage")

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="rack-kind",
        name="Which PowerRack",
        blurb=L(
            standard=(
                "Three racks under one name, each a finished unit: compute, "
                "networking, Exascale storage."
            ),
            novice=(
                "PowerRack is one name for three different racks. One "
                "holds servers that do the computing, one holds network "
                "switches, and one holds storage, sold as Exascale "
                "storage. Each arrives as a finished unit."
            ),
            expert=(
                "Three finished racks under one name: compute, networking, "
                "Exascale storage."
            ),
        ),
        limits="Announced May 18, 2026; availability staggered through 2026 (Dell, via DCD)",
        region_ids=_COMPUTE + _SWITCHES + _STORAGE,
        options=[
            CatalogOption(
                id="pr-compute",
                name="PowerRack for compute",
                summary="Direct liquid-cooled GPU systems, pre-validated at the factory; available at announcement per DCD.",
                details=L(
                    standard=(
                        "Dell's blog describes PowerRack for compute as "
                        "built for GPU density across more than one GPU "
                        "generation, with direct liquid cooling ("
                        + term(
                            "direct liquid cooling",
                            "coolant pumped through cold plates on the "
                            "chips",
                        )
                        + "), pre-validated at the factory and managed by "
                        "the Integrated Rack Controller. DCD reported it "
                        "available at the May 2026 announcement. Dell does "
                        "not name the server models or a tray count in "
                        "that blog. The XE9712 and XE8812 twins in this "
                        "repo are racks of this kind seen from the inside; "
                        "this twin is about how such a rack arrives."
                    ),
                    novice=(
                        "The rack of servers. Dell's blog describes it as "
                        "built to hold many GPUs, the chips that do "
                        "artificial intelligence work, and to stay useful "
                        "across more than one generation of them. It uses "
                        "direct liquid cooling, which means liquid is "
                        "pumped through metal blocks pressed onto the "
                        "chips. It is checked at the factory before "
                        "delivery and looked after by the rack's own "
                        "controller. The news site DCD reported that it "
                        "was available when it was announced in May 2026. "
                        "The blog does not say which server models go in "
                        "it or how many. The XE9712 and XE8812 twins in "
                        "this repo show racks of this kind from the "
                        "inside. This twin is about how such a rack gets "
                        "to you."
                    ),
                    expert=(
                        "Per Dell's blog: built for GPU density across "
                        "more than one generation, direct liquid cooled, "
                        "factory pre-validated, managed by the IRC. DCD "
                        "reported it available at the May 2026 "
                        "announcement. Server models and tray count are "
                        "not named. The XE9712 and XE8812 twins are such "
                        "racks from the inside."
                    ),
                ),
            ),
            CatalogOption(
                id="pr-networking",
                name="PowerRack for networking",
                summary="Eight PowerSwitch SN6600 switches and more than 800 Tb/s in one rack (Dell); September 2026 per DCD.",
                details=L(
                    standard=(
                        "A rack of fabric: eight PowerSwitch SN6600 "
                        "switches (DCD gives the model as SN6600-L-D; "
                        "ITPro prints 'SN6600 LG'), more than 800 Tb/s of "
                        "switching by Dell's figure, aimed at east-west "
                        "traffic, "
                        + term(
                            "east-west traffic",
                            "the traffic between servers inside a cluster",
                        )
                        + ". Dell's blog calls it turnkey and "
                        "factory-integrated, with networking, power, "
                        "cabling and cooling engineered together. Dell "
                        "said it would be available in September 2026; "
                        "this twin has not confirmed that it shipped."
                    ),
                    novice=(
                        "A rack filled with network switches, the machines "
                        "that pass data between servers. It holds eight "
                        "switches of Dell's PowerSwitch SN6600 model. "
                        "Sources print the exact model name differently: "
                        "DCD gives SN6600-L-D and ITPro prints 'SN6600 "
                        "LG'. By Dell's figure the rack can switch more "
                        "than 800 terabits of data a second. It is aimed "
                        "at east-west traffic, which means data going "
                        "between the servers inside one group, not out to "
                        "the wider world. Dell's blog calls it ready to "
                        "use and built at the factory, with the network, "
                        "power, cabling and cooling designed together. "
                        "Dell said it would be available in September "
                        "2026. This twin has not confirmed that it has "
                        "shipped."
                    ),
                    expert=(
                        "Eight PowerSwitch SN6600 (DCD: SN6600-L-D; ITPro: "
                        "'SN6600 LG'), more than 800 Tb/s by Dell's "
                        "figure, for east-west traffic. Turnkey and "
                        "factory-integrated per Dell's blog. Availability "
                        "stated for September 2026; shipment unconfirmed "
                        "here."
                    ),
                ),
            ),
            CatalogOption(
                id="pr-storage",
                name="PowerRack for Exascale storage",
                summary="Software-defined storage for 10+ PB environments; second half of 2026 per DCD.",
                details=L(
                    standard=(
                        "Dell positions it for environments of 10 PB and more "
                        "and describes a software-defined '4-in-1' "
                        "architecture: file (PowerScale and the Lightning file "
                        "system), object (ObjectScale) and block (PowerFlex) "
                        "personalities on one hardware platform, with block "
                        "expected in the first half of 2027. Dell quotes up to "
                        "6 TB/s per rack for Lightning from its own internal "
                        "analysis. Dell said the rack would be available in "
                        "the second half of 2026. The DellExascale twin "
                        "follows a read through it."
                    ),
                    novice=(
                        "The rack that stores data. Dell aims it at "
                        "organisations with 10 petabytes of data or more. "
                        "Dell describes the design as '4-in-1', meaning "
                        "the same hardware can be set up by software to "
                        "offer storage in different forms. File storage "
                        "comes through two products, PowerScale and a file "
                        "system called Lightning. Object storage comes "
                        "through ObjectScale. Block storage comes through "
                        "PowerFlex, and Dell expects that one in the first "
                        "half of 2027. Dell quotes a speed of up to 6 "
                        "terabytes a second for one rack running "
                        "Lightning, a number from Dell's own internal "
                        "analysis. Dell said the rack would be available "
                        "in the second half of 2026. The DellExascale twin "
                        "in this repo follows one read of a file through "
                        "this kind of storage."
                    ),
                    expert=(
                        "Positioned for 10 PB and up. A software-defined "
                        "'4-in-1' architecture: file (PowerScale, "
                        "Lightning), object (ObjectScale) and block "
                        "(PowerFlex, expected 1H 2027) on one platform. Up "
                        "to 6 TB/s per rack for Lightning, from Dell's "
                        "internal analysis. Availability stated for 2H "
                        "2026. See the DellExascale twin."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compute-payload",
        name="Compute payload",
        blurb=L(
            standard="What fills a compute rack: liquid-cooled GPU systems, whichever generation was ordered.",
            novice=(
                "What goes inside the rack of servers: liquid-cooled "
                "systems full of GPUs, the chips used for artificial "
                "intelligence work, of whichever generation the buyer "
                "ordered."
            ),
            expert=(
                "The compute rack's contents: liquid-cooled GPU systems of "
                "the ordered generation."
            ),
        ),
        limits="Server models and trays per rack not published for PowerRack",
        region_ids=_COMPUTE,
        options=[
            CatalogOption(
                id="payload-rack-scale",
                name="Rack-scale GPU trays",
                summary="Trays of GPUs joined by an in-rack NVLink fabric, the NVL72 class.",
                details=L(
                    standard=(
                        "Dell says the PowerCool CDU C7000 announced alongside "
                        "PowerRack is built for NVIDIA Vera Rubin NVL72 and "
                        "beyond, which places this class of system in the "
                        "compute rack. In such a rack the in-rack cabling "
                        "includes the NVLink copper between trays and switch "
                        "trays, thousands of links that are trained at "
                        "bring-up (the XE9712 twin's longest stage). That is "
                        "the strongest case for building at a factory."
                    ),
                    novice=(
                        "Dell says the PowerCool CDU C7000 cooling unit, "
                        "announced at the same time as PowerRack, is built "
                        "for NVIDIA's Vera Rubin NVL72 systems and later "
                        "ones. That tells us this kind of system goes in "
                        "the compute rack. In a system like that, the "
                        "whole rack works as one machine. The wiring "
                        "inside the rack includes copper links, called "
                        "NVLink, that connect the trays of GPUs to trays "
                        "of switches. There are thousands of these links, "
                        "and each has to be tuned when the rack is started "
                        "up. In the XE9712 twin in this repo that is the "
                        "longest step. It is the strongest reason to build "
                        "the rack at a factory."
                    ),
                    expert=(
                        "Dell says the PowerCool CDU C7000 is built for "
                        "NVIDIA Vera Rubin NVL72 and beyond, which places "
                        "that class here. In-rack cabling then includes "
                        "the NVLink copper between compute and switch "
                        "trays: thousands of links trained at bring-up, "
                        "the XE9712 twin's longest stage and the strongest "
                        "case for factory build."
                    ),
                ),
            ),
            CatalogOption(
                id="payload-hgx",
                name="HGX-class GPU servers",
                summary="Self-contained 8-GPU servers stacked in the rack.",
                details=L(
                    standard=(
                        "Dell names NVIDIA Rubin HGX NVL8 among the systems "
                        "the CDU C7000 supports. Eight-GPU servers keep their "
                        "GPU fabric inside the chassis (the XE9680 twin's "
                        "lesson), so the in-rack cabling is power, coolant, "
                        "management and one network link per GPU. Fewer "
                        "cables than the rack-scale case, still thousands in "
                        "a row of racks."
                    ),
                    novice=(
                        "Dell also names NVIDIA's Rubin HGX NVL8 among the "
                        "systems the C7000 cooling unit supports. These "
                        "are servers with eight GPUs each. In a server "
                        "like this, the fast links between the GPUs stay "
                        "inside the server's own case, which is the lesson "
                        "of the XE9680 twin in this repo. So the wiring "
                        "inside the rack is only power, cooling liquid, "
                        "management and one network cable for each GPU. "
                        "That is fewer cables than a rack that works as "
                        "one machine. Across a row of racks it still comes "
                        "to thousands."
                    ),
                    expert=(
                        "Dell names NVIDIA Rubin HGX NVL8 among the "
                        "C7000's supported systems. Eight-GPU servers keep "
                        "the GPU fabric in-chassis (the XE9680 twin's "
                        "lesson), so in-rack cabling is power, coolant, "
                        "management and one network link per GPU: fewer "
                        "than rack-scale, still thousands per row."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="switching",
        name="Switching",
        blurb=L(
            standard="The networking rack's payload: eight switches, cabled to the rack's patch field at the factory.",
            novice=(
                "What goes inside the networking rack: eight network "
                "switches. Each one is connected at the factory to the "
                "rack's panel of sockets, where outside cables plug in."
            ),
            expert=(
                "The networking rack's payload: eight switches, "
                "factory-cabled to the patch field."
            ),
        ),
        limits="8 per rack (Dell, via DCD); 8 x 102.4 = 819.2 Tb/s in the twin's arithmetic",
        region_ids=_SWITCHES,
        options=[
            CatalogOption(
                id="sn6600",
                name="Dell PowerSwitch SN6600",
                summary="The Ethernet switch PowerRack for networking is built from.",
                details=L(
                    standard=(
                        "Dell's count is eight per rack and its capacity "
                        "figure is more than 800 Tb/s for the rack. The twin "
                        "multiplies eight by 102.4 Tb/s, a figure a reseller "
                        "listing gives for the SN6600-LD on NVIDIA's "
                        "Spectrum-6 switch chip; Dell's spec sheet could not "
                        "be opened to confirm it. The DellPowerSwitchSN6600 "
                        "twin covers the switch itself, and the "
                        "DellPowerSwitchSN6000 twin covers what a fabric of "
                        "such switches must prove: no packet lost under "
                        "congestion."
                    ),
                    novice=(
                        "Dell says there are eight switches in the rack "
                        "and that together they can switch more than 800 "
                        "terabits a second. This twin gets its own number "
                        "by multiplying eight by 102.4 terabits a second. "
                        "That figure for one switch comes from a "
                        "reseller's listing for the SN6600-LD, which is "
                        "built on a switch chip from NVIDIA called "
                        "Spectrum-6. Dell's own specification sheet could "
                        "not be opened to check it. Two other twins in "
                        "this repo go further. DellPowerSwitchSN6600 "
                        "covers the switch itself. DellPowerSwitchSN6000 "
                        "covers what a network of such switches has to "
                        "prove, which is that no data is lost when traffic "
                        "piles up."
                    ),
                    expert=(
                        "Dell: eight per rack, more than 800 Tb/s. The "
                        "twin multiplies eight by 102.4 Tb/s, a "
                        "reseller-listing figure for the SN6600-LD on "
                        "NVIDIA Spectrum-6; Dell's spec sheet could not be "
                        "opened to confirm. See DellPowerSwitchSN6600 for "
                        "the switch and DellPowerSwitchSN6000 for lossless "
                        "behaviour under congestion."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage-personality",
        name="Storage personalities",
        blurb=L(
            standard="One storage rack, several ways to present its capacity.",
            novice=(
                "There is one storage rack, and it can offer the space on "
                "its drives to other computers in several different forms."
            ),
            expert=(
                "One rack, several storage presentations."
            ),
        ),
        limits="Block expected 1H 2027 (Dell); nodes per rack not published",
        region_ids=_STORAGE,
        options=[
            CatalogOption(
                id="st-file",
                name="File: PowerScale and Lightning",
                summary="Scale-out file, and a parallel file system for the fastest reads.",
                details=L(
                    standard=(
                        "PowerScale is Dell's scale-out NAS (one namespace "
                        "across every node; the DellPowerScale twin). "
                        "Lightning is the parallel file system: a client asks "
                        "a metadata server once where a file's stripes live, "
                        "then reads from every data server at once (the "
                        "DellExascale twin). Dell's up to 6 TB/s per rack is "
                        "for Lightning."
                    ),
                    novice=(
                        "File storage keeps data as named files in "
                        "folders. The rack offers two kinds. PowerScale is "
                        "Dell's storage for sharing files over a network. "
                        "However many machines are in it, users see one "
                        "single set of folders. The DellPowerScale twin in "
                        "this repo covers it. Lightning is a parallel file "
                        "system, which is built for speed. A computer asks "
                        "one server, once, where the pieces of a file are "
                        "kept, and then reads all the pieces from many "
                        "servers at the same time. The DellExascale twin "
                        "covers that. Dell's figure of up to 6 terabytes a "
                        "second for one rack is for Lightning."
                    ),
                    expert=(
                        "PowerScale is scale-out NAS with one namespace "
                        "(the DellPowerScale twin). Lightning is the "
                        "parallel file system: one metadata lookup, then "
                        "striped reads from every data server at once (the "
                        "DellExascale twin). Dell's up to 6 TB/s per rack "
                        "is Lightning's."
                    ),
                ),
            ),
            CatalogOption(
                id="st-object",
                name="Object: ObjectScale",
                summary="S3-compatible object storage on the same hardware.",
                details=(
                    "Object storage keeps data as whole objects addressed "
                    "by key, the form most AI data pipelines and "
                    "checkpoints use. Dell lists ObjectScale as one of the "
                    "rack's personalities."
                ),
            ),
            CatalogOption(
                id="st-block",
                name="Block: PowerFlex",
                summary="Software-defined block storage; Dell expects it in the first half of 2027.",
                details=L(
                    standard=(
                        "Block storage presents raw volumes to servers. Dell's "
                        "blog footnotes block availability as expected in the "
                        "first half of calendar 2027, so a storage rack bought "
                        "in 2026 is file and object first. The DellPowerFlex "
                        "twin is the block architecture on its own."
                    ),
                    novice=(
                        "Block storage gives a server what looks like a "
                        "plain, empty disk, and leaves the server to "
                        "organise it. A note in Dell's blog says block "
                        "storage on this rack is expected in the first "
                        "half of 2027. So a storage rack bought in 2026 "
                        "offers file and object storage first. The "
                        "DellPowerFlex twin in this repo shows the block "
                        "design on its own."
                    ),
                    expert=(
                        "Block presents raw volumes. Dell's blog footnotes "
                        "block as expected in 1H calendar 2027, so a 2026 "
                        "rack is file and object first. See the "
                        "DellPowerFlex twin."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-controller",
        name="Rack management",
        blurb=L(
            standard="What makes a rack answer as one system, at the factory and on site.",
            novice=(
                "The part that lets a whole rack be treated as a single "
                "system, both when it is tested at the factory and after "
                "it is installed."
            ),
            expert=(
                "What makes the rack one system, in the factory and on "
                "site."
            ),
        ),
        limits="One Integrated Rack Controller per rack",
        region_ids=_named("irc-"),
        options=[
            CatalogOption(
                id="irc",
                name="Dell Integrated Rack Controller",
                summary="The per-rack controller; a new release in May 2026 adds remote device connectivity and rack-wide orchestration (Dell).",
                details=L(
                    standard=(
                        "The Integrated Rack Controller (IRC) sits above the "
                        "devices' own management controllers (iDRAC on "
                        "servers; the DellIDRAC twin) and the rack's power "
                        "and coolant plant. Dell says it manages all rack "
                        "components so the rack behaves as a single system, "
                        "with remote orchestration and unified visibility. "
                        "The PhysicsCDU twin models it as the policy plane "
                        "that caps load when cooling runs short. In this "
                        "twin it holds the factory test record a rack is "
                        "rechecked against on site, which is the twin's "
                        "reading of its role, not a published procedure."
                    ),
                    novice=(
                        "The Integrated Rack Controller, or IRC, sits "
                        "above everything else in the rack. Below it are "
                        "the small management computers built into each "
                        "device, which on Dell servers are called iDRAC "
                        "and have their own twin in this repo, and the "
                        "rack's power and cooling equipment. Dell says the "
                        "IRC manages every part of the rack so that the "
                        "rack behaves as a single system, and that it lets "
                        "staff run and see the whole rack from one place. "
                        "The PhysicsCDU twin shows it deciding to limit "
                        "how hard the rack works when cooling runs short. "
                        "In this twin it has another job. It keeps the "
                        "record of the factory test, and the rack is "
                        "checked against that record when it arrives. That "
                        "is how this twin reads its role. Dell has not "
                        "published it as a procedure."
                    ),
                    expert=(
                        "The IRC sits above the device BMCs (iDRAC; the "
                        "DellIDRAC twin) and the rack's power and coolant "
                        "plant. Dell says it manages all rack components "
                        "as a single system with remote orchestration and "
                        "unified visibility. PhysicsCDU models it as the "
                        "load-capping policy plane. Its holding the "
                        "factory test record for the site recheck is this "
                        "twin's reading, not a published procedure."
                    ),
                ),
            ),
            CatalogOption(
                id="ome",
                name="OpenManage Enterprise",
                summary="Fleet management above the racks.",
                details=L(
                    standard=(
                        "Dell's blog pairs the IRC with OpenManage Enterprise "
                        "(OME), its console for managing many systems at "
                        "once. The IRC makes one rack one system; OME manages "
                        "many of them. The DellOpenManageEnterprise twin "
                        "follows a firmware baseline across such a fleet."
                    ),
                    novice=(
                        "Dell's blog mentions the rack controller together "
                        "with OpenManage Enterprise, or OME. OME is Dell's "
                        "program for looking after a large number of "
                        "systems from one screen. The two work at "
                        "different levels. The rack controller makes one "
                        "rack act as one system, and OME looks after many "
                        "such racks. The DellOpenManageEnterprise twin in "
                        "this repo follows one approved set of firmware "
                        "versions as it is applied across a large group of "
                        "machines."
                    ),
                    expert=(
                        "Dell's blog pairs the IRC with OpenManage "
                        "Enterprise: the IRC makes one rack one system, "
                        "OME manages many. See the "
                        "DellOpenManageEnterprise twin for a firmware "
                        "baseline across a fleet."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-power",
        name="Rack power",
        blurb=L(
            standard="Shelves and a busbar inside the rack; feeds landed at one dock.",
            novice=(
                "Inside the rack, shelves supply the power and a long "
                "metal bar carries it to every device. From outside, the "
                "building's supply cables are connected at a single point."
            ),
            expert=(
                "In-rack shelves and busbar; site feeds at one dock."
            ),
        ),
        limits="No power figure published for any PowerRack",
        region_ids=_named("shelf-") + _named("power-in-"),
        options=[
            CatalogOption(
                id="shelves-busbar",
                name="Power shelves and busbar",
                summary="AC in at the dock, DC down a bar every device clips onto.",
                details=L(
                    standard=(
                        "Rack-scale systems replace a power supply in every "
                        "server with shared shelves at the top of the rack "
                        "and a DC busbar down its height. Devices connect by "
                        "sliding onto the bar, which is factory work. The "
                        "site's work is landing feeds at the dock. The "
                        "DellIR7000 twin's rack uses 33 kW shelves; what "
                        "PowerRack uses is not in Dell's blog."
                    ),
                    novice=(
                        "In an ordinary rack every server has its own "
                        "power supply. Racks of this newer kind do it "
                        "differently. Shared shelves at the top of the "
                        "rack supply the power, and a busbar, a metal bar "
                        "running down the height of the rack, carries it "
                        "as direct current. A device is connected by "
                        "sliding it onto the bar. That is done at the "
                        "factory. The work on site is connecting the "
                        "building's supply cables at the dock. The rack in "
                        "the DellIR7000 twin uses shelves of 33 kW each. "
                        "Dell's blog does not say what PowerRack uses."
                    ),
                    expert=(
                        "Rack-scale power: shared shelves and a "
                        "full-height DC busbar replace per-server PSUs. "
                        "Devices slide onto the bar at the factory; the "
                        "site lands feeds at the dock. The DellIR7000 "
                        "twin's rack uses 33 kW shelves; PowerRack's are "
                        "not in Dell's blog."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=L(
            standard="An in-rack coolant plant for the liquid-cooled racks, with one landing to facility water.",
            novice=(
                "Cooling equipment that sits inside each liquid-cooled "
                "rack. It has a single connection to the building's water."
            ),
            expert=(
                "In-rack coolant plant for the liquid-cooled racks, one "
                "facility-water landing."
            ),
        ),
        limits="CDU C7000: more than 220 kW in 4U; Q3 2026 (Dell)",
        region_ids=[f"cdu-{t}" for t in ("c", "n")]
        + [f"coolant-in-{t}" for t in ("c", "n")] + ["air-s"],
        options=[
            CatalogOption(
                id="cdu-c7000",
                name="PowerCool CDU C7000",
                summary="A 4U coolant distribution unit rated above 220 kW, taking facility water up to 40 °C (Dell).",
                details=L(
                    standard=(
                        "A coolant distribution unit (CDU) pumps the rack's "
                        "own coolant through the cold plates and hands the "
                        "heat to facility water through a heat exchanger. "
                        "Dell announced the C7000 with PowerRack: more than "
                        "220 kW in four rack units, facility water up to "
                        "40 °C in Dell's internal testing, built for Vera "
                        "Rubin NVL72 and Rubin HGX NVL8, available in the "
                        "third quarter of 2026. The PhysicsCDU twin "
                        "simulates it; the DellIR7000 twin commissions the "
                        "loop. Whether the networking rack carries one is "
                        "this drawing's assumption."
                    ),
                    novice=(
                        "A coolant distribution unit, or CDU, pumps the "
                        "rack's own cooling liquid through the metal "
                        "cooling blocks on the chips. It then passes the "
                        "heat to the building's water through a heat "
                        "exchanger, where the two liquids run past each "
                        "other without mixing. Dell announced the C7000 "
                        "model along with PowerRack. It removes more than "
                        "220 kW of heat and takes up four rack units of "
                        "height. By Dell's own internal testing it works "
                        "with building water as warm as 40 °C. It is built "
                        "for NVIDIA's Vera Rubin NVL72 and Rubin HGX NVL8 "
                        "systems, and Dell says it will be available in "
                        "the third quarter of 2026. The PhysicsCDU twin in "
                        "this repo simulates a unit like it, and the "
                        "DellIR7000 twin starts up and checks the loop. "
                        "The drawing puts one in the networking rack as "
                        "well. That is the drawing's assumption."
                    ),
                    expert=(
                        "The C7000, announced with PowerRack: above 220 kW "
                        "in 4U, facility water to 40 °C in Dell's internal "
                        "testing, built for Vera Rubin NVL72 and Rubin HGX "
                        "NVL8, availability stated for Q3 2026. PhysicsCDU "
                        "simulates it; DellIR7000 commissions the loop. "
                        "One in the networking rack is this drawing's "
                        "assumption."
                    ),
                ),
            ),
            CatalogOption(
                id="air-cooled",
                name="Air cooling",
                summary="Fans and rear airflow, drawn for the storage rack.",
                details=L(
                    standard=(
                        "Dell has not published how PowerRack for Exascale "
                        "storage is cooled. The drawing assumes air, which "
                        "leaves that rack with two service landings instead "
                        "of three. If the real rack is liquid-cooled the site "
                        "ledger gains one entry and the lesson is unchanged."
                    ),
                    novice=(
                        "Dell has not said how the storage rack is cooled. "
                        "The drawing assumes fans and air. That leaves the "
                        "storage rack with two outside connections, power "
                        "and network, where the other racks have three. If "
                        "the real rack turns out to be cooled by liquid, "
                        "the site has one more connection to make. The "
                        "lesson of the twin stays the same."
                    ),
                    expert=(
                        "Cooling for PowerRack for Exascale storage is "
                        "unpublished. Air is assumed, giving that rack two "
                        "service landings instead of three; if it is "
                        "liquid-cooled the site ledger gains one entry."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="factory-integration",
        name="Factory integration and test",
        blurb=L(
            standard="Where the cabling is done and where each rack is run as a unit before it ships.",
            novice=(
                "The factory is where all the cables inside a rack are "
                "fitted, and where each rack is switched on and run as a "
                "complete unit before it is sent out."
            ),
            expert=(
                "Where the rack is cabled and run as a unit before "
                "shipping."
            ),
        ),
        limits="End-to-end test of every rack (Dell); duration and test plan not published",
        region_ids=_named("cabling-"),
        options=[
            CatalogOption(
                id="factory-build",
                name="Factory assembly and cabling",
                summary="Devices racked and every in-rack connection made on a production line.",
                details=L(
                    standard=(
                        "Dell's blog says the rack arrives pre-built, "
                        "eliminating days or weeks of on-site assembly and "
                        "wiring. The saving is less about labour hours than "
                        "about error rate: a line that cables the same rack "
                        "every day, with fixtures and a known-good reference, "
                        "makes fewer mistakes than a crew on a data hall "
                        "floor doing it once."
                    ),
                    novice=(
                        "Dell's blog says the rack arrives already built, "
                        "which removes days or weeks of putting it "
                        "together and wiring it on site. The time saved is "
                        "not the main benefit. The main benefit is fewer "
                        "mistakes. A factory line wires the same rack "
                        "every day, with jigs to hold things in place and "
                        "a correct example to compare against. It makes "
                        "fewer errors than a team on the floor of a data "
                        "hall doing the job once."
                    ),
                    expert=(
                        "Dell's blog: pre-built, eliminating days or weeks "
                        "of on-site assembly and wiring. The gain is error "
                        "rate more than labour: a line with fixtures and a "
                        "known-good reference beats a one-off crew on the "
                        "hall floor."
                    ),
                ),
            ),
            CatalogOption(
                id="factory-test",
                name="End-to-end rack test",
                summary="Each rack powered, cooled and exercised as a system before it leaves.",
                details=(
                    "Dell states that each rack-scale system undergoes "
                    "end-to-end testing before leaving the factory, and "
                    "lists factory assembly and cluster-wide verification "
                    "among its managed services. This is the twin's "
                    "longest stage. Its length here (three days) is "
                    "illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="site-services",
        name="What the site provides",
        blurb=L(
            standard="The three services that cross a rack's boundary, and the only on-site connections.",
            novice=(
                "Only three things come into a rack from the building: "
                "electricity, cooling water and network cables. Connecting "
                "them is the only work done on site."
            ),
            expert=(
                "Power, water, network: the only site connections."
            ),
        ),
        limits="8 landings in the drawing: 3 power, 2 coolant, 3 data",
        region_ids=["site-power", "site-network", "facility-water"]
        + _named("uplinks-"),
        options=[
            CatalogOption(
                id="svc-power",
                name="Power feeds",
                summary="Feeds brought to each rack position before delivery.",
                details=(
                    "The site's electrical work is done ahead of the "
                    "racks. On the day, feeds are landed at each rack's "
                    "power dock."
                ),
            ),
            CatalogOption(
                id="svc-water",
                name="Facility water",
                summary="Supply and return for each liquid-cooled rack.",
                details=(
                    "The building's loop is joined at the coolant dock. "
                    "The rack's own loop, the part with hundreds of "
                    "couplings, is factory work."
                ),
            ),
            CatalogOption(
                id="svc-network",
                name="Uplinks and trunks",
                summary="Trunk cables between racks and up to the data centre network.",
                details=(
                    "Racks join each other trunk to patch field. The "
                    "number of trunks follows from the fabric design and "
                    "is not published for PowerRack."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Deployment",
        blurb=L(
            standard="Who does the site's short list, and what the time claims rest on.",
            novice=(
                "Who carries out the short list of jobs left to do on "
                "site, and what evidence is behind the claims about how "
                "quickly a rack can be put to work."
            ),
            expert=(
                "Who does the site work, and what the time claims rest on."
            ),
        ),
        limits="Six and a half hours from delivery to live workloads is Dell's claim",
        region_ids=[],
        options=[
            CatalogOption(
                id="dell-services",
                name="Dell deployment services",
                summary="Dell positions, connects and verifies the racks.",
                details=L(
                    standard=(
                        "DCD reports Dell's Varun Chhabra saying a "
                        "production-ready PowerRack can run live workloads "
                        "within six and a half hours of delivery. Dell's blog "
                        "says 'just over six hours' and 84% faster "
                        "time-to-value than self-assembly, citing a "
                        "Principled Technologies study Dell commissioned. "
                        "That study measured Dell's ProDeploy services on two "
                        "PowerEdge R660 and two XE9680 servers with one "
                        "InfiniBand switch, not on a PowerRack, so treat it "
                        "as evidence about the services and not a "
                        "measurement of this product."
                    ),
                    novice=(
                        "The news site DCD reports that Dell's Varun "
                        "Chhabra said a PowerRack that arrives ready for "
                        "use can be running real work within six and a "
                        "half hours of delivery. Dell's blog says 'just "
                        "over six hours', and says customers get value 84% "
                        "faster than if they put the system together "
                        "themselves. For that it cites a study by a firm "
                        "called Principled Technologies, which Dell "
                        "commissioned. It is worth knowing what the study "
                        "measured. It timed Dell's ProDeploy installation "
                        "service on two PowerEdge R660 servers, two XE9680 "
                        "servers and one InfiniBand network switch. It did "
                        "not measure a PowerRack. So treat it as evidence "
                        "about Dell's services, and not as a measurement "
                        "of this product."
                    ),
                    expert=(
                        "DCD quotes Dell's Varun Chhabra: live workloads "
                        "within six and a half hours of delivery. Dell's "
                        "blog says 'just over six hours' and 84% faster "
                        "time-to-value than self-assembly, citing a "
                        "Principled Technologies study Dell commissioned. "
                        "That study measured ProDeploy on two R660 and two "
                        "XE9680 with one InfiniBand switch, not a "
                        "PowerRack: evidence about the services, not the "
                        "product."
                    ),
                ),
            ),
            CatalogOption(
                id="self-assembly",
                name="Assembling on site",
                summary="The counterfactual: the same parts delivered as boxes.",
                details=L(
                    standard=(
                        "The alternative the product argues against. Every "
                        "one of the drawing's 70 in-rack connections, and in "
                        "a real rack every one of its hundreds or thousands, "
                        "would be made on the data hall floor, and the "
                        "end-to-end test would be the first time the rack "
                        "ran. The engine's ledger shows this directly: "
                        "schedule the internal connections in a site phase "
                        "and the hero counter reads 70."
                    ),
                    novice=(
                        "The other way to do it, and the one this product "
                        "is an argument against. Every connection inside "
                        "the racks would be made on the floor of the data "
                        "hall. The drawing has 70 of them, and a real rack "
                        "has hundreds or thousands. The test of the "
                        "complete rack would also be the very first time "
                        "it had ever been switched on. The twin's engine "
                        "shows this directly. Move the inside connections "
                        "into a phase that happens on site, and the twin's "
                        "headline count of connections made on site reads "
                        "70."
                    ),
                    expert=(
                        "The alternative the product argues against: all "
                        "70 of the drawing's in-rack connections, hundreds "
                        "or thousands in a real rack, made on the hall "
                        "floor, with the end-to-end test as the rack's "
                        "first run. Schedule the internal connections in a "
                        "site phase and the hero counter reads 70."
                    ),
                ),
            ),
        ],
    ),
]

assert LIQUID_RACKS == ["compute", "network"]  # the cooling category names them
