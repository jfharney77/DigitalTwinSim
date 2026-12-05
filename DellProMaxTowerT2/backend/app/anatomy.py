"""Workstation-anatomy data: the Dell Pro Max Tower T2, drawn as a power map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical map of where power goes, not a photograph of the chassis — favor a
correct mental model over millimetres (project scope guardrail).

Read it bottom to top. Along the bottom sit the wall inlet and the power
supply. Above them runs one band, the 12 V distribution, and above that the
parts that draw from it: the processor under its cooler, memory, storage
and the board in the middle, and the graphics card on the right with its
two feeds beneath it (the slot and the auxiliary cables). Four geometry
lessons, all pinned by tests: the supply lies under everything it feeds;
the rail is the only shape that spans every consumer (one budget, not one
per part); the processor and the graphics card are drawn in proportion to
their published peak watts; and the card's two feeds both run from the rail
to the card, with the cable drawn wider than the slot.
"""

from __future__ import annotations

from .engine import CPU_PEAK_W, GPU_PEAK_W, REST_ALLOWANCE_W
from .leveling import L
from .models import Photo, SourceLink, Stat, TowerAnatomy, TowerRegion

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell, Intel or NVIDIA product image — with an honest
# credit line.
TOWER_ILLO = Photo(
    url="/tower-t2-power-budget.svg",
    caption=(
        "A tower workstation's power budget, schematically: one supply, one "
        "12 V distribution, and the processor, graphics card and everything "
        "else drawing from it."
    ),
    credit="Schematic illustration by this project — not a Dell, Intel or NVIDIA product image",
)

PEAK_DC_W = CPU_PEAK_W + GPU_PEAK_W + REST_ALLOWANCE_W  # 940

