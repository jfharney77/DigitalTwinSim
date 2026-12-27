"""Workstation-anatomy data: the Dell Pro Precision 9 T2, drawn as a power map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical map of where power goes, not a photograph of the chassis.

Read it bottom to top. Along the bottom sit the wall inlet and the power
supply. Above them runs one band, the 12 V distribution, and above that the
parts that draw from it: the processor under its cooler, memory, storage and
the board in the middle, and on the right two card positions of equal size
with the graphics power cables beneath them. Geometry lessons, pinned by
tests: the supply lies under everything it feeds; the rail is the only shape
that spans every consumer; the two card positions are the same size and
stand side by side, because the question the twin asks is what may go in the
second one; and one cable strip runs under both.
"""

from __future__ import annotations

from .budget import AMD_W7400, DELL_US, NVIDIA_A1000, NVIDIA_A400, NVIDIA_A800, NVIDIA_DESKTOP, NVIDIA_MAX_Q, REST_W
from .engine import BIG_CARD_W, CPU_W, PAIR_CARD_W, RATING_W
from .leveling import L
from .models import Photo, SourceLink, Stat, TowerAnatomy, TowerRegion

DELL_CA = "https://www.dell.com/en-ca/shop/desktop-computers/dell-pro-precision-9-t2-desktop/spd/dell-pro-precision-pw9t2260-desktop"

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell, Intel or NVIDIA product image.
TOWER_ILLO = Photo(
    url="/precision-9-t2-power-map.svg",
    caption=(
        "A Xeon tower's power budget, schematically: one supply, one 12 V "
        "distribution, a processor and two graphics card positions drawing "
        "from it."
    ),
    credit="Schematic illustration by this project — not a Dell, Intel or NVIDIA product image",
)

ONE_CARD_W = CPU_W + BIG_CARD_W + REST_W            # 990
TWO_BIG_W = CPU_W + 2 * BIG_CARD_W + REST_W         # 1590
PAIR_W = CPU_W + 2 * PAIR_CARD_W + REST_W           # 990
BARE_TWO_BIG_W = CPU_W + 2 * BIG_CARD_W             # 1450

