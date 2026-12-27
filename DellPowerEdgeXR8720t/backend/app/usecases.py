"""Use cases for the PowerEdge XR8720t twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``; the deployments, quantities and outcomes are representative,
not reported customer builds."""

from __future__ import annotations

from . import fronthaul as fh
from .engine import SITE, SLED, cores_needed, ports_needed, servers_needed
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

# DCI-239: sectors of 16-stream radios, at two compression widths.
_WIDE9 = {**SITE, "radios_per_sector": 3, "streams_per_radio": 16}
_WIDE7 = {**_WIDE9, "bfp_bits": 7}
_SIX9 = {**SITE, "streams_per_radio": 16}
_SIX7 = {**_SIX9, "bfp_bits": 7}
_G9 = f"{fh.radio_gbps(16, bfp_bits=9):.1f}"
_G7 = f"{fh.radio_gbps(16, bfp_bits=7):.1f}"
_SECTOR9 = 3 * fh.ports_for(fh.radio_gbps(16, bfp_bits=9))
_SECTOR7 = 3 * fh.ports_for(fh.radio_gbps(16, bfp_bits=7))

USE_CASES: list[UseCase] = [
    UseCase(
        id="macro-site-one-sled",
        title="A three-sector macro site on one sled",
        summary=(
            "The site the trace brings up: one sled as the whole "
            "distributed unit, with the second chassis bay left free."
        ),
        narrative=[
            L(
                standard=(
                    "A macro site is an ordinary mast: three sectors pointing "
                    "three ways, each with several radio units across the "
                    "operator's frequency bands. This representative site has "
                    "six radio units per sector, so eighteen fronthaul links, "
                    "plus two transport links toward the network. Twenty ports "
                    "fit on the sled's 24. The processing comes to 54 cores in "
                    "the twin's illustrative sum, which fits the 72-core "
                    "processor."
                ),
                novice=(
                    "A macro site is an ordinary mobile-network mast. Its antennas "
                    "point three ways, and each direction is called a sector. Each "
                    "sector has several radio units, spread across the frequency "
                    "bands the operator uses. The example site here has six radio "
                    "units per sector. Every radio unit needs its own link to the "
                    "sled, called a fronthaul link, so that is eighteen links, and "
                    "two more links connect the site to the rest of the network. "
                    "Twenty ports are needed and the sled has 24. In the twin's "
                    "illustrative sum the processing needs 54 cores, and the "
                    "larger processor has 72."
                ),
                expert=(
                    "Three sectors, six radio units each: eighteen fronthaul links "
                    "plus two transport, twenty of the sled's 24 ports. Processing "
                    "is 54 cores in the twin's illustrative sum, inside the "
                    "72-core part."
                ),
            ),
            L(
                standard=(
                    "The reason to want one sled is not the price of the "
                    "second. It is everything a second server brings to a "
                    "site nobody visits: another thing to install, patch, "
                    "monitor and replace, and links between the two that have "
                    "to be engineered. The accelerator being inside the "
                    "processor removes one more part from that list. Dell "
                    "calls the result the first single-server solution for "
                    "Cloud RAN, by its own analysis."
                ),
                novice=(
                    "Why does it matter that one sled is enough? The cost of a "
                    "second sled is not the reason. A second server at a site "
                    "nobody visits is one more thing to install, update, watch and "
                    "replace, and the links between the two have to be designed as "
                    "well. Having the accelerator inside the processor takes one "
                    "more part off that list. Dell calls the result the first "
                    "single-server solution for Cloud RAN. That is Dell's claim, "
                    "by its own analysis."
                ),
                expert=(
                    "One sled matters for operations, not price: a second server "
                    "at an unvisited site is another unit to install, patch, "
                    "monitor and replace, plus engineered links between the two. "
                    "The integrated accelerator removes one more part. Dell calls "
                    "it the first single-server solution for Cloud RAN, by its own "
                    "analysis."
                ),
            ),
            L(
                standard=(
                    "The sum has an edge worth knowing before ordering. It "
                    "works with the 72-core part. With the 40-core part the "
                    "same site computes to two sleds, and a reseller's copy of "
                    "Dell's guide lists the larger parts as not available at "
                    "initial launch. Dell publishes no sectors-per-sled "
                    "figure, so the capacity of a real site has to come from "
                    "the RAN software vendor."
                ),
                novice=(
                    "There is a catch to know about before ordering. The sum works "
                    "with the 72-core processor. With the 40-core processor the "
                    "same site comes out at two sleds. And a reseller's copy of "
                    "Dell's guide lists the larger processors as not available "
                    "when the sled first launched. Dell does not publish how many "
                    "sectors one sled can carry. For a real site that number has "
                    "to come from the vendor of the radio network software."
                ),
                expert=(
                    "The sum holds only with the 72-core part; at 40 cores the "
                    "site computes to two sleds, and the reseller's copy of Dell's "
                    "guide lists the larger parts as not available at initial "
                    "launch. No sectors-per-sled figure from Dell: real capacity "
                    "comes from the RAN software vendor."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="build", option_id="network-optimized", qty=1,
                rationale="Twenty ports are needed; only this build has them.",
            ),
            UseCaseItem(
                category_id="processor", option_id="xcc-72", qty=1,
                rationale="54 cores of illustrative demand fit in 72 and not in 40.",
            ),
            UseCaseItem(
                category_id="accelerator", option_id="vran-boost", qty=1,
                rationale="Comes with the processor; no card to order.",
            ),
            UseCaseItem(
                category_id="memory", option_id="ddr5-rdimm", qty=8,
                rationale="One per channel, for full memory bandwidth.",
            ),
            UseCaseItem(
                category_id="fronthaul", option_id="embedded-sfp28", qty=1,
                rationale="Two transport links, two fronthaul links, four spare.",
            ),
            UseCaseItem(
                category_id="fronthaul", option_id="ocp-e830", qty=2,
                rationale="Sixteen fronthaul links with hardware time-stamping.",
            ),
            UseCaseItem(
                category_id="timing", option_id="network-ptp-synce", qty=1,
                rationale="The transport network already carries PTP and SyncE.",
            ),
            UseCaseItem(
                category_id="storage", option_id="m2-nvme", qty=1,
                rationale="One drive for the operating system and platform.",
            ),
            UseCaseItem(
                category_id="power", option_id="xr8000r-dc", qty=1,
                rationale="One chassis on the site's -48 V plant.",
            ),
            UseCaseItem(
                category_id="software", option_id="du-software", qty=1,
                rationale="The RAN vendor's DU, which sets the real sector capacity.",
            ),
        ],
        outcomes=[
            Stat(label="Servers at the site", value="1 (computed: 20 of 24 ports, 54 of 72 cores; demand illustrative)"),
            Stat(label="Accelerator cards", value="0"),
            Stat(label="Spare ports", value="4"),
            Stat(label="Same site, 40-core part", value="2 sleds, by the same sum"),
        ],
    ),
    UseCase(
        id="du-and-edge-one-chassis",
        title="A distributed unit and edge software in one chassis",
        summary=(
            "Dell's own example: the DU on an XR8720t, and something else "
            "in the bay beside it."
        ),
        narrative=[
            L(
                standard=(
                    "The XR8000r chassis holds two half-width sleds and powers "
                    "both from one pair of supplies. If the DU takes one bay, "
                    "the other is free. Dell's blog gives the pairing: Cloud "
                    "RAN on an XR8720t, edge and AI applications on an "
                    "XR8620t, in the same chassis."
                ),
                novice=(
                    "The XR8000r chassis is the box the sleds slide into. It holds "
                    "two sleds, each half its width, and powers both from one pair "
                    "of power supplies. If the distributed unit, the computer "
                    "running the radio network, needs only one bay, the other is "
                    "free. Dell's blog gives an example of how to use it: Cloud "
                    "RAN on an XR8720t, and edge and AI applications on an "
                    "XR8620t, in the same chassis."
                ),
                expert=(
                    "XR8000r: two half-width sleds on one supply pair. A one-bay "
                    "DU frees the other; Dell's blog pairs Cloud RAN on an XR8720t "
                    "with edge and AI on an XR8620t."
                ),
            ),
            L(
                standard=(
                    "This is what consolidation buys in practice. A site that "
                    "needed both bays for the radio network had no room for "
                    "anything else without a second chassis, a second power "
                    "feed and more cabinet space. A stadium, a port or a "
                    "factory with a private 5G network can instead put video "
                    "analytics or a local application next to the DU, on the "
                    "same batteries."
                ),
                novice=(
                    "This is the practical gain from fitting the radio network "
                    "into one sled. When a site needed both bays for the radio "
                    "network, anything else meant a second chassis, a second power "
                    "feed and more room in the cabinet. Now a stadium, a port or a "
                    "factory with its own private 5G network can put video "
                    "analytics or a local application right next to the "
                    "distributed unit, running from the same batteries."
                ),
                expert=(
                    "With the DU in one bay, a stadium, port or factory on private "
                    "5G can run video analytics or a local application beside it "
                    "on the same batteries, where it once needed a second chassis, "
                    "power feed and cabinet space."
                ),
            ),
            L(
                standard=(
                    "The second sled here is represented by the flexible "
                    "build, which has the PCIe slots an inference card would "
                    "need. Dell's release says GPU support is possible on "
                    "request, so treat any particular card as something to "
                    "confirm. The two sleds share 1,400 W supplies; the "
                    "trace's sled settles near 430 W (illustrative)."
                ),
                novice=(
                    "In this example the second sled is shown as the flexible "
                    "build. That build has the slots for add-in cards that a card "
                    "for running AI models would need. Dell's release says only "
                    "that GPU support is possible on request, so any particular "
                    "card is something to confirm. The two sleds share supplies of "
                    "1,400 W each. The sled in the trace settles at about 430 W, "
                    "an illustrative figure."
                ),
                expert=(
                    "The second sled is represented by the flexible build, with "
                    "the PCIe slots an inference card needs. GPU support is on "
                    "request per Dell's release: confirm any card. Shared 1,400 W "
                    "supplies; the traced sled settles near 430 W (illustrative)."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="build", option_id="network-optimized", qty=1,
                rationale="The DU sled, as in the trace.",
            ),
            UseCaseItem(
                category_id="build", option_id="flexible", qty=1,
                rationale="Stands in for the second sled: slots for an accelerator, 100 GbE uplinks.",
            ),
            UseCaseItem(
                category_id="processor", option_id="xcc-72", qty=1,
                rationale="For the DU sled.",
            ),
            UseCaseItem(
                category_id="processor", option_id="hcc-40", qty=1,
                rationale="Enough for the application sled, at lower power.",
            ),
            UseCaseItem(
                category_id="fronthaul", option_id="ocp-e830", qty=2,
                rationale="Both in the DU sled.",
            ),
            UseCaseItem(
                category_id="timing", option_id="gnss", qty=1,
                rationale="A private network may have no timing-grade transport, so the site carries its own reference.",
            ),
            UseCaseItem(
                category_id="power", option_id="xr8000r-dc", qty=1,
                rationale="One chassis, two sleds, one pair of supplies.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac", qty=2,
                rationale="Each sled has its own controller.",
            ),
        ],
        outcomes=[
            Stat(label="Chassis at the site", value="1"),
            Stat(label="Bays used by the radio network", value="1 of 2"),
            Stat(label="Shared supplies", value="Two 1,400 W, -48 V DC"),
        ],
    ),
    UseCase(
        id="outdoor-cabinet-rollout",
        title="Rolling out to outdoor cabinets with no site visits to spare",
        summary=(
            "Four hundred rural sites, each a roadside cabinet, brought up "
            "remotely."
        ),
        narrative=[
            L(
                standard=(
                    "A rural rollout is limited by visits. Each site is a "
                    "cabinet by a road, hot in summer and below freezing in "
                    "winter, an hour or more from the nearest technician. The "
                    "sled's rating is why it can live there: -5 to 55 degrees "
                    "C, NEBS Level 3 and GR-3108 Class 1 by Dell's account, "
                    "and down to -20 with the heater option described in a "
                    "reseller's copy of Dell's guide."
                ),
                novice=(
                    "What limits a rollout in the countryside is how many site "
                    "visits it takes. Each site is a cabinet beside a road. It is "
                    "hot in summer and below freezing in winter, and the nearest "
                    "technician is an hour or more away. The sled can live there "
                    "because of what it is rated for. By Dell's account it runs "
                    "from -5 to 55 degrees C and meets NEBS Level 3 and GR-3108 "
                    "Class 1, telecom standards for harsh conditions and for "
                    "outdoor cabinets. With the heater option described in a "
                    "reseller's copy of Dell's guide, the range reaches down to "
                    "-20."
                ),
                expert=(
                    "Site visits are the constraint: roadside cabinets, summer "
                    "heat, winter frost, a technician an hour away. Rated -5 to 55 "
                    "degrees C, NEBS Level 3 and GR-3108 Class 1 per Dell, and to "
                    "-20 with the heater option (reseller's copy of Dell's guide)."
                ),
            ),
            L(
                standard=(
                    "The bring-up in the trace is what an installer leaves "
                    "behind. They seat the sled, connect DC, fibre and the "
                    "management port, and go. iDRAC wakes on standby power, "
                    "and from then on the boot, the software install, the "
                    "timing lock and the first carrier are done from the "
                    "operations centre. Vodafone's statement in Dell's "
                    "release calls this a zero-touch, highly automated "
                    "approach."
                ),
                novice=(
                    "The trace shows what happens after the installer has left. "
                    "The installer slides the sled in, connects the DC power, the "
                    "fibre and the management port, and goes. iDRAC, the sled's "
                    "always-on management computer, wakes as soon as standby power "
                    "arrives. Everything after that is done from the operations "
                    "centre: starting the sled, installing the software, locking "
                    "onto the timing signal and switching on the first radio "
                    "carrier. Vodafone's statement in Dell's release calls this a "
                    "zero-touch, highly automated approach."
                ),
                expert=(
                    "The trace is what follows the install: seat the sled, connect "
                    "DC, fibre and management, leave. iDRAC wakes on standby "
                    "power, and boot, software install, timing lock and first "
                    "carrier are all remote. Vodafone's statement in Dell's "
                    "release calls it zero-touch and highly automated."
                ),
            ),
            L(
                standard=(
                    "Rural sites are smaller, so this build uses the 40-core "
                    "processor, the one the reseller's guide lists as the "
                    "launch part, and a single eight-port card. Timing comes "
                    "from GNSS, because rural transport links often cannot "
                    "carry accurate time. The quantities are representative."
                ),
                novice=(
                    "Rural sites are smaller, so this build uses the 40-core "
                    "processor, which the reseller's guide lists as the part "
                    "available at launch, and one eight-port network card. The "
                    "time reference comes from a satellite receiver (GNSS), "
                    "because the network links to rural sites often cannot carry "
                    "accurate time. The quantities shown are representative."
                ),
                expert=(
                    "Smaller sites: the 40-core launch part and a single "
                    "eight-port card. GNSS timing, since rural transport often "
                    "cannot carry accurate time. Quantities are representative."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="build", option_id="network-optimized", qty=400,
                rationale="One sled per site.",
            ),
            UseCaseItem(
                category_id="processor", option_id="hcc-40", qty=400,
                rationale="Smaller sites; lower power in a sealed cabinet.",
            ),
            UseCaseItem(
                category_id="memory", option_id="ddr5-rdimm", qty=1600,
                rationale="Four per sled, one per channel on the HCC part.",
            ),
            UseCaseItem(
                category_id="fronthaul", option_id="ocp-e830", qty=400,
                rationale="One card per sled: sixteen ports with the embedded eight.",
            ),
            UseCaseItem(
                category_id="timing", option_id="gnss", qty=400,
                rationale="Each site carries its own time reference.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="heater", qty=400,
                rationale="Winter cold starts below freezing.",
            ),
            UseCaseItem(
                category_id="power", option_id="xr8000r-dc", qty=400,
                rationale="One chassis per cabinet.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac", qty=400,
                rationale="Everything after the installer leaves goes through it.",
            ),
        ],
        outcomes=[
            Stat(label="Sites", value="400 (representative)"),
            Stat(label="Servers per site", value="1"),
            Stat(label="Visits after installation", value="None planned; bring-up is remote"),
        ],
    ),
    UseCase(
        id="massive-mimo-sector",
        title="A massive-MIMO sector",
        summary=(
            "Three 16-stream radios in a sector: one port no longer carries "
            "one radio, unless the samples are compressed harder."
        ),
        narrative=[
            L(
                standard=(
                    f"A massive-MIMO radio sends many signals at once over the "
                    f"same airwaves. With 16 streams on a 100 MHz carrier, one "
                    f"radio needs an estimated {_G9} Gb/s at 9-bit compression, "
                    f"more than a 25 GbE port carries, so it takes two ports. "
                    f"Three such radios take {_SECTOR9} ports. At 7 bits each "
                    f"needs {_G7} Gb/s, just inside the 90% ceiling this twin "
                    f"sets, and the sector takes {_SECTOR7}. The narrower width "
                    f"costs signal quality, which the twin does not calculate."
                ),
                novice=(
                    f"Some radios have large antennas that send many separate "
                    f"signals over the same airwaves at once. This is called "
                    f"massive MIMO, and each signal is a stream. A radio with 16 "
                    f"streams needs an estimated {_G9} billion bits a second, and "
                    f"one port on the sled carries 25, so the radio needs two "
                    f"ports. Three of these radios need {_SECTOR9}. The samples "
                    f"can be rounded from 9 bits to 7, which brings each radio "
                    f"down to {_G7} and the sector to {_SECTOR7} ports. The "
                    f"rounding makes the signal less exact. This twin does not "
                    f"work out by how much."
                ),
                expert=(
                    f"16 streams, 100 MHz, 30 kHz spacing: an estimated {_G9} Gb/s "
                    f"at 9-bit BFP (two ports), {_G7} at 7-bit (one, just under "
                    f"the 90% ceiling). {_SECTOR9} or {_SECTOR7} ports for three "
                    f"radios. The EVM cost is not modelled."
                ),
            ),
            L(
                standard=(
                    f"Three such sectors need {ports_needed(_WIDE9)} of the "
                    f"sled's {SLED['ports']} ports at 9 bits and "
                    f"{ports_needed(_WIDE7)} at 7, transport included. One sled "
                    f"holds either. With six of these radios in each sector, "
                    f"the width decides: {ports_needed(_SIX9)} ports and "
                    f"{servers_needed(_SIX9, SLED)} sleds at 9 bits, "
                    f"{ports_needed(_SIX7)} ports and "
                    f"{servers_needed(_SIX7, SLED)} sled at 7. The core count is "
                    f"held at {cores_needed(SITE)} in all four, which is "
                    f"generous: more streams need more processing, and the twin "
                    f"has no figure for it."
                ),
                novice=(
                    f"A site with three of these sectors needs "
                    f"{ports_needed(_WIDE9)} ports at 9 bits or "
                    f"{ports_needed(_WIDE7)} at 7, counting the two links to the "
                    f"rest of the network. The sled has {SLED['ports']}, so one is "
                    f"enough either way. If each sector had six of these radios, "
                    f"9 bits would need {ports_needed(_SIX9)} ports and "
                    f"{servers_needed(_SIX9, SLED)} sleds, and 7 bits would need "
                    f"{ports_needed(_SIX7)} ports and "
                    f"{servers_needed(_SIX7, SLED)} sled. These counts assume the "
                    f"processor has no extra work to do. In practice more streams "
                    f"mean more work, and the twin has no figure for that."
                ),
                expert=(
                    f"Three sectors: {ports_needed(_WIDE9)} ports at 9 bits, "
                    f"{ports_needed(_WIDE7)} at 7, one sled both ways. Six radios "
                    f"a sector: {ports_needed(_SIX9)} ports, "
                    f"{servers_needed(_SIX9, SLED)} sleds, against "
                    f"{ports_needed(_SIX7)} and {servers_needed(_SIX7, SLED)}. "
                    f"Cores held at {cores_needed(SITE)}, so the layer-1 load of "
                    f"the extra streams is not counted."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="build", option_id="network-optimized", qty=1,
                rationale="The build with 24 SFP28 ports.",
            ),
            UseCaseItem(
                category_id="processor", option_id="xcc-72", qty=1,
                rationale="More streams mean more layer-1 work.",
            ),
            UseCaseItem(
                category_id="fronthaul", option_id="ocp-e830", qty=2,
                rationale="Sixteen ports beside the embedded eight.",
            ),
        ],
        outcomes=[
            Stat(label="One radio at 9 bits", value=f"{_G9} Gb/s, 2 ports (estimate)"),
            Stat(label="One radio at 7 bits", value=f"{_G7} Gb/s, 1 port (estimate)"),
            Stat(
                label="Sleds, three sectors of three radios",
                value=f"{servers_needed(_WIDE9, SLED)} at either width",
            ),
            Stat(
                label="Sleds, three sectors of six radios",
                value=(
                    f"{servers_needed(_SIX9, SLED)} at 9 bits, "
                    f"{servers_needed(_SIX7, SLED)} at 7"
                ),
            ),
        ],
    ),
]
