"""Chassis map for the XR rugged-edge simulator: a stylized 100×46
top-down view of a short-depth XR8000-class sled, front at x=0, rear at
x=100. Same idiom as the R760Thermal twin's map — regions are *thermal
zones* keyed to the engine's ``region_temps`` dict, painted on a fixed
20–110 °C scale — with one addition that carries this twin's personality:
the **dust filter** is drawn as a first-class region at the very front,
because out here it is a first-class thermal component. Stylized — a
mental model, not a service manual.
"""

from __future__ import annotations

from .leveling import L
from .models import ChassisMap, ThermalRegion


def _fan(i: int) -> ThermalRegion:
    return ThermalRegion(
        id=f"fan-{i}", kind="cooling", label=f"Fan {i + 1}",
        x=13, y=0.5 + i * 11.5, w=6, h=11.0,
        description=(
            "One of four fans in the sled — the count Dell lists for "
            "the 1U XR8610t (the 2U XR8620t carries up to eight, and "
            "on the real sleds they are cabled, not hot-swappable). "
            "Fan power "
            "rises with the cube of speed — and everything upstream of "
            "this wall (the filter, the dust on it) decides how much "
            "speed a given airflow costs. Click to kill this fan and "
            "watch the survivors ramp."
        ),
    )


ANATOMY = ChassisMap(
    id="xr-sled-thermal",
    name="PowerEdge XR-series · rugged-edge physics model",
    vendor="Dell Technologies",
    form_factor="short-depth edge sled — thermal-zone view",
    generation="XR8000 sled-based / XR4000 stackable class",
    year=2023,  # XR8000 announced Feb 2023; XR4000 Oct 2022
    width=100,
    height=46,
    overview=L(
        novice=(
            "This is a small, short server built to live outside the data "
            "center — bolted to a cell tower cabinet, a factory wall, or a "
            "vehicle rack. Air comes in through a dust filter at the front "
            "(left), is pushed by four fans across the memory and the "
            "processor, and leaves hot at the back. The same rules apply "
            "as in any server: every watt of electricity becomes heat the "
            "air must carry away. What is different is the world outside. "
            "The room can be minus twenty or plus fifty-five degrees. The "
            "air carries dust that slowly clogs the filter, so month by "
            "month the fans must work harder to move the same air. The "
            "site vibrates, which spinning hard drives hate. And the "
            "power feed is a single line that sometimes sags. The colors "
            "show temperature: blue is cool, red is hot. Try the sliders "
            "a data-center server never gets."
        ),
        plain=(
            "A short-depth XR-class sled as thermal zones, front (x=0) to "
            "rear: dust filter, drive bay, the four-fan wall, DIMM banks "
            "and the single CPU socket in one airflow lane, the "
            "accelerator riser in the other, PSUs at the rear. Same "
            "engine as the R760 thermal twin — power balance every tick, "
            "exhaust = inlet + Q/(ṁ·cp) — with the environment unlocked: "
            "−25…65 °C ambient, filter fouling in sim-months, vibration "
            "classes, and a feed that browns out. The layout is a "
            "teaching composite: Dell's real XR8000 keeps its PSUs "
            "and optional filter bezel in the shared chassis and "
            "takes M.2 flash only."
        ),
        standard=(
            "This is the R760Thermal engine moved to hostile ground — an "
            "XR8000-class short-depth sled whose spec sheet fences a "
            "world the R760 never sees: −5…55 °C rated ambient (−20…65 °C "
            "on select extended configs, versus a data hall's 35 °C "
            "ceiling), NEBS Level 3 shock and vibration, a single-phase "
            "site feed with nothing between it and the weather. Air "
            "flows front (left) to rear through the one region a "
            "data-hall map never draws: the dust filter, whose fouling "
            "accumulates over sim-months and raises the resistance the "
            "fan wall must overcome — the same CFM costs more rpm, and "
            "rpm costs its cube in watts. Downstream the story is "
            "familiar on purpose: DIMMs and the single socket in lane A, "
            "the inference accelerators in lane B, PSUs at the rear, "
            "every electrical watt becoming heat the airflow must carry "
            "(exhaust = inlet + Q/(ṁ·cp)). The map is a teaching "
            "composite, not one Dell sled: on the real XR8000 the dust "
            "filter is an optional chassis bezel (or the cabinet's "
            "job), the PSUs belong to the chassis and serve up to four "
            "sleds, and storage is M.2 flash only. Every constant "
            "carries a source tag; the envelope bounds, the 205 W CPU "
            "ceiling, and the altitude derating are Dell's documented "
            "numbers, the fouling and vibration rates are labeled "
            "estimates."
        ),
        technical=(
            "Zone model: filter → drives → fan wall → lane A (DIMM/CPU, "
            "65% share) ∥ lane B (accel/I-O) → rear. Fouling folds into "
            "the resistance penalty ahead of the CFM term; controller "
            "buys the deficit back at rpm³. First-order masses (τ 20 s "
            "silicon / 300 s drives); P-control on max(CPU−85, "
            "accel−80). Feed model: V sags per event; I = AC/V against "
            "a per-PSU input limit; deep sag < 60% drops out. Asserted: "
            "per-tick power balance, heat balance, envelope acceptance "
            "tests. Documented: envelope bounds (−5…55 / −20…65 on the "
            "XR8620t, CPUs ≤195 W), 205 W max TDP, derate 1 °C per "
            "80 m (58 m extended) above 900 m. Composite map: real "
            "PSUs and filter bezel are chassis-level, storage M.2 "
            "only. Rates estimated."
        ),
        expert=(
            "R760Thermal engine, hostile inputs. Fouling ↑ resistance → "
            "rpm³ tax; I = P/V brownout trip; HDD vibe derate. ΣP = DC; "
            "exhaust = inlet + DC/(ṁcp). −5…55 documented, −20…65 "
            "select (XR8620t, ≤195 W); composite map; rates "
            "estimated. Not CFD."
        ),
    ),
    regions=[
        ThermalRegion(
            id="filter", kind="filter", label="Filter",
            x=0.5, y=0.5, w=4, h=45,
            description=(
                "The dust filter — the region a data-center chassis map "
                "never draws, and the star of this one. On Dell's XR "
                "line it is an optional filtered bezel (chassis-level "
                "on the XR8000r; without one, Dell's guide asks the "
                "cabinet to do the filtering). Every month of "
                "site dust raises the airflow resistance behind it, so "
                "the same fan speed moves less air and the controller "
                "answers with more speed, at the cubic power price. "
                "Click it to change the filter mid-run and watch the "
                "fans relax."
            ),
        ),
        ThermalRegion(
            id="backplane", kind="storage", label="Drives",
            x=5.5, y=0.5, w=6.5, h=45,
            description=(
                "A short storage bay — a handful of drives, not the "
                "R760's wall of 24. Dell's XR8000 and XR4000 sleds "
                "take M.2 flash only, and the rack-form XR5610 and "
                "XR7620 list 2.5-inch SSDs; the spinning-drive option "
                "here is a thought experiment that shows why. A "
                "vibrating site taxes an HDD's throughput (watch the "
                "storage-performance instrument) and leaves an SSD "
                "untouched. Drive temperature moves slowly (τ ≈ 300 s)."
            ),
        ),
        *[_fan(i) for i in range(4)],
        ThermalRegion(
            id="dimm-a", kind="memory", label="DIMM bank A",
            x=21, y=1, w=26, h=8,
            description=(
                "Half of the socket's DIMMs. Each draws ~1.5 W idle to "
                "~4 W at full memory bandwidth (estimates). A "
                "short-depth sled offers fewer slots than a rack "
                "server — eight DDR5 slots on an XR8000 sled, four "
                "DDR4 slots on an XR4000 sled — and capacity is one of "
                "the prices of the form factor."
            ),
        ),
        ThermalRegion(
            id="cpu1", kind="cpu", label="CPU",
            x=25, y=11, w=18, h=14,
            description=(
                "The single socket — 4th or 5th Gen Xeon Scalable in an "
                "XR8000 sled (205 W at most), Xeon D in an XR4000 "
                "sled. Power follows utilization "
                "nonlinearly (P = idle + (TDP−idle)·util^1.4), boosts "
                "briefly at full load, and throttles in 10% steps above "
                "98 °C. The same die that idles happily at −15 °C in "
                "Fargo is the one that throttles on a Phoenix rooftop — "
                "silicon does not care where it is, only how hot its "
                "intake air arrives."
            ),
        ),
        ThermalRegion(
            id="dimm-b", kind="memory", label="DIMM bank B",
            x=21, y=27, w=26, h=8,
            description=(
                "The other half of the DIMMs. Memory bandwidth "
                "utilization, not capacity, is what moves the watts."
            ),
        ),
        ThermalRegion(
            id="accel-riser", kind="accel", label="Accelerators",
            x=51, y=1, w=20, h=26,
            description=(
                "Up to two single-wide 75 W inference accelerators, the "
                "slot-powered class an NVIDIA L4 sits in (Dell lists "
                "up to three L4s on the 2U XR8620t sled) — the "
                "reason many of these sleds exist (video analytics at "
                "the site, RAN acceleration at the cell). Lane B of the "
                "airflow split; their presence raises the idle fan floor."
            ),
        ),
        ThermalRegion(
            id="ocp", kind="io", label="I/O",
            x=51, y=31, w=20, h=6,
            description=(
                "Network mezzanine and I/O cards, modeled as a flat "
                "aggregate (0–100 W). At a cell site this is the "
                "fronthaul/backhaul plumbing — small watts, but they "
                "ride lane B's airflow like everything else."
            ),
        ),
        ThermalRegion(
            id="bmc", kind="management", label="BMC",
            x=51, y=39, w=20, h=6,
            description=(
                "The iDRAC-class management controller — at a staffed "
                "data hall it is a convenience; at a site four hours up "
                "a fire road it is the only pair of eyes. The fan "
                "policies, throttle steps, and emergency power-off this "
                "engine models are decisions it enforces."
            ),
        ),
        ThermalRegion(
            id="psu-a", kind="power", label="PSU 1",
            x=88, y=1, w=11, h=14,
            description=(
                "The first PSU. Out here the interesting terminal is the "
                "input: a single-phase site feed with no UPS ahead of "
                "it. When the feed sags, constant power means rising "
                "current (I = P/V) — a brownout the sled idles through "
                "can trip it at full load. Efficiency follows a "
                "Titanium-class curve (an approximation). On the real "
                "XR8000 the two PSUs sit in the chassis, serviced "
                "from the front, and feed up to four sleds; this map "
                "gives one sled its own pair."
            ),
        ),
        ThermalRegion(
            id="psu-b", kind="power", label="PSU 2",
            x=88, y=17, w=11, h=14,
            description=(
                "The second PSU, when the site affords one. Some edge "
                "deployments run a single feed and a single supply — "
                "which is why the brownout scenarios here default to a "
                "1+0 build, though Dell's XR8000 guide requires dual "
                "PSUs for its NEBS ratings. Conversion loss vents through the PSUs' own "
                "rear airflow, outside the front-to-back path."
            ),
        ),
    ],
    sources=[
        {"label": "Dell PowerEdge XR-Series spec sheet, Jan 2026 (rated envelopes, DIMM slots, fans, PSUs, filter bezel)",
         "url": "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr-rugged-spec-sheet.pdf"},
        {"label": "Dell PowerEdge XR8000 spec sheet (−20…65 °C with Heater Manager, certain configurations)",
         "url": "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr8000-spec-sheet.pdf"},
        {"label": "Dell PowerEdge XR8000 Technical Guide (205 W max TDP, thermal restrictions, altitude derating, Heater Manager)",
         "url": "https://www.delltechnologies.com/asset/nl-nl/products/servers/technical-support/poweredge-xr8000-technical-guide.pdf"},
        {"label": "Dell Info Hub — XR8000 thermal design",
         "url": "https://infohub.delltechnologies.com/en-us/p/understanding-thermal-design-and-capabilities-for-the-poweredge-xr8000-server/"},
        {"label": "Physics spec (this repo)",
         "url": "../physics_specs/10-additional-products.md"},
    ],
)


