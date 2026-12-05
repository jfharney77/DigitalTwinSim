"""Use cases for the PowerEdge R9825 twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``; the deployments, quantities and outcomes are representative,
not reported customer builds, and every wattage is illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="retire-a-virtualization-row",
        title="Retiring a row of thirteen virtualization hosts",
        summary=(
            "The project the trace follows, built the way a site would "
            "actually buy it: with a second server."
        ),
        narrative=[
            L(
                standard=(
                    "A mid-sized company runs its virtual machines on thirteen "
                    "two-socket servers bought around 2018. They are out of "
                    "warranty, each has 32 cores, and together they fill 26 "
                    "rack units and draw about 5.2 kW. The sum for replacing "
                    "them is short: 416 cores against the 512 in one R9825, "
                    "counting a new core as no better than an old one."
                ),
                novice=(
                    "A mid-sized company runs its virtual machines, computers "
                    "that exist as software, on thirteen real servers it bought "
                    "around 2018. Their warranty has ended. Each has two "
                    "processors and 32 cores, and together they take up 26 units "
                    "of rack height and draw about 5.2 kW. The sum for replacing "
                    "them is short. The old row has 416 cores and one R9825 has "
                    "512, even when a new core is counted as no better than an "
                    "old one."
                ),
                expert=(
                    "Thirteen two-socket servers from about 2018, out of "
                    "warranty: 32 cores each, 26U, about 5.2 kW. 416 cores "
                    "against 512 in one R9825 at one-for-one."
                ),
            ),
            L(
                standard=(
                    "The build sheet has two servers, not one. A single host "
                    "carrying 104 workloads is a single point of failure, so "
                    "the second R9825 exists to let the first be patched or "
                    "to take over if it fails. Each gets registered memory "
                    "for capacity, because the old row's memory adds up to "
                    "about 5 TB and that, not the core count, is what sets "
                    "the size of the order. Local drives are few; the virtual "
                    "machines' disks stay on the shared array."
                ),
                novice=(
                    "The order is for two servers, not one. If a single machine "
                    "carried all 104 workloads, any fault in it would stop "
                    "everything. The second R9825 is there so the first can be "
                    "taken down for updates, and to take over if the first one "
                    "fails. Each gets the ordinary kind of memory module, chosen "
                    "because it offers the most capacity. The old row's memory "
                    "adds up to about 5 TB, and it is that figure, more than the "
                    "number of cores, that decides how big the order is. Few "
                    "drives are fitted inside the servers, because the virtual "
                    "machines' disks stay on a separate storage system shared "
                    "between them."
                ),
                expert=(
                    "Two hosts: one carrying 104 workloads is a single point of "
                    "failure. RDIMMs for capacity, since the old row's roughly 5 "
                    "TB of memory sizes the order, not the cores. Few local "
                    "drives; VM disks stay on the shared array."
                ),
            ),
            L(
                standard=(
                    "The work is the move. The old hosts are Intel and the "
                    "new ones AMD, so every virtual machine restarts once, in "
                    "a window agreed with its owner. The trace's order is the "
                    "one to follow: a pilot, then waves, then a week with the "
                    "old row drained but powered, and only then the power-off. "
                    "Power and rack space both get worse before they get "
                    "better, and the plan has to allow for that."
                ),
                novice=(
                    "Most of the effort is in the move itself. The old servers "
                    "have Intel processors and the new ones AMD, and a running "
                    "virtual machine cannot be carried from one make to the "
                    "other. So each one is restarted once, at a time agreed with "
                    "whoever owns it. The order shown in the trace is the one to "
                    "follow. Move a small trial group first. Then move the rest "
                    "in batches. Then leave the emptied old servers switched on "
                    "for a week in case anything has to go back. Only after that, "
                    "switch them off. While old and new are both running, "
                    "electricity use and rack space go up before they come down, "
                    "and the plan has to leave room for that."
                ),
                expert=(
                    "Intel to AMD, so one restart per VM in an agreed window. "
                    "Pilot, waves, a week with the old row drained but powered, "
                    "then power-off. Power and rack space rise before they fall "
                    "and the plan must cover the overlap."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="r9825", qty=2,
                rationale="Two, so either can carry all 416 committed cores while the other is down.",
            ),
            UseCaseItem(
                category_id="processors", option_id="two-processors", qty=2,
                rationale="512 cores per server is what makes one server enough for the row.",
            ),
            UseCaseItem(
                category_id="memory", option_id="rdimm", qty=2,
                rationale="Capacity over bandwidth: the row's memory has to fit in one server.",
            ),
            UseCaseItem(
                category_id="storage", option_id="e3s-16", qty=2,
                rationale="A few local drives; virtual-machine disks stay on shared storage.",
            ),
            UseCaseItem(
                category_id="storage", option_id="boss", qty=2,
                rationale="A mirrored boot device, since one hypervisor install now backs everything.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="air", qty=2,
                rationale="Goes into the existing air-cooled rack with no facility work.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-3200", qty=4,
                rationale="Each server's loaded draw fits inside one supply, so each pair is redundant.",
            ),
            UseCaseItem(
                category_id="old-row", option_id="mid-range-row", qty=13,
                rationale="The servers being retired: 32 cores each, 416 in all.",
            ),
            UseCaseItem(
                category_id="migration", option_id="cold-migration", qty=104,
                rationale="Intel to AMD: one planned restart per workload.",
            ),
            UseCaseItem(
                category_id="availability", option_id="n-plus-one", qty=1,
                rationale="The honest ratio is 13 to 2.",
            ),
        ],
        outcomes=[
            Stat(label="Servers", value="13 retired, 2 installed"),
            Stat(label="Rack units", value="26U to 6U"),
            Stat(label="Power", value="About 5.2 kW to about 2.5 kW (illustrative)"),
            Stat(label="Planned restarts", value="104, one per workload"),
            Stat(label="Workloads stranded", value="0"),
        ],
    ),
    UseCase(
        id="air-cooled-hall-at-its-limit",
        title="A data hall that is out of power and cannot add liquid",
        summary=(
            "Growth without a building project: the space and watts come "
            "from the servers already there."
        ),
        narrative=[
            L(
                standard=(
                    "A colocation tenant has a cage of ten racks, each fed for "
                    "about 10 kW and cooled by air. The cage is full and the "
                    "landlord has no more power to sell. New projects need "
                    "capacity, and the only place to find it is inside the "
                    "racks already paid for."
                ),
                novice=(
                    "A company rents a caged area in someone else's data centre, "
                    "with ten racks in it. Each rack is supplied with about 10 kW "
                    "of electricity and is cooled by air. The cage is full, and "
                    "the landlord has no more electricity to sell. New projects "
                    "still need computing capacity. The only place left to find "
                    "it is inside the racks the company is already paying for."
                ),
                expert=(
                    "A colocation cage of ten air-cooled racks at about 10 kW "
                    "each, full, with no more power for sale. New capacity has to "
                    "come from inside the existing racks."
                ),
            ),
            L(
                standard=(
                    "This is the case Dell's announcement speaks to when it "
                    "says the R9825 and R9815 need no liquid cooling and no "
                    "retrofit. Each rack's oldest servers are consolidated "
                    "onto a pair of R9825s. By the twin's illustrative "
                    "figures a row of thirteen frees about 2.7 kW and 20 rack "
                    "units after allowing for the second server, and the "
                    "freed power is what the new projects run on."
                ),
                novice=(
                    "This is the situation Dell has in mind when its announcement "
                    "says the R9825 and R9815 need no liquid cooling and no "
                    "changes to the building. In each rack, the oldest servers "
                    "are replaced by a pair of R9825s. Using the twin's example "
                    "figures, replacing a row of thirteen frees about 2.7 kW of "
                    "electricity and 20 units of rack height, after counting the "
                    "second new server. The new projects run on the electricity "
                    "that has been freed."
                ),
                expert=(
                    "Dell's no-liquid, no-retrofit claim applied: each rack's "
                    "oldest servers consolidate onto a pair of R9825s. By the "
                    "twin's illustrative figures a row of thirteen frees about "
                    "2.7 kW and 20U net of the second server."
                ),
            ),
            L(
                standard=(
                    "The same processors are available in the M9825, which "
                    "packs far more cores into a rack by cooling them with "
                    "liquid. That is the better answer for a new hall and no "
                    "answer at all for this one, which has no coolant loop "
                    "and no way to add one. The limit to watch here is the "
                    "overlap: during the move each rack draws more than it "
                    "did before, so the racks are done one at a time."
                ),
                novice=(
                    "The same processors can also be bought in the M9825, which "
                    "fits far more cores into a rack by cooling them with liquid. "
                    "For a newly built hall that is the better choice. For this "
                    "one it is no choice at all, because the building has no "
                    "liquid cooling pipes and no way of adding them. The thing to "
                    "watch here is the overlap. While a rack's work is being "
                    "moved, old and new servers are running together and the rack "
                    "draws more electricity than before. So the racks are done "
                    "one at a time."
                ),
                expert=(
                    "The M9825 packs more of the same cores per rack with liquid: "
                    "right for a new hall, impossible here with no coolant loop. "
                    "The constraint is overlap draw during the move, so racks go "
                    "one at a time."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="r9825", qty=20,
                rationale="A pair per rack, replacing the oldest servers in it.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="air", qty=20,
                rationale="The hall has no coolant loop; air is the only option.",
            ),
            UseCaseItem(
                category_id="power", option_id="psu-2400", qty=40,
                rationale="Sized to the load, on the rack's existing feeds.",
            ),
            UseCaseItem(
                category_id="expansion", option_id="pcie-gen6", qty=20,
                rationale="Network cards sized for a whole row's traffic through one server.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac", qty=20,
                rationale="Twenty controllers to patch where there were 130.",
            ),
            UseCaseItem(
                category_id="availability", option_id="n-plus-one", qty=10,
                rationale="Each rack keeps a second server for failover.",
            ),
        ],
        outcomes=[
            Stat(label="Per rack", value="13 old servers to 2 new"),
            Stat(label="Power freed per rack", value="About 2.7 kW (illustrative)"),
            Stat(label="Rack units freed per rack", value="20"),
            Stat(label="Facility changes", value="None"),
        ],
    ),
    UseCase(
        id="database-licensed-per-core",
        title="A database estate licensed per core",
        summary=(
            "Where the core count is the bill, consolidation is a "
            "different sum and the smaller server may be the right one."
        ),
        narrative=[
            L(
                standard=(
                    "A finance team runs a commercial database licensed per "
                    "processor core. Its eight old database servers are due "
                    "for replacement. Hardware is the small number on the "
                    "quote; the licences are the large one, and they are "
                    "counted on cores, not on servers or rack units."
                ),
                novice=(
                    "A finance team uses a database program that it pays for by "
                    "the processor core: the more cores, the higher the fee. Its "
                    "eight old database servers are due to be replaced. On the "
                    "quote, the servers themselves are the small figure. The "
                    "software licences are the large one, and they are counted in "
                    "cores, not in servers or in rack space."
                ),
                expert=(
                    "A per-core licensed commercial database on eight ageing "
                    "servers. Licences, counted on cores, dominate the quote; "
                    "hardware is the small number."
                ),
            ),
            L(
                standard=(
                    "For this buyer a 512-core server is a hazard as much as "
                    "an opportunity. Moving the databases onto it frees rack "
                    "space exactly as the trace shows, but the licence bill "
                    "follows the cores the software can run on, and under "
                    "many licence terms that is every core in the host. The "
                    "one-socket R9815 with a processor of fewer cores is the "
                    "more careful choice. Dell's page gives the maximum, 256, "
                    "and does not list the smaller processors, so the core "
                    "count for this build is left as a question for the "
                    "quote."
                ),
                novice=(
                    "For this buyer, a server with 512 cores is as much a risk as "
                    "a benefit. Moving the databases onto it frees rack space "
                    "just as the trace shows. But the licence fee is based on the "
                    "cores the software is able to run on, and under many licence "
                    "agreements that means every core in the machine, used or "
                    "not. The R9815, with one processor and a model that has "
                    "fewer cores, is the safer choice. Dell's page gives only the "
                    "largest processor, 256 cores, and does not list the smaller "
                    "ones. So the number of cores for this build is left as a "
                    "question to settle when asking for a quote."
                ),
                expert=(
                    "The licence bill follows the cores the software can run on, "
                    "often every core in the host, so 512 cores is a hazard. A "
                    "one-socket R9815 with a lower-core processor is the careful "
                    "build; Dell lists only the 256-core maximum, so the count is "
                    "a question for the quote."
                ),
            ),
            L(
                standard=(
                    "What the new generation does offer a database is memory "
                    "bandwidth and fast drives: MRDIMMs at up to 12,800 MT/s "
                    "and E3.S drives on PCIe Gen6. The R7725 twin shows the "
                    "other way to give a database more memory, with CXL "
                    "cards outside the DIMM slots."
                ),
                novice=(
                    "What the new generation does give a database is faster "
                    "memory and faster drives: the quicker MRDIMM memory modules, "
                    "at up to 12,800 MT/s, and E3.S drives on the PCIe "
                    "Gen6 connection. The R7725 twin shows a different way to "
                    "give a database more memory, using add-in cards of a type "
                    "called CXL that sit outside the normal memory slots."
                ),
                expert=(
                    "The gain for a database is memory bandwidth and fast drives: "
                    "MRDIMMs at up to 12,800 MT/s, E3.S on PCIe Gen6. See R7725 "
                    "for memory added over CXL."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="r9815", qty=2,
                rationale="One socket per host keeps the licensed core count down; two hosts for failover.",
            ),
            UseCaseItem(
                category_id="memory", option_id="mrdimm", qty=2,
                rationale="Bandwidth per core matters more than total capacity here.",
            ),
            UseCaseItem(
                category_id="storage", option_id="e3s-32", qty=2,
                rationale="The database keeps its data on local NVMe.",
            ),
            UseCaseItem(
                category_id="storage", option_id="boss", qty=2,
                rationale="Operating system on its own mirror, apart from the data drives.",
            ),
            UseCaseItem(
                category_id="management", option_id="security", qty=2,
                rationale="Self-encrypting drives with external key management for financial data.",
            ),
            UseCaseItem(
                category_id="migration", option_id="cold-migration", qty=8,
                rationale="Each database moves in its own planned window.",
            ),
            UseCaseItem(
                category_id="availability", option_id="n-plus-one", qty=1,
                rationale="A database host is never bought alone.",
            ),
        ],
        outcomes=[
            Stat(label="Servers", value="8 retired, 2 installed"),
            Stat(label="Rack units", value="16U to 4U"),
            Stat(label="Licensed cores", value="Set by the processor chosen; not published by Dell"),
            Stat(label="What decides the build", value="The licence terms, not the rack"),
        ],
    ),
]