ANATOMY = TowerAnatomy(
    id="pro-precision-9-t2",
    name="Dell Pro Precision 9 T2 · Xeon tower workstation",
    vendor="Dell Technologies",
    form_factor="Tower, 387.0 × 187.7 × 438.0 mm, 11.6 to 21.8 kg",
    generation="Intel Xeon 600-series (Dell's page: Intel Xeon 6), single socket",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a tower computer for heavy professional work: rendering, "
            "simulation, training AI models. It has one large processor, an "
            "Intel Xeon, and room for up to three graphics cards. Every part "
            "runs on electricity from one box inside the case, the power "
            "supply, and that box can only give so much. Dell offers three "
            f"sizes: 500, 750 and {RATING_W:,} watts. Here is the interesting "
            "part. Dell's order page lists every combination of graphics "
            "cards it will build. Its most powerful card, the RTX PRO 6000, "
            "is listed at 600 watts, and you can order one. You cannot order "
            "two. You can order two of a half-power version of the same "
            "card, called Max-Q, at 300 watts each. Add up the watts and you "
            "can see a reason: the biggest processor at 250 watts plus two "
            f"600 watt cards is {BARE_TWO_BIG_W:,} watts, which leaves only "
            f"{RATING_W - BARE_TWO_BIG_W} watts of the largest supply for "
            "everything else in the machine. Two Max-Q cards come to the "
            "same total as one big card. Dell does not say this is its "
            "reason, and there may be others. The twin does the sum, shows "
            "where it comes from, and marks its own guesses."
        ),
        plain=(
            "The Dell Pro Precision 9 T2 is a single-socket Intel Xeon tower "
            "workstation with five PCIe slots and a power supply chosen at "
            f"purchase: 500 W, 750 W (the default) or {RATING_W:,} W. Dell's "
            "graphics list names every single card, pair and triple it will "
            "build. The RTX PRO 6000 Blackwell is listed as 600W and only as "
            "a single card; the pair Dell lists is the Max-Q version at 300W "
            "each. The arithmetic gives a reason. With the 250 W Xeon 658X "
            f"and a {REST_W} W allowance for everything else (this twin's "
            f"estimate), two 600 W cards add up to {TWO_BIG_W:,} W, more "
            f"than the largest supply, while two Max-Q cards add up to "
            f"{PAIR_W} W, the same as one 600 W card. The twin plays that "
            "comparison as a trace and repeats the sum for all twenty listed "
            "options. Dell does not state its rule, so the supply is shown "
            "to be enough to explain the list, not proved to be the cause."
        ),
        standard=(
            "The Dell Pro Precision 9 T2 (model PW9T2260) is Dell's "
            "single-socket Xeon tower: Intel Xeon 600-series processors from "
            "the 12-core Xeon 634 (150 W on Dell's list) to the 24-core Xeon "
            "658X (250 W), DDR5 registered ECC memory in listed "
            "configurations up to 4 × 256 GB, five PCIe slots (one Gen5 x16, "
            "one Gen4 x16), and a supply chosen on the order form: 500 W, "
            f"750 W (default) or {RATING_W:,} W. On Dell's US page on "
            "2026-12-18 it started at $4,124.00, and the 1,500 W supply was "
            "a $40.00 step up from the 750 W. The one idea here is that the "
            "option list is evidence for a power limit. Dell lists the RTX "
            "PRO 6000 Blackwell (600W) as a single card and never as a pair; "
            "the pair it lists is the RTX PRO 6000 Blackwell Max-Q (300W). "
            f"The sum: {CPU_W} + 2 × {BIG_CARD_W} = {BARE_TWO_BIG_W:,} W for "
            "the processor and two 600 W cards, leaving "
            f"{RATING_W - BARE_TWO_BIG_W} W of the largest supply for "
            f"memory, drives, board and fans; with this twin's {REST_W} W "
            f"allowance for those, {TWO_BIG_W:,} W. Two Max-Q cards make "
            f"{PAIR_W} W, the same as one 600 W card, and no option on the "
            "list holds more than 600 W of cards. The limits of the claim "
            "are stated where they bite: the allowance is an estimate, the "
            "sum with the 150 W processor falls 10 W inside the rating, and "
            "Dell does not publish its rule, so slots, cabling or airflow "
            "may also decide. How it differs from the Pro Max Tower T2 twin: "
            "that one sizes one card against four supplies and tracks "
            "efficiency; this one holds the supply fixed and reads the "
            "multi-card menu against it."
        ),
        technical=(
            "PW9T2260: one Xeon 600-series socket (150 to 250 W on Dell's "
            "list), DDR5 RDIMM ECC to 4 x 256 GB listed, PCIe: Gen5 x4, Gen5 "
            "x16, Gen4 x8 (x4 electrical), Gen4 x16, Gen4 x8; 3 x M.2 2280 "
            f"Gen5; supplies 500 / 750 (default) / {RATING_W} W. Two ledgers "
            "per step: running dc = cpu + cardA + cardB + rest, over "
            "constrained to 0; paper = listed maxima + rest allowance "
            f"({REST_W} W, estimate). Paper: 1 x 600 W = {ONE_CARD_W} W; "
            f"2 x 600 W = {TWO_BIG_W} W (unlisted, over by "
            f"{TWO_BIG_W - RATING_W}); 2 x 300 W = {PAIR_W} W (listed). "
            "menu_check: 20 listed options, max card sum 600 W, all fit "
            f"{RATING_W} W. Not modelled: connectors, slot spacing, airflow, "
            "transients, supply efficiency, turbo above listed watts."
        ),
        expert=(
            f"PW9T2260, Xeon 600, PSU 500/750/{RATING_W} W. Menu: 600 W card "
            f"single only; pairs at 300 W. 658X + 2 x 600 = {BARE_TWO_BIG_W} "
            f"W bare, {TWO_BIG_W} W with {REST_W} W rest (est.): over. "
            f"2 x Max-Q = {PAIR_W} W."
        ),
    ),
    regions=[
        TowerRegion(
            id="cpu-cooler", kind="cooling", label="CPU cooler",
            x=4, y=4, w=20, h=8,
            description=(
                "The processor's heat sink and fans. Every watt the processor "
                "draws leaves as heat here. Dell's page does not give the "
                "cooler's capacity, and the fans' own draw is inside this "
                "twin's allowance for the rest of the machine."
            ),
        ),
        TowerRegion(
            id="cpu", kind="cpu", label="Xeon 658X · 250 W listed",
            x=4, y=14, w=20, h=25,
            description=(
                "One Intel Xeon 600-series processor. Dell's list runs from "
                "the Xeon 634 (12 cores, 150 W) through the 636 (12 cores, "
                "170 W), 638 (16 cores, 180 W), 654 (18 cores, 200 W) and 656 "
                "(20 cores, 210 W) to the Xeon 658X (24 cores, 144 MB cache, "
                "up to 4.9 GHz, 250 W), which is the one drawn. The watts "
                "are the figures Dell prints beside each part. The twin "
                "counts the processor at that figure when it works; Intel's "
                "turbo limits above it were not read and are not modelled."
            ),
        ),
        TowerRegion(
            id="ddr5", kind="memory", label="DDR5 RDIMM",
            x=26, y=14, w=9, h=11,
            description=(
                "DDR5 registered memory with error correction (RDIMM, ECC), "
                "listed at up to 5600 or 6400 MT/s. Dell's configurations run "
                "from one 16 GB module to four 256 GB modules (1 TB), and "
                "none uses more than four modules. The page does not state "
                "the slot count. Memory is part of the allowance for the "
                "rest; a build with four large modules draws more of it "
                "than one with a single module."
            ),
        ),
        TowerRegion(
            id="nvme", kind="storage", label="M.2 NVMe",
            x=37, y=14, w=9, h=11,
            description=(
                "Three internal M.2 2280 slots for PCIe Gen5 NVMe drives, two "
                "internal 3.5-inch SATA bays, and an optional front bay for "
                "two more NVMe drives or one 3.5-inch drive. Drives are a "
                "small term, a few watts each when busy, and they sit in the "
                "allowance for the rest."
            ),
        ),
        TowerRegion(
            id="board", kind="board", label="Board · fans · ports",
            x=26, y=27, w=20, h=12,
            description=(
                "The motherboard, its voltage regulators, the chassis fans, "
                "the ports and anything plugged into them. With memory and "
                f"drives this is the ledger's last term. The twin allows "
                f"{REST_W} W for all of it at load. That figure is an "
                "estimate, the same for every build, and it moves every "
                "total, so the page also shows each result without it."
            ),
        ),
        TowerRegion(
            id="card-a", kind="gpu", label="Card position 1",
            x=48, y=14, w=23, h=25,
            description=(
                "The first graphics card. Dell lists five PCIe slots: Slot 1 "
                "Gen5 x4, Slot 2 Gen5 x16, Slot 3 Gen4 x8 (x4 electrical), "
                "Slot 4 Gen4 x16 and Slot 5 Gen4 x8, all full height. The "
                "largest single card on the list is NVIDIA's RTX PRO 6000 "
                "Blackwell, printed as (600W) with 96 GB of memory. The "
                "page does not say which slot a card occupies, so this "
                "drawing shows positions, not slot numbers."
            ),
        ),
        TowerRegion(
            id="card-b", kind="gpu", label="Card position 2",
            x=73, y=14, w=23, h=25,
            description=(
                "The second graphics card, when the order has one. Dell "
                "lists pairs of the RTX A400, Radeon Pro W7400, RTX A1000 "
                "and RTX PRO 2000, 4000, 4500 and 5000 Blackwell, and one "
                "pair of the RTX PRO 6000: the Max-Q version, printed as "
                "(300W). It lists two triples, of the RTX A1000 and the RTX "
                "PRO 4000 Blackwell; a third position is not drawn. It "
                "lists no pair of the 600 W card. Every listed option's "
                "cards add up to 600 W or less by their makers' maximum "
                "power figures."
            ),
        ),
        TowerRegion(
            id="gpu-cables", kind="aux", label="Graphics power cables",
            x=48, y=39.6, w=48, h=3.8,
            description=(
                "Cables that run from the supply straight to the cards. A "
                "PCIe slot can deliver up to 75 W, so any card above that "
                "takes the difference through these. Dell's build list "
                "names a \"Graphic cable, Dual 6+2 Pin\"; the page does not "
                "say how many graphics connectors each supply has or how a "
                "600 W card is cabled. Connector count may be a second "
                "limit on the menu beside the watt sum, and the twin does "
                "not model it."
            ),
        ),
        TowerRegion(
            id="rail-12v", kind="rail", label="12 V distribution · one budget",
            x=4, y=44, w=92, h=4,
            description=(
                "The supply's 12 V output, drawn as one band under every "
                "part because the budget is one number: a watt taken by one "
                "card is a watt the other card, the processor and the rest "
                "cannot have. A real supply splits this output into rails "
                "with their own limits; the pages read give none for this "
                "tower, and the twin models the total only."
            ),
        ),
        TowerRegion(
            id="ac-inlet", kind="wall", label="AC inlet",
            x=4, y=50, w=14, h=8,
            description=(
                "Where the wall's power comes in. Dell's US build lists a "
                "C13 power cord rated 125 V and 13 A. The supply's "
                "efficiency rating and input current are not on the pages "
                "read, so this twin states no wall-side watts."
            ),
        ),
        TowerRegion(
            id="psu", kind="supply", label="Power supply · 1,500 W rated",
            x=20, y=50, w=76, h=8,
            description=(
                "The power supply converts the wall's AC into the DC the "
                "parts use, and its rating is the most it is meant to "
                "deliver. Dell lists three under Base Options: 750 W "
                "(selected by default), 1,500 W and 500 W. On the US page "
                "on 2026-12-18 the 1,500 W unit was $40.00 more than the "
                "750 W. The build list also carries a regulatory label "
                "named for the supply and a front fan \"for 500W chassis\", "
                "which is why the twin treats the supply as chosen at "
                "purchase. The bar inside it during playback is the "
                "running machine's load against the rating."
            ),
        ),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro Precision 9 T2 (PW9T2260)"),
        Stat(label="Sold as", value="Add to Cart on Dell's US and Canadian pages, 2026-12-18; from $4,124.00 (US)"),
        Stat(label="Processor", value="One Intel Xeon 600-series: Xeon 634 (12 cores, 150 W) to Xeon 658X (24 cores, 250 W), watts as Dell lists them"),
        Stat(label="Memory", value="DDR5 RDIMM ECC, 5600 or 6400 MT/s; listed from 1 × 16 GB to 4 × 256 GB (1 TB)"),
        Stat(label="PCIe slots", value="5 full height: Gen5 x4, Gen5 x16, Gen4 x8 (x4 electrical), Gen4 x16, Gen4 x8"),
        Stat(label="Storage", value="3 × M.2 2280 Gen5 NVMe, 2 × 3.5-inch SATA internal, optional front bay"),
        Stat(label="Power supplies", value="500 W, 750 W (default), 1,500 W; the 1,500 W is $40.00 over the 750 W on the US page"),
        Stat(label="Largest single card", value="NVIDIA RTX PRO 6000 Blackwell, listed as (600W), 96 GB"),
        Stat(label="Largest listed pair", value="2 × RTX PRO 6000 Blackwell Max-Q, listed as (300W) each; also 2 × RTX PRO 5000 Blackwell (300 W each, NVIDIA)"),
        Stat(label="Not listed", value="Any pair of the 600 W card"),
        Stat(label="Sum, one 600 W card", value=f"{CPU_W} + {BIG_CARD_W} + {REST_W} = {ONE_CARD_W} W (the {REST_W} W is this twin's estimate)"),
        Stat(label="Sum, two 600 W cards", value=f"{CPU_W} + {2 * BIG_CARD_W:,} + {REST_W} = {TWO_BIG_W:,} W; {BARE_TWO_BIG_W:,} W without the estimate"),
        Stat(label="Sum, two Max-Q cards", value=f"{CPU_W} + {2 * PAIR_CARD_W} + {REST_W} = {PAIR_W} W"),
    ],
    photo=TOWER_ILLO,
    sources=[
        SourceLink(
            label="Dell US — Pro Precision 9 T2 (PW9T2260) product page: price, processors with watts, supplies, graphics list, slots, dimensions (read 2026-12-18)",
            url=DELL_US,
        ),
        SourceLink(
            label="Dell Canada — the same product page: the same supplies and graphics list (read 2026-12-18)",
            url=DELL_CA,
        ),
        SourceLink(
            label="NVIDIA — RTX PRO desktop GPUs: maximum power 600 W, 300 W, 200 W, 145 W and 70 W across the Blackwell cards (read 2026-12-18)",
            url=NVIDIA_DESKTOP,
        ),
        SourceLink(
            label="NVIDIA — RTX PRO 6000 Blackwell Max-Q: 300 W, built for several cards in one system (read 2026-12-18)",
            url=NVIDIA_MAX_Q,
        ),
        SourceLink(
            label="NVIDIA — RTX A1000: maximum power 50 W (read 2026-12-18)",
            url=NVIDIA_A1000,
        ),
        SourceLink(
            label="NVIDIA — RTX A400: maximum power 50 W (read 2026-12-18)",
            url=NVIDIA_A400,
        ),
        SourceLink(
            label="NVIDIA — A800 40GB Active: maximum power 240 W (read 2026-12-18)",
            url=NVIDIA_A800,
        ),
        SourceLink(
            label="AMD — Radeon Pro W7400: total board power 55 W (read 2026-12-18)",
            url=AMD_W7400,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
BUDGET_INTRO_TITLE = L(
    novice="Why you can order the biggest graphics card once but not twice",
    plain="One supply, two card positions: what Dell's list offers and what the watts add up to",
    standard="The option list as evidence: one 600 W card, or two at 300 W, against a 1,500 W supply",
    technical="PW9T2260 power ledger: running load and paper sums for 1 x 600 W, 2 x 600 W and 2 x 300 W",
    expert="Precision 9 T2: menu vs PSU sum",
)

BUDGET_INTRO = L(
    novice=(
        "Every part in this tower runs from one power supply, and the "
        f"largest one Dell sells for it gives {RATING_W:,} watts. Watch a "
        "machine with one big graphics card run an evening's job. Then its "
        "owner wants a second card, and we do the sum on paper two ways. "
        "Two of the big 600 watt cards come to more than the supply can "
        "give, and Dell's order page does not offer that. Two of the 300 "
        "watt version come to exactly what one big card used, and Dell's "
        "page does offer that. The tables beside the drawing do the same "
        "sum for every choice on Dell's list. One number in every sum is "
        "this twin's own guess, and it is marked wherever it appears."
    ),
    plain=(
        f"This tower has one power supply, {RATING_W:,} W here, and two "
        "positions for large graphics cards. The trace runs a render on one "
        "600 W card, then weighs a second card on paper: two 600 W cards "
        f"sum to {TWO_BIG_W:,} W and are not on Dell's list; two 300 W "
        f"Max-Q cards sum to {PAIR_W} W and are. Then the pair runs the "
        "same job. The page shows two sums at every step, what the machine "
        "draws and what the build being weighed adds up to, and tables "
        "that repeat the sum for every listed option. Processor, card and "
        f"supply figures are Dell's, NVIDIA's or AMD's; the {REST_W} W for "
        "everything else is an estimate."
    ),
    standard=(
        "A tower's supply is chosen on the order form, and Dell's graphics "
        "list then tells you what that supply is expected to carry. This "
        f"trace takes a Pro Precision 9 T2 with the {RATING_W:,} W supply "
        "and a Xeon 658X through an evening's render on one RTX PRO 6000 "
        f"({ONE_CARD_W} W), puts two candidate second-card builds on a "
        f"paper ledger (two 600 W cards: {TWO_BIG_W:,} W, not listed; two "
        f"Max-Q cards: {PAIR_W} W, listed), and runs the listed pair. The "
        "running load never passes the rating. The paper sum passes it "
        "once, for the one build missing from the menu. Listed watts are "
        f"Dell's, NVIDIA's and AMD's, read 2026-12-18; the {REST_W} W "
        "allowance, idle figures and timings are this twin's estimates, "
        "and Dell does not state why the pair is missing."
    ),
    technical=(
        f"{RATING_W} W / Xeon 658X. Nine steps: off, idle, render on 1 x "
        f"600 W ({ONE_CARD_W} W, 66%), ask, paper 2 x 600 W ({TWO_BIG_W} W, "
        f"over {TWO_BIG_W - RATING_W}, unlisted), paper 2 x 300 W ({PAIR_W} "
        "W, listed), pair idle, pair render, done. dc = cpu + cardA + "
        "cardB + rest; overBudgetWatts = 0 on every step; paperOverWatts > "
        "0 on exactly one. why[], menu[] and secondCard[] repeat the sum."
    ),
    expert=(
        f"1 x 600 W: {ONE_CARD_W} W. Paper 2 x 600 W: {TWO_BIG_W} W, "
        f"unlisted. 2 x 300 W: {PAIR_W} W, listed. Running over = 0."
    ),
)


# --- Flow paths ------------------------------------------------------------
# Where the power travels on this drawing: DC out of the supply onto the
# 12 V rail, and from the rail up to the processor, to each card position
# through the cable strip, and to everything else. Each line reads its own
# trace field; lines run beside the region labels, never across them.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_RAIL_TOP = _R["rail-12v"].y
_POWER = dict(kind="power", unit="W")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="dc", label="DC out of the supply", rate_field="dc_watts", **_POWER,
        points=[
            (_R["psu"].x + 2, _R["psu"].y),
            (_R["psu"].x + 2, _RAIL_TOP + 0.4),
        ],
    ),
    FlowPath(
        id="to-cpu", label="Power to the processor", rate_field="cpu_watts", **_POWER,
        points=[(_R["cpu"].x + 2, _RAIL_TOP), (_R["cpu"].x + 2, _R["cpu"].y + _R["cpu"].h - 3)],
    ),
    FlowPath(
        id="to-rest", label="Power to everything else", rate_field="rest_watts", **_POWER,
        points=[(_R["board"].x + 2, _RAIL_TOP), (_R["board"].x + 2, _R["board"].y + _R["board"].h - 2)],
    ),
    FlowPath(
        id="to-card-a", label="Power to card position 1", rate_field="card_a_watts", **_POWER,
        points=[(_R["card-a"].x + 1.2, _RAIL_TOP), (_R["card-a"].x + 1.2, _R["card-a"].y + _R["card-a"].h - 3)],
    ),
    FlowPath(
        id="to-card-b", label="Power to card position 2", rate_field="card_b_watts", **_POWER,
        points=[
            (_R["card-b"].x + _R["card-b"].w - 1.2, _RAIL_TOP),
            (_R["card-b"].x + _R["card-b"].w - 1.2, _R["card-b"].y + _R["card-b"].h - 3),
        ],
    ),
]})