# --- PowerEdge XR7620 (DCI-107) ----------------------------------------------
# The same 100×46 canvas and the same front-to-back idiom, so the view does
# not shift when the platform changes. Two sockets, six fans, and a rear zone
# for two double-width cards that inhales the processors' exhaust.

def _xr7620_fan(i: int) -> ThermalRegion:
    return ThermalRegion(
        id=f"fan-{i}", kind="cooling", label=f"Fan {i + 1}",
        x=13, y=0.5 + i * 7.6, w=6, h=7.2,
        description=(
            "One of six fans, by Dell's service manual, which also says "
            "they are not hot-swappable. Their airflow and power "
            "here are estimates. Click to kill this fan and watch the "
            "others ramp."
        ),
    )


def _gpu_bay(i: int) -> ThermalRegion:
    return ThermalRegion(
        id=f"gpu-{i + 1}", kind="accel", label=f"GPU bay {i + 1}",
        x=51, y=1 + i * 14.5, w=34, h=13,
        description=(
            "A bay for one double-width, full-length card: an A30 (165 W), "
            "an A100 80G, A800 or Intel card (300 W), or an L40S (350 W), "
            "two at most. The bay sits behind the processors, so the card "
            "inhales air they have already heated. In Dell's restriction "
            "tables a full-length card lowers the build's inlet ceiling "
            "from 55 °C to 45 °C, or to 40 °C for the L40S (Table 6; the "
            "45 °C cell's column is inferred from flattened text). NVIDIA "
            "rates the A30 for 0 to 55 °C ambient and the A100 80GB for 0 "
            "to 50 °C; the temperature drawn here is the model's estimate."
        ),
    )