ANATOMY = TowerAnatomy(
    id="promax-tower-t2",
    name="Dell Pro Max Tower T2 · fixed tower workstation",
    vendor="Dell Technologies",
    form_factor="Tower, 387.0 × 187.7 × 438.0 mm (32 L), 8.17 to 23 kg",
    generation="Intel Core Ultra 200S (Series 2) on the Intel W880 chipset",
    year=2025,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a tower computer for demanding work: rendering, "
            "engineering, training AI models. Dell used to call this line "
            "Precision, renamed it Dell Pro Max in 2025, and still sells "
            "this model under that name. Inside the case, every part runs on "
            "electricity from one box, the power supply, and that box can "
            "only deliver so much: its rating, in watts. When you order the "
            "machine you choose the supply, from 360 watts up to 1,500. That "
            "choice looks like a detail and is not one. The parts that do "
            "the heavy work, the processor and above all the graphics card, "
            "each have a top power they can draw, and the sum of those has "
            "to stay under the supply's rating. The biggest graphics card "
            "Dell offers here can draw 600 watts by itself, more than the "
            "two smaller supplies can give in total. So the supply decides "
            "which cards the machine can ever run. The drawing shows the "
            "supply along the bottom with everything else standing on it, "
            "and the story counts the watts over budget, which for a "
            "correctly ordered machine is zero the whole time."
        ),
        plain=(
            "The Dell Pro Max Tower T2 is Dell's fixed tower workstation "
            "(the line was called Precision until 2025): one Intel Core "
            "Ultra 200S processor, up to 128 GB of DDR5 memory, PCIe slots "
            "for graphics cards, and a power supply chosen at purchase from "
            "360 W, 500 W or 1,500 W (Dell's US configurator also lists "
            "750 W). The supply's rating is a budget that the processor, "
            "the graphics card and everything else share. The processor can "
            "draw up to 250 W, the largest card Dell lists (NVIDIA's RTX PRO "
            "6000 Blackwell Workstation Edition) up to 600 W, and the rest "
            "of the machine roughly 90 W, so that build needs about 940 W "
            "and only the 1,500 W supply covers it. The same sum against a "
            "360 W supply is 580 W short. The twin keeps that ledger on "
            "every step and counts the watts over budget, which stay at "
            "zero."
        ),
        standard=(
            "The Dell Pro Max Tower T2 (model FCT2250) is Dell's fixed tower "
            "workstation: a 32-litre chassis on Intel's W880 chipset with "
            "one Core Ultra 200S processor (up to the Core Ultra 9 285K), "
            "four DDR5 slots for up to 128 GB, one PCIe Gen5 x16 slot for "
            "graphics, and a power supply fixed at purchase. Dell's spec "
            "sheet lists 360 W, 500 W and 1,500 W units, all 80 PLUS "
            "Platinum; its US configurator also lists 750 W. The one idea "
            "here is the budget that supply sets. Every watt in the box is "
            "DC load on one supply: DC = CPU + GPU + rest, and the sum has "
            "to stay under the rating. Dell says the tower runs a 125 W "
            "processor at 250 W with unlimited turbo duration, and NVIDIA "
            "rates the RTX PRO 6000 Blackwell Workstation Edition at 600 W, "
            "so with an illustrative 90 W for everything else the top build "
            "is a 940 W continuous load: 560 W inside the 1,500 W supply, "
            "190 W over the 750 W, 580 W over the 360 W. That is arithmetic "
            "on published ratings, which is all the twin claims; Dell "
            "publishes no card-versus-supply table for this model. On "
            "naming: the line was Precision until Dell's January 2025 "
            "rebrand to Dell Pro Max; in March 2026 Dell brought the "
            "Precision name back as Dell Pro Precision for new workstations, "
            "and this model is still sold as the Pro Max Tower T2. It is "
            "the conventional opposite of the Pro Max with GB300 twin, "
            "whose CPU and GPU arrive as one package behind one fixed "
            "1,600 W supply: here the parts are separate, chosen from a "
            "menu, and the supply is what bounds the menu."
        ),
        technical=(
            "FCT2250: 32 L tower, Intel W880, one LGA 1851 Core Ultra 200S "
            "(K parts 125 W base / 250 W turbo; Dell states 250 W with "
            "unlimited turbo duration), 4 DDR5 DIMMs to 128 GB, PEG Gen5 "
            "x16 plus three x4 slots, 360 / 500 / 1500 W 80 PLUS Platinum "
            "supplies (750 W also on the US configurator). Asserted per "
            "step: dc = cpu + gpu + rest; headroom = rating - dc; "
            "overBudgetWatts = 0 (model-constrained); wall = dc / eta with "
            "eta pinned to Platinum's 115 V points; no part above its "
            "published limit; the peak is held as the continuous load. "
            "fit(): sum of published maxima plus a 90 W allowance versus "
            "rating; 285K + RTX PRO 6000 WS = 940 W fits only the 1500 W "
            "unit. Geometry pinned: supply under everything, one rail "
            "spanning all consumers, CPU:GPU area = 250:600, two GPU feeds. "
            "Not modelled: per-rail current limits, connector counts, "
            "transients."
        ),
        expert=(
            "FCT2250, W880, Core Ultra 200S, PSU 360/500/(750)/1500 W "
            "Platinum fixed at order. Budget: dc = cpu + gpu + rest <= "
            "rating. 285K at 250 W (unlimited tau, Dell) + RTX PRO 6000 WS "
            "600 W + 90 = 940 W: only the 1500 W unit fits."
        ),
    ),
    regions=[
        TowerRegion(
            id="cpu-cooler", kind="cooling", label="CPU cooler",
            x=4, y=4, w=20, h=8,
            description=(
                "The processor's heat sink and fan. Every watt the processor "
                "draws ends up as heat here, so a processor allowed to hold "
                "250 W needs a cooler sized for 250 W, not for the 125 W on "
                "its label. Dell does not publish the cooler's rated "
                "capacity for this model. The fan's own draw is counted in "
                "the allowance for the rest of the machine."
            ),
        ),
        TowerRegion(
            id="cpu", kind="cpu", label="Core Ultra 9 285K · up to 250 W",
            x=4, y=14, w=20, h=25,
            description=(
                "One Intel Core Ultra 200S desktop processor. The drawn "
                "build has the Core Ultra 9 285K: 24 cores (8 performance, "
                "16 efficient), a Processor Base Power of 125 W and a "
                "Maximum Turbo Power of 250 W (Intel's figures). Dell's "
                "spec sheet says the tower supports a 125 W processor "
                "running at 250 W with unlimited turbo duration, so the "
                "budget has to treat 250 W as a level the processor can "
                "hold, not a spike. The non-K parts are 65 W base with a "
                "182 W (Core Ultra 7 and 9) or 121 W (Core Ultra 5) turbo "
                "limit."
            ),
        ),
        TowerRegion(
            id="ddr5", kind="memory", label="DDR5",
            x=26, y=14, w=9, h=11,
            description=(
                "Four DDR5 slots, up to 128 GB, with or without error "
                "correction (ECC). Dell lists 5600 MT/s with one or two "
                "modules, falling to 4400 MT/s with four 32 GB modules. "
                "Memory is a small term in the power budget: a few watts "
                "per module."
            ),
        ),
        TowerRegion(
            id="nvme", kind="storage", label="M.2 NVMe",
            x=37, y=14, w=9, h=11,
            description=(
                "Three M.2 slots for NVMe solid-state drives (one PCIe "
                "Gen5, two Gen4), up to 4 TB each, plus bays for 3.5-inch "
                "SATA drives. A drive draws a few watts when busy, so "
                "storage barely moves the budget; it is in the drawing "
                "because the job starts by reading from it."
            ),
        ),
        TowerRegion(
            id="board", kind="board", label="Board · fans · ports",
            x=26, y=27, w=20, h=12,
            description=(
                "Everything that is neither the processor nor the graphics "
                "card: the motherboard and its W880 chipset, voltage "
                "regulators, chassis fans, network and USB ports and "
                "whatever is plugged into them. With memory and storage, "
                "this is the third term of the ledger, the rest. The twin "
                "allows 90 W for it at full load, an illustrative figure "
                "used identically for every build so that comparisons "
                "between supplies are like for like."
            ),
        ),
        TowerRegion(
            id="gpu", kind="gpu", label="RTX PRO 6000 Blackwell · up to 600 W",
            x=48, y=14, w=48, h=25,
            description=(
                "The graphics card, in the one PCIe Gen5 x16 slot. The "
                "drawn build has the largest card Dell lists for this "
                "tower, NVIDIA's RTX PRO 6000 Blackwell Workstation "
                "Edition, with a maximum power consumption of 600 W "
                "(NVIDIA's figure). It is drawn 2.4 times the area of the "
                "processor because it can draw 2.4 times the power. Dell's "
                "other options run from 50 W (RTX A1000) through 70 W, "
                "145 W, 200 W and 300 W cards, which is why the supply "
                "choice and the card choice are really one decision."
            ),
        ),
        TowerRegion(
            id="pcie-slot", kind="slot", label="Slot · 75 W",
            x=48, y=39.6, w=16, h=3.8,
            description=(
                "The PCIe x16 slot the card sits in. Besides data, the "
                "slot's contacts carry power, up to 75 W. Cards at or under "
                "that (the 50 W and 70 W options) need nothing else. A "
                "bigger card takes what the slot offers and the rest from "
                "its own cables."
            ),
        ),
        TowerRegion(
            id="gpu-cables", kind="aux", label="Auxiliary graphics cables",
            x=66, y=39.6, w=30, h=3.8,
            description=(
                "Cables that run from the power supply straight to the "
                "graphics card, bypassing the motherboard. Dell's owner's "
                "manual lists one 8-pin graphics connector on the 360 W and "
                "500 W supplies and two 6-pin plus two 8-pin on the 1,500 W "
                "(a 6-pin is rated 75 W, an 8-pin 150 W). The RTX PRO 6000 "
                "takes its power through a 16-pin 12V-2x6 input rated up "
                "to 600 W; how Dell cables that input from this supply is "
                "not published, and the twin does not guess. Connector "
                "count is a second limit on which card a supply can feed, "
                "beside the wattage sum the twin computes."
            ),
        ),
        TowerRegion(
            id="rail-12v", kind="rail", label="12 V distribution · one budget",
            x=4, y=44, w=92, h=4,
            description=(
                "The supply's 12 V outputs, from which every part is fed. "
                "It is drawn as one band under all of them because the "
                "budget is one number: the processor, the card and the rest "
                "draw on the same rating, and a watt spent by one is a watt "
                "the others cannot have. In the real supply the 12 V output "
                "is split into several rails with their own current limits "
                "(Dell's manual lists three per supply); the twin models "
                "the total only."
            ),
        ),
        TowerRegion(
            id="ac-inlet", kind="wall", label="AC inlet",
            x=4, y=50, w=14, h=8,
            description=(
                "Where the wall's alternating current comes in (90 to "
                "264 V). The wall always supplies more than the parts "
                "receive, because the supply loses part of it as heat: "
                "wall power is DC load divided by efficiency. Dell's manual "
                "gives the 1,500 W supply a maximum input current of "
                "13.5 A, which is why a fully loaded one wants a circuit to "
                "itself; the drawn build at its 940 W peak takes a little "
                "over 1 kW from the wall."
            ),
        ),
        TowerRegion(
            id="psu", kind="supply", label="Power supply · 1,500 W rated",
            x=20, y=50, w=76, h=8,
            description=(
                "The power supply unit: it converts AC from the wall into "
                "the DC the parts use, and its rating is the most DC power "
                "it can deliver continuously. Dell's spec sheet lists "
                "360 W, 500 W and 1,500 W options for this tower, all 80 "
                "PLUS Platinum (at least 90%, 92% and 89% efficient at "
                "20%, 50% and 100% load on 115 V); Dell's US configurator "
                "also lists a 750 W unit. It is chosen when the machine is "
                "ordered. The bar inside it during playback is the budget: "
                "the lit share is the DC load, the dark share is headroom."
            ),
        ),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro Max Tower T2 (FCT2250)"),
        Stat(label="Naming", value="Precision line until 2025; sold as Dell Pro Max Tower T2. Dell Pro Precision (March 2026) names newer workstations"),
        Stat(label="Processor", value="Intel Core Ultra 200S, up to Core Ultra 9 285K (125 W base, 250 W turbo)"),
        Stat(label="Sustained CPU power", value="125 W CPU at 250 W, unlimited turbo duration (Dell's claim)"),
        Stat(label="Chipset", value="Intel W880"),
        Stat(label="Memory", value="4 DDR5 DIMMs, up to 128 GB, ECC or non-ECC"),
        Stat(label="Graphics", value="Up to NVIDIA RTX PRO 6000 Blackwell Workstation Edition (600 W)"),
        Stat(label="Slots", value="1 PCIe Gen5 x16; 1 Gen4 x4; 2 Gen3 x4"),
        Stat(label="Storage", value="3 M.2 NVMe (1 Gen5, 2 Gen4) up to 4 TB each; 3.5-inch SATA bays"),
        Stat(label="Power supplies", value="360 W, 500 W, 1,500 W, 80 PLUS Platinum (spec sheet); 750 W also on Dell's US configurator"),
        Stat(label="Peak DC load, drawn build", value=f"{CPU_PEAK_W} + {GPU_PEAK_W} + {REST_ALLOWANCE_W} = {PEAK_DC_W} W (the {REST_ALLOWANCE_W} W is illustrative)"),
    ],
    photo=TOWER_ILLO,
    sources=[
        SourceLink(
            label="Dell — Pro Max Tower T2 (FCT2250) product page: processors, graphics options, supplies",
            url="https://www.dell.com/en-us/shop/cty/pdp/spd/dell-pro-max-fct2250-desktop",
        ),
        SourceLink(
            label="Dell — FCT2250 owner's manual, power ratings (360 / 500 / 1500 W, input current, 12 V rails)",
            url="https://www.dell.com/support/manuals/en-us/dell-pro-max-fct2250-desktop/dell-pro-max-tower-fct2250-owners-manual/power-ratings?guid=guid-9d08002d-dddc-43a3-9e26-279d290da460&lang=en-us",
        ),
        SourceLink(
            label="Dell — FCT2250 owner's manual, power supply connectors (graphics 6-pin and 8-pin per supply)",
            url="https://www.dell.com/support/manuals/en-us/dell-pro-max-fct2250-desktop/dell-pro-max-tower-fct2250-owners-manual/power-supply-connector?guid=guid-dd63dd50-6def-4215-ba73-01c1109947f0&lang=en-us",
        ),
        SourceLink(
            label="Dell spec sheet (reseller mirror) — 32 L chassis, W880, 250 W with unlimited turbo duration, up to 1500 W",
            url="https://assets.grandandtoy.com/assets/Manufacturer-Brochure/10/85/1085901784.pdf",
        ),
        SourceLink(
            label="Intel — Core Ultra 200S desktop processors brief (base power and maximum turbo power)",
            url="https://www.intel.com/content/www/us/en/products/docs/processors/core-ultra/core-ultra-desktop-processors-series-2-brief.html",
        ),
        SourceLink(
            label="Intel ARK — Core Ultra 9 285K (125 W base, 250 W maximum turbo)",
            url="https://www.intel.com/content/www/us/en/products/sku/241060/intel-core-ultra-9-processor-285k-36m-cache-up-to-5-70-ghz/specifications.html",
        ),
        SourceLink(
            label="NVIDIA — professional desktop GPUs (maximum power: RTX PRO 6000 Blackwell 600 W down to RTX A1000 50 W)",
            url="https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/",
        ),
        SourceLink(
            label="80 PLUS programme — certification levels (Platinum, 115 V: 90 / 92 / 89% at 20 / 50 / 100% load)",
            url="https://www.clearesult.com/80plus/program-details",
        ),
        SourceLink(
            label="Dell newsroom — Precision returns as Dell Pro Precision (March 16, 2026)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~03~dell-reimagines-commercial-pcs-with-new-sleek-and-powerful-designs.htm",
        ),
        SourceLink(
            label="Notebookcheck — Dell unveils the Pro Max desktops, including the Tower T2 (March 2025)",
            url="https://www.notebookcheck.net/Dell-unveils-next-gen-professional-Pro-Max-desktops-combines-AI-power-with-eco-friendliness.981642.0.html",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
BUDGET_INTRO_TITLE = L(
    novice="Why the power supply you order decides which graphics cards this tower can ever run",
    plain="One supply, one budget: the processor and the graphics card have to fit under it together",
    standard="The power budget: CPU + GPU + rest against a rating fixed at purchase",
    technical="FCT2250 power ledger: boot, CPU burst, GPU ramp, peak held as continuous load",
    expert="Tower T2 PSU budget trace",
)

BUDGET_INTRO = L(
    novice=(
        "Every part inside this tower runs on electricity from one box, the "
        "power supply, and that box has a limit. Watch the machine start, "
        "sit idle, and then take on a heavy job. First the processor jumps "
        "to its top power, then the graphics card climbs to its own, and "
        "for a moment and then for hours both are flat out together. At "
        "every step the story adds up what the parts are drawing and "
        "compares it with what the supply can give. In this machine the "
        "supply is the largest one Dell offers, so there is always room to "
        "spare and the over-budget counter never leaves zero. The table "
        "beside the counters does the same sum for the smaller supplies, "
        "and there the big graphics card simply does not fit."
    ),
    plain=(
        "This tower has one power supply, rated 1,500 W here, and "
        "everything inside draws on it. The trace powers the machine on, "
        "lets it idle, then runs a long render: the processor goes to "
        "250 W, the graphics card ramps to 600 W, and both stay there for "
        "hours. Each step shows the ledger: processor plus card plus "
        "everything else is the DC load, the rating minus that is "
        "headroom, and the wall draw is the DC load divided by the "
        "supply's efficiency. Over budget stays at zero. The table repeats "
        "the peak sum for the 360 W, 500 W and 750 W supplies with the "
        "cards they can and cannot carry."
    ),
    standard=(
        "A tower's power supply is chosen once, on the order form, and its "
        "rating is the ceiling for everything in the case added together. "
        "This trace takes a Pro Max Tower T2 with the 1,500 W supply, a "
        "Core Ultra 9 285K and an RTX PRO 6000 Blackwell from dark to "
        "hours of rendering, and keeps one ledger on every step: DC = CPU "
        "+ GPU + rest, headroom = rating minus DC, wall = DC divided by "
        "efficiency. The step that matters is the peak, 250 W plus 600 W "
        "plus 90 W, held as a continuous load because Dell lets the "
        "processor hold its turbo power indefinitely. Over budget is zero "
        "throughout. The table shows why that zero was decided at "
        "purchase: the same sum on the smaller supplies is over by "
        "hundreds of watts. Part limits and ratings are published; "
        "per-step watts, the 90 W allowance and timings are illustrative."
    ),
    technical=(
        "1500 W Platinum / 285K / RTX PRO 6000 WS. Ten steps: off, rails "
        "up, POST, boot, idle (~85 W, <6% load), CPU at 250 W MTP, GPU "
        "ramp past the slot's 75 W, peak 940 W DC (63% load, headroom "
        "560 W), the same held for hours (max dwell), done. dc = cpu + gpu "
        "+ rest and overBudgetWatts = 0 on every step; wall = dc / eta. "
        "matrix[] repeats the peak sum per supply."
    ),
    expert=(
        "Boot, idle, CPU 250 W, GPU ramp, 940 W peak held on 1500 W: "
        "headroom 560, over 0. Matrix: same sum on 360/500/750 W."
    ),
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# Where the power travels on this drawing, for the moving markers on the
# budget page: AC into the inlet, DC out of the supply onto the 12 V rail,
# and from the rail up to the processor, the graphics card (through the slot
# and through the auxiliary cables: one flow on two lines) and everything
# else. The geometry follows the regions above; the rates are never stated
# here: each line reads its own trace field. Lines run beside the region
# labels, never across them.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_RAIL_TOP = _R["rail-12v"].y
_POWER = dict(kind="power", unit="W")
_GPU = dict(label="Power to the graphics card", rate_field="gpu_watts", **_POWER)

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="wall", label="AC from the wall", rate_field="wall_watts", **_POWER,
        points=[
            (_R["ac-inlet"].x + 1, _R["ac-inlet"].y + _R["ac-inlet"].h - 1.2),
            (_R["psu"].x - 0.2, _R["ac-inlet"].y + _R["ac-inlet"].h - 1.2),
        ],
    ),
    FlowPath(
        id="dc", label="DC out of the supply", rate_field="dc_watts", **_POWER,
        points=[
            (_R["psu"].x + _R["psu"].w - 4, _R["psu"].y),
            (_R["psu"].x + _R["psu"].w - 4, _RAIL_TOP + 0.4),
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
        id="to-gpu-slot", **_GPU,
        points=[(_R["pcie-slot"].x + 1.2, _RAIL_TOP), (_R["pcie-slot"].x + 1.2, _R["gpu"].y + _R["gpu"].h - 3)],
    ),
    FlowPath(
        id="to-gpu-cables", **_GPU,
        points=[
            (_R["gpu-cables"].x + _R["gpu-cables"].w - 1.2, _RAIL_TOP),
            (_R["gpu-cables"].x + _R["gpu-cables"].w - 1.2, _R["gpu"].y + _R["gpu"].h - 3),
        ],
    ),
]})
