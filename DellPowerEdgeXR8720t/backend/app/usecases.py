"""Use cases for the PowerEdge XR8720t twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``; the deployments, quantities and outcomes are representative,
not reported customer builds."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="macro-site-one-sled",
        title="A three-sector macro site on one sled",
        summary=(
            "The site the trace brings up: one sled as the whole "
            "distributed unit, with the second chassis bay left free."
        ),
        narrative=[
            (
                "A macro site is an ordinary mast: three sectors pointing "
                "three ways, each with several radio units across the "
                "operator's frequency bands. This representative site has "
                "six radio units per sector, so eighteen fronthaul links, "
                "plus two transport links toward the network. Twenty ports "
                "fit on the sled's 24. The processing comes to 54 cores in "
                "the twin's illustrative sum, which fits the 72-core "
                "processor."
            ),
            (
                "The reason to want one sled is not the price of the "
                "second. It is everything a second server brings to a "
                "site nobody visits: another thing to install, patch, "
                "monitor and replace, and links between the two that have "
                "to be engineered. The accelerator being inside the "
                "processor removes one more part from that list. Dell "
                "calls the result the first single-server solution for "
                "Cloud RAN, by its own analysis."
            ),
            (
                "The sum has an edge worth knowing before ordering. It "
                "works with the 72-core part. With the 40-core part the "
                "same site computes to two sleds, and a reseller's copy of "
                "Dell's guide lists the larger parts as not available at "
                "initial launch. Dell publishes no sectors-per-sled "
                "figure, so the capacity of a real site has to come from "
                "the RAN software vendor."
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
            (
                "The XR8000r chassis holds two half-width sleds and powers "
                "both from one pair of supplies. If the DU takes one bay, "
                "the other is free. Dell's blog gives the pairing: Cloud "
                "RAN on an XR8720t, edge and AI applications on an "
                "XR8620t, in the same chassis."
            ),
            (
                "This is what consolidation buys in practice. A site that "
                "needed both bays for the radio network had no room for "
                "anything else without a second chassis, a second power "
                "feed and more cabinet space. A stadium, a port or a "
                "factory with a private 5G network can instead put video "
                "analytics or a local application next to the DU, on the "
                "same batteries."
            ),
            (
                "The second sled here is represented by the flexible "
                "build, which has the PCIe slots an inference card would "
                "need. Dell's release says GPU support is possible on "
                "request, so treat any particular card as something to "
                "confirm. The two sleds share 1,400 W supplies; the "
                "trace's sled settles near 430 W (illustrative)."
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
            (
                "A rural rollout is limited by visits. Each site is a "
                "cabinet by a road, hot in summer and below freezing in "
                "winter, an hour or more from the nearest technician. The "
                "sled's rating is why it can live there: -5 to 55 degrees "
                "C, NEBS Level 3 and GR-3108 Class 1 by Dell's account, "
                "and down to -20 with the heater option described in a "
                "reseller's copy of Dell's guide."
            ),
            (
                "The bring-up in the trace is what an installer leaves "
                "behind. They seat the sled, connect DC, fibre and the "
                "management port, and go. iDRAC wakes on standby power, "
                "and from then on the boot, the software install, the "
                "timing lock and the first carrier are done from the "
                "operations centre. Vodafone's statement in Dell's "
                "release calls this a zero-touch, highly automated "
                "approach."
            ),
            (
                "Rural sites are smaller, so this build uses the 40-core "
                "processor, the one the reseller's guide lists as the "
                "launch part, and a single eight-port card. Timing comes "
                "from GNSS, because rural transport links often cannot "
                "carry accurate time. The quantities are representative."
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
]