XR7620_ANATOMY = ChassisMap(
    id="xr7620-thermal",
    name="PowerEdge XR7620 · rugged-edge physics model",
    vendor="Dell Technologies",
    form_factor="short-depth 2U edge server — thermal-zone view",
    generation="PowerEdge XR7620",
    year=2023,
    width=100,
    height=46,
    overview=L(
        novice=(
            "This is a short two-unit server for places that are not data "
            "centers. Air comes in at the front (left), six fans push it "
            "over two processors and their memory, and then over the bays "
            "at the back where up to two large graphics cards sit. The "
            "cards breathe air the processors have already warmed. Dell "
            "publishes a table that says how hot the room may be for each "
            "build. With no large card the limit is 55 degrees. Add a pair "
            "of large cards and it drops to 45, or to 40 for the hungriest "
            "card, because the card is now the part that gives out first. "
            "A high site takes more off, since thin air carries less heat. "
            "The rule panel on the left names the part that sets the limit "
            "for the build you have picked. The table figures come from "
            "Dell's service manual web pages, whose tables lose their "
            "columns when read as text; where a cell had to be placed by "
            "judgement, the page says so beside it."
        ),
        standard=(
            "A short-depth 2U XR7620 as thermal zones, front (x=0) to rear: "
            "filter bezel, drives, six fans, two sockets with their DIMM "
            "banks, then two double-width card bays in the processors' "
            "exhaust. Dell's thermal restriction tables rate the build, not "
            "the chassis: 55 °C (Edge2) with no full-length card, 45 °C "
            "with a pair of A100, A30, A800 or Intel 300 W cards, 40 °C "
            "with L40S, and each class loses ground above 900 m at its own "
            "slope. The Configuration rules panel names the binding part "
            "and its table. The cells are read from the Installation and "
            "Service Manual's web text, whose columns are flattened, so the "
            "four 300 W-class cards' 45 °C cell could also read 40 °C; the "
            "temperatures are this model's estimates and were not used to "
            "derive the tables."
        ),
        expert=(
            "XR7620, 2U short-depth: filter, drives, 6 fans, 2 sockets, 2 "
            "double-width bays in CPU exhaust. Ceiling per build from "
            "Dell's restriction tables (service manual web text, columns "
            "inferred): Edge2 55 °C, full-length cards 45 °C, L40S 40 °C; "
            "per-class altitude slopes above 900 m. Temperatures are model "
            "estimates."
        ),
    ),
    regions=[
        ThermalRegion(
            id="filter", kind="filter", label="Filter",
            x=0.5, y=0.5, w=4, h=45,
            description=(
                "The optional bezel with a dust filter. Dell's page lists "
                "a dust sensor on front-accessed systems only. Every month "
                "of site dust raises the airflow resistance behind it, and "
                "the fans pay for the lost air at the cubic price. Click it "
                "to change the filter mid-run."
            ),
        ),
        ThermalRegion(
            id="backplane", kind="storage", label="Drives",
            x=5.5, y=0.5, w=6.5, h=45,
            description=(
                "Up to eight E3.S NVMe or four 2.5-inch drives. The drive "
                "type is a row in Dell's table: E3.S up to 45 °C, 2.5-inch "
                "U.2 NVMe up to 40 °C, a Micron 7400 480 GB up to 55 °C "
                "(Table 3 of Dell's service manual). In a build with no "
                "large card, the drives can be the part that sets the "
                "ceiling."
            ),
        ),
        *[_xr7620_fan(i) for i in range(6)],
        ThermalRegion(
            id="dimm-a", kind="memory", label="DIMM bank A",
            x=21, y=1, w=26, h=5,
            description=(
                "Memory for the first socket. The server has 16 DDR5 slots "
                "by Dell's product page; this model's DIMM count stops at "
                "eight."
            ),
        ),
        ThermalRegion(
            id="cpu1", kind="cpu", label="CPU 1",
            x=25, y=7.5, w=18, h=14,
            description=(
                "The first of two Xeon Scalable sockets. Dell's Table 1 "
                "runs 125 W to 185 W parts to 55 °C, a 195 W part to "
                "45 °C and a 225 W part to 35 °C. With full-length cards "
                "(Table 4) a 195 W part holds the build to 35 °C and a "
                "225 W part is not supported."
            ),
        ),
        ThermalRegion(
            id="dimm-b", kind="memory", label="DIMM bank B",
            x=21, y=23, w=26, h=5,
            description="Memory for the second socket.",
        ),
        ThermalRegion(
            id="cpu2", kind="cpu", label="CPU 2",
            x=25, y=29.5, w=18, h=14,
            description=(
                "The second socket. The model gives both sockets the same "
                "load and the same intake air, so they read the same."
            ),
        ),
        *[_gpu_bay(i) for i in range(2)],
        ThermalRegion(
            id="accel-riser", kind="accel", label="A2 / L4",
            x=51, y=30, w=16, h=7.5,
            description=(
                "Single-width cards, the A2 and L4 class. Alone they are "
                "rated to 45 °C (Table 3); beside full-length cards Dell's "
                "Table 6 holds them to 35 °C with processors of 185 W at "
                "most. The model draws 75 W for each."
            ),
        ),
        ThermalRegion(
            id="ocp", kind="io", label="I/O",
            x=69, y=30, w=16, h=7.5,
            description=(
                "Network cards and their optics. The optics are a row in "
                "Dell's table too: a QSFP module rated 70 °C holds the "
                "build to 50 °C, one rated 85 °C to 55 °C (Table 3 of Dell's "
                "service manual)."
            ),
        ),
        ThermalRegion(
            id="bmc", kind="management", label="BMC",
            x=51, y=39, w=34, h=6,
            description=(
                "The iDRAC management controller, which enforces the fan "
                "policy, the throttle steps and the emergency power-off "
                "this engine models."
            ),
        ),
        ThermalRegion(
            id="psu-a", kind="power", label="PSU 1",
            x=88, y=1, w=11, h=14,
            description=(
                "The first supply. Dell lists 1100 W, 1400 W and 1800 W "
                "units; on a 100 to 120 V feed, which is what this model "
                "uses, the 1100 W and 1400 W units deliver 1050 W "
                "(the manual's PSU specifications)."
            ),
        ),
        ThermalRegion(
            id="psu-b", kind="power", label="PSU 2",
            x=88, y=17, w=11, h=14,
            description="The second supply, for a 1+1 or combined build.",
        ),
    ],
    sources=[
        {"label": "Dell PowerEdge XR7620 Installation and Service Manual, thermal restriction matrix (Tables 1 to 13), read 2026-12-10 as flattened web text; environmental, GPU, PSU and fan topics beside it",
         "url": "https://www.dell.com/support/manuals/en-us/poweredge-xr7620/xr7620_ism/thermal-restriction-matrix?guid=guid-639b17ea-dc02-471c-aa73-210a11193469&lang=en-us"},
        {"label": "NVIDIA A30 product brief PB-10418-001_v03 (0 to 55 °C ambient, 165 W)",
         "url": "https://www.nvidia.com/content/dam/en-zz/Solutions/data-center/products/a30-gpu/pdf/a30-product-brief.pdf"},
        {"label": "NVIDIA A100 80GB PCIe product brief PB-10577-001_v03 (0 to 50 °C ambient, 300 W)",
         "url": "https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/PB-10577-001_v02.pdf"},
        {"label": "Dell PowerEdge XR7620 Technical Guide, Rev. A03, December 2024. Not opened: HTTP 403 to an automated read on 2026-12-09 and 2026-12-10; the twin uses the manual instead.",
         "url": "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr7620-techincal-guide.pdf"},
        {"label": "Improvement spec DCI-107 (this repo): the transcription and its three recorded disagreements",
         "url": "../duet_claw_improvements/DCI-107-poweredge-xr7620-gpu-sets-the-ceiling.md"},
    ],
)

ANATOMY_BY_PLATFORM = {"xr7620": XR7620_ANATOMY}


def anatomy_for(platform: str) -> ChassisMap:
    """The chassis map a platform is drawn on: the XR7620's own, or the sled
    the XR8000 and XR4000 share."""
    return ANATOMY_BY_PLATFORM.get(platform, ANATOMY)
