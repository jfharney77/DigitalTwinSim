"""Catalog for the PowerRack twin: backend data. Categories map to regions
of the site drawing via ``region_ids`` (checked in tests/test_catalog.py).
Dell's figures are labelled as Dell's; where Dell has published nothing the
entry says so."""

from __future__ import annotations

from .anatomy import LIQUID_RACKS, RACKS, device_ids, rack_regions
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
        blurb=(
            "Three racks under one name, each a finished unit: compute, "
            "networking, Exascale storage."
        ),
        limits="Announced May 18, 2026; availability staggered through 2026 (Dell, via DCD)",
        region_ids=_COMPUTE + _SWITCHES + _STORAGE,
        options=[
            CatalogOption(
                id="pr-compute",
                name="PowerRack for compute",
                summary="Direct liquid-cooled GPU systems, pre-validated at the factory; available at announcement per DCD.",
                details=(
                    "Dell's blog describes PowerRack for compute as built "
                    "for GPU density across more than one GPU generation, "
                    "with direct liquid cooling (coolant pumped through "
                    "cold plates on the chips), pre-validated at the "
                    "factory and managed by the Integrated Rack "
                    "Controller. DCD reported it available at the May 2026 "
                    "announcement. Dell does not name the server models or "
                    "a tray count in that blog. The XE9712 and XE8812 "
                    "twins in this repo are racks of this kind seen from "
                    "the inside; this twin is about how such a rack "
                    "arrives."
                ),
            ),
            CatalogOption(
                id="pr-networking",
                name="PowerRack for networking",
                summary="Eight PowerSwitch SN6600 switches and more than 800 Tb/s in one rack (Dell); September 2026 per DCD.",
                details=(
                    "A rack of fabric: eight PowerSwitch SN6600 switches "
                    "(DCD gives the model as SN6600-L-D; ITPro prints "
                    "'SN6600 LG'), more than 800 Tb/s of switching by "
                    "Dell's figure, aimed at east-west traffic, the "
                    "traffic between servers inside a cluster. Dell's blog "
                    "calls it turnkey and factory-integrated, with "
                    "networking, power, cabling and cooling engineered "
                    "together. Dell said it would be available in "
                    "September 2026; this twin has not confirmed that it "
                    "shipped."
                ),
            ),
            CatalogOption(
                id="pr-storage",
                name="PowerRack for Exascale storage",
                summary="Software-defined storage for 10+ PB environments; second half of 2026 per DCD.",
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="compute-payload",
        name="Compute payload",
        blurb="What fills a compute rack: liquid-cooled GPU systems, whichever generation was ordered.",
        limits="Server models and trays per rack not published for PowerRack",
        region_ids=_COMPUTE,
        options=[
            CatalogOption(
                id="payload-rack-scale",
                name="Rack-scale GPU trays",
                summary="Trays of GPUs joined by an in-rack NVLink fabric, the NVL72 class.",
                details=(
                    "Dell says the PowerCool CDU C7000 announced alongside "
                    "PowerRack is built for NVIDIA Vera Rubin NVL72 and "
                    "beyond, which places this class of system in the "
                    "compute rack. In such a rack the in-rack cabling "
                    "includes the NVLink copper between trays and switch "
                    "trays, thousands of links that are trained at "
                    "bring-up (the XE9712 twin's longest stage). That is "
                    "the strongest case for building at a factory."
                ),
            ),
            CatalogOption(
                id="payload-hgx",
                name="HGX-class GPU servers",
                summary="Self-contained 8-GPU servers stacked in the rack.",
                details=(
                    "Dell names NVIDIA Rubin HGX NVL8 among the systems "
                    "the CDU C7000 supports. Eight-GPU servers keep their "
                    "GPU fabric inside the chassis (the XE9680 twin's "
                    "lesson), so the in-rack cabling is power, coolant, "
                    "management and one network link per GPU. Fewer "
                    "cables than the rack-scale case, still thousands in "
                    "a row of racks."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="switching",
        name="Switching",
        blurb="The networking rack's payload: eight switches, cabled to the rack's patch field at the factory.",
        limits="8 per rack (Dell, via DCD); 8 x 102.4 = 819.2 Tb/s in the twin's arithmetic",
        region_ids=_SWITCHES,
        options=[
            CatalogOption(
                id="sn6600",
                name="Dell PowerSwitch SN6600",
                summary="The Ethernet switch PowerRack for networking is built from.",
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="storage-personality",
        name="Storage personalities",
        blurb="One storage rack, several ways to present its capacity.",
        limits="Block expected 1H 2027 (Dell); nodes per rack not published",
        region_ids=_STORAGE,
        options=[
            CatalogOption(
                id="st-file",
                name="File: PowerScale and Lightning",
                summary="Scale-out file, and a parallel file system for the fastest reads.",
                details=(
                    "PowerScale is Dell's scale-out NAS (one namespace "
                    "across every node; the DellPowerScale twin). "
                    "Lightning is the parallel file system: a client asks "
                    "a metadata server once where a file's stripes live, "
                    "then reads from every data server at once (the "
                    "DellExascale twin). Dell's up to 6 TB/s per rack is "
                    "for Lightning."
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
                details=(
                    "Block storage presents raw volumes to servers. Dell's "
                    "blog footnotes block availability as expected in the "
                    "first half of calendar 2027, so a storage rack bought "
                    "in 2026 is file and object first. The DellPowerFlex "
                    "twin is the block architecture on its own."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-controller",
        name="Rack management",
        blurb="What makes a rack answer as one system, at the factory and on site.",
        limits="One Integrated Rack Controller per rack",
        region_ids=_named("irc-"),
        options=[
            CatalogOption(
                id="irc",
                name="Dell Integrated Rack Controller",
                summary="The per-rack controller; a new release in May 2026 adds remote device connectivity and rack-wide orchestration (Dell).",
                details=(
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
            ),
            CatalogOption(
                id="ome",
                name="OpenManage Enterprise",
                summary="Fleet management above the racks.",
                details=(
                    "Dell's blog pairs the IRC with OpenManage Enterprise "
                    "(OME), its console for managing many systems at "
                    "once. The IRC makes one rack one system; OME manages "
                    "many of them. The DellOpenManageEnterprise twin "
                    "follows a firmware baseline across such a fleet."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-power",
        name="Rack power",
        blurb="Shelves and a busbar inside the rack; feeds landed at one dock.",
        limits="No power figure published for any PowerRack",
        region_ids=_named("shelf-") + _named("power-in-"),
        options=[
            CatalogOption(
                id="shelves-busbar",
                name="Power shelves and busbar",
                summary="AC in at the dock, DC down a bar every device clips onto.",
                details=(
                    "Rack-scale systems replace a power supply in every "
                    "server with shared shelves at the top of the rack "
                    "and a DC busbar down its height. Devices connect by "
                    "sliding onto the bar, which is factory work. The "
                    "site's work is landing feeds at the dock. The "
                    "DellIR7000 twin's rack uses 33 kW shelves; what "
                    "PowerRack uses is not in Dell's blog."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb="An in-rack coolant plant for the liquid-cooled racks, with one landing to facility water.",
        limits="CDU C7000: more than 220 kW in 4U; Q3 2026 (Dell)",
        region_ids=[f"cdu-{t}" for t in ("c", "n")]
        + [f"coolant-in-{t}" for t in ("c", "n")] + ["air-s"],
        options=[
            CatalogOption(
                id="cdu-c7000",
                name="PowerCool CDU C7000",
                summary="A 4U coolant distribution unit rated above 220 kW, taking facility water up to 40 °C (Dell).",
                details=(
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
            ),
            CatalogOption(
                id="air-cooled",
                name="Air cooling",
                summary="Fans and rear airflow, drawn for the storage rack.",
                details=(
                    "Dell has not published how PowerRack for Exascale "
                    "storage is cooled. The drawing assumes air, which "
                    "leaves that rack with two service landings instead "
                    "of three. If the real rack is liquid-cooled the site "
                    "ledger gains one entry and the lesson is unchanged."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="factory-integration",
        name="Factory integration and test",
        blurb="Where the cabling is done and where each rack is run as a unit before it ships.",
        limits="End-to-end test of every rack (Dell); duration and test plan not published",
        region_ids=_named("cabling-"),
        options=[
            CatalogOption(
                id="factory-build",
                name="Factory assembly and cabling",
                summary="Devices racked and every in-rack connection made on a production line.",
                details=(
                    "Dell's blog says the rack arrives pre-built, "
                    "eliminating days or weeks of on-site assembly and "
                    "wiring. The saving is less about labour hours than "
                    "about error rate: a line that cables the same rack "
                    "every day, with fixtures and a known-good reference, "
                    "makes fewer mistakes than a crew on a data hall "
                    "floor doing it once."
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
        blurb="The three services that cross a rack's boundary, and the only on-site connections.",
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
        blurb="Who does the site's short list, and what the time claims rest on.",
        limits="Six and a half hours from delivery to live workloads is Dell's claim",
        region_ids=[],
        options=[
            CatalogOption(
                id="dell-services",
                name="Dell deployment services",
                summary="Dell positions, connects and verifies the racks.",
                details=(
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
            ),
            CatalogOption(
                id="self-assembly",
                name="Assembling on site",
                summary="The counterfactual: the same parts delivered as boxes.",
                details=(
                    "The alternative the product argues against. Every "
                    "one of the drawing's 70 in-rack connections, and in "
                    "a real rack every one of its hundreds or thousands, "
                    "would be made on the data hall floor, and the "
                    "end-to-end test would be the first time the rack "
                    "ran. The engine's ledger shows this directly: "
                    "schedule the internal connections in a site phase "
                    "and the hero counter reads 70."
                ),
            ),
        ],
    ),
]

assert LIQUID_RACKS == ["compute", "network"]  # the cooling category names them
