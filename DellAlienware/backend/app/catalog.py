"""The laptop catalog: machines and adapters as data, not code.

Like the R760's catalog.py, everything here is model instances a frontend
can render directly. Wattages, connector geometry, and battery figures come
from Dell's owner's manuals and support KBs (see the research notes and the
source links in anatomy.py); descriptions are written for a technically
expert reader who has never owned an Alienware, so Dell-specific jargon
(PSID, EC, TGP, ExpressCharge) is spelled out where it first matters.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import AdapterOption, Battery, LaptopProfile

# ---------------------------------------------------------------------------
# Alienware m18 R2 — the 18-inch flagship of the m-series era (2024)
# ---------------------------------------------------------------------------

M18_R2 = LaptopProfile(
    id="m18-r2",
    name="Alienware m18 R2",
    family="m-series",
    cpu="Intel Core i9-14900HX",
    cpu_max_w=157,
    gpu="GeForce RTX 4090 Laptop",
    gpu_tgp_w=175,
    battery=Battery(wh=97.0, cells=6, voltage=11.4, express_charge=True),
    default_adapter_id="barrel-280",
    idle_w=25,
    anatomy_id="m18-r2",
    description=(
        L(
            standard=(
                "Dell's performance-first 18-inch gaming laptop, the last "
                "m-series flagship before the 2025 rebrand. The chassis is "
                "deliberately thick: it exists to hold a 175 W TGP ("
                + term("TGP", "total graphics power — the sustained power budget NVIDIA lets the GPU draw")
                + ") RTX 4090 Laptop and a 157 W-peak i9 at full tilt, which "
                "is why it ships with 280 W or 360 W adapters where an "
                "ultrabook ships with 65 W. The 97 Wh battery sits just "
                "under the 100 Wh limit airlines apply to laptop batteries "
                "without special approval."
            ),
            novice=(
                "Dell's 18-inch gaming laptop built for speed above "
                "everything else. It was the last top model in the "
                "\"m-series\" line before Dell renamed its laptops in 2025. "
                "The body is thick on purpose. It has to hold a graphics "
                "chip, the RTX 4090 Laptop, that is allowed to draw 175 "
                "watts for as long as you like (that allowance is called "
                "TGP, total graphics power), and a processor that can "
                "peak at 157 watts. That is why the power adapter in the "
                "box is rated at 280 or 360 watts, where a thin everyday "
                "laptop comes with one of 65 watts. The battery holds 97 "
                "watt-hours. That is just under the 100 watt-hour limit "
                "airlines apply to laptop batteries carried without "
                "special approval."
            ),
            expert=(
                "Last m-series 18-inch flagship before the 2025 rebrand. "
                "Thick chassis for a 175 W TGP RTX 4090 Laptop and a 157 "
                "W-peak i9, hence 280 W or 360 W adapters. 97 Wh pack, "
                "just under the 100 Wh airline limit."
            ),
        )
    ),
    adapters=[
        AdapterOption(
            id="barrel-280",
            name="280 W barrel (7.4 mm)",
            watts=280,
            connector="barrel",
            voltage=19.5,
            amps=14.36,
            recognized=True,
            description=(
                L(
                    standard=(
                        "The standard m18 R2 brick: 19.5 V at 14.36 A through a "
                        "7.4 mm outer / 5.1 mm inner coaxial barrel plug. A third "
                        "conductor — a center pin inside the inner barrel — carries "
                        "a 1-Wire data signal from an ID chip (the PSID, power "
                        "supply ID) so the laptop knows exactly what it is plugged "
                        "into. 280 W covers most gaming loads, but a full CPU+GPU "
                        "burn can exceed it, at which point the battery quietly "
                        "makes up the difference (hybrid power)."
                    ),
                    novice=(
                        "The power adapter that normally comes with the m18 R2. "
                        "It supplies 19.5 volts at up to 14.36 amps through a "
                        "round plug 7.4 mm across. The plug has a thin pin in its "
                        "centre that carries no power at all. It carries data "
                        "from a small identity chip inside the adapter, which "
                        "Dell calls the PSID (power supply ID), so the laptop "
                        "knows exactly which adapter it is connected to and how "
                        "much power it may take. 280 watts is enough for most "
                        "games. With the processor and the graphics chip both "
                        "flat out, the laptop can want more than that. When it "
                        "does, the battery quietly supplies the extra. Dell calls "
                        "this hybrid power."
                    ),
                    expert=(
                        "Standard m18 R2 brick: 19.5 V, 14.36 A, 7.4 mm / 5.1 mm "
                        "coaxial barrel with a centre-pin 1-Wire PSID. Covers "
                        "most gaming loads; a full CPU+GPU burn can exceed it, "
                        "and the battery supplements (hybrid power)."
                    ),
                )
            ),
        ),
        AdapterOption(
            id="barrel-360",
            name="360 W SFF barrel (7.4 mm)",
            watts=360,
            connector="barrel",
            voltage=19.5,
            amps=18.46,
            recognized=True,
            description=(
                L(
                    standard=(
                        "The uprated small-form-factor brick: 19.5 V at 18.46 A, "
                        "same 7.4 mm connector and PSID handshake. Its extra 80 W "
                        "of headroom keeps a sustained all-core CPU plus 175 W GPU "
                        "workload entirely on wall power, so the battery never has "
                        "to supplement — the adapter to buy for multi-hour "
                        "unattended compute runs."
                    ),
                    novice=(
                        "The larger adapter, in a compact case. It supplies 19.5 "
                        "volts at up to 18.46 amps and uses the same round 7.4 mm "
                        "plug and the same identity check as the 280 watt one. "
                        "The extra 80 watts are the point. With them the adapter "
                        "alone can feed the processor running on every core and "
                        "the graphics chip drawing its full 175 watts, for as "
                        "long as the job lasts. The battery never has to help, so "
                        "it never runs down while plugged in. This is the one to "
                        "buy if the laptop will be left running heavy "
                        "calculations for hours with nobody watching."
                    ),
                    expert=(
                        "Uprated SFF brick: 19.5 V, 18.46 A, same 7.4 mm "
                        "connector and PSID handshake. The extra 80 W keeps "
                        "sustained all-core CPU plus 175 W GPU on wall power with "
                        "no battery supplement. The choice for multi-hour "
                        "unattended compute."
                    ),
                )
            ),
        ),
        AdapterOption(
            id="barrel-unknown",
            name="280 W barrel · damaged ID pin",
            watts=280,
            connector="barrel",
            voltage=19.5,
            amps=14.36,
            recognized=False,
            description=(
                L(
                    standard=(
                        "The same 280 W brick with a bent or broken center ID pin, "
                        "so the embedded controller cannot read the PSID chip. The "
                        "adapter still delivers 19.5 V, but BIOS reports it as "
                        "'Unknown' and the platform refuses to trust it: battery "
                        "charging is disabled and CPU/GPU power limits are capped "
                        "hard. This is also what a cheap third-party replacement "
                        "without the ID chip looks like to the machine."
                    ),
                    novice=(
                        "This is the ordinary 280 watt adapter with one thing "
                        "wrong: the thin pin in the centre of its plug is bent or "
                        "broken. That pin is how the laptop reads the adapter's "
                        "identity chip (the PSID). The laptop's small "
                        "housekeeping computer, the embedded controller, now "
                        "cannot read it. The adapter still delivers its 19.5 "
                        "volts, but the setup screen (BIOS) lists it as \"Unknown\" "
                        "and the laptop refuses to rely on it. It stops charging "
                        "the battery and sharply limits how much power the "
                        "processor and graphics chip may use. A cheap replacement "
                        "adapter from another maker, built without the identity "
                        "chip, looks exactly the same to the laptop."
                    ),
                    expert=(
                        "280 W brick with a bent or broken centre ID pin: the EC "
                        "cannot read the PSID. 19.5 V is still delivered, but "
                        "BIOS reports 'Unknown', charging is disabled and CPU/GPU "
                        "limits are capped hard. A third-party brick with no ID "
                        "chip presents identically."
                    ),
                )
            ),
        ),
    ],
)

# ---------------------------------------------------------------------------
# Alienware 18 Area-51 — the post-rebrand 18-inch flagship (2025)
# ---------------------------------------------------------------------------
# Dell retired the m-/x-series names in the 2025 rebrand; the 18 Area-51 is
# the m18's successor. Battery (6-cell 96 Wh, 11.7 V), the 280/360 W barrel
# adapters, and USB PD charging support come from Dell's AA18250 owner's
# manual; the 175 W TGP / 280 W total-platform figure is Dell's launch claim
# as reported by trade press (see anatomy.py sources). cpu_max_w is Intel's
# maximum turbo power for the part, not a Dell-published sustained figure.

AREA51_18 = LaptopProfile(
    id="area51-18",
    name="Alienware 18 Area-51",
    family="Area-51",
    cpu="Intel Core Ultra 9 275HX",
    cpu_max_w=160,
    gpu="GeForce RTX 5090 Laptop",
    gpu_tgp_w=175,
    battery=Battery(wh=96.0, cells=6, voltage=11.7, express_charge=True),
    default_adapter_id="barrel-360",
    idle_w=28,
    anatomy_id="area51-18",
    description=(
        L(
            standard=(
                "The 2025 flagship that replaced the m18 when Dell retired the "
                "m-/x-series names. Same recipe, new generation: Intel Core Ultra "
                "200HX silicon, RTX 50-series graphics up to a 175 W TGP RTX 5090 "
                "(Dell's figure), and 'Cryo-chamber' cooling — the rebrand's "
                "evolution of the vapor-chamber-plus-heat-pipe stack. The AC "
                "power path carries over: 19.5 V barrel input, 1-Wire adapter "
                "identification, and hybrid battery supplement under peak load. "
                "New here is USB Power Delivery charging on the Thunderbolt "
                "ports, which the m18 R2 lacked."
            ),
            novice=(
                "The top 18-inch model from 2025, which took over from "
                "the m18 when Dell dropped the old \"m-series\" and "
                "\"x-series\" names. The idea is unchanged and the parts "
                "are a generation newer. It has Intel Core Ultra 200HX "
                "processors and RTX 50-series graphics, up to an RTX 5090 "
                "that Dell says may draw 175 watts continuously. The "
                "cooling is now called \"Cryo-chamber\". It is a "
                "development of the earlier design, which joined a flat "
                "sealed plate called a vapor chamber to copper heat "
                "pipes. The way mains power gets in is the same as "
                "before: a 19.5 volt round plug, an identity check on the "
                "adapter over a single data wire, and a battery that "
                "helps out at peak load. One thing is new. This machine "
                "can also charge through its Thunderbolt ports using USB "
                "Power Delivery, which the m18 R2 could not do."
            ),
            expert=(
                "2025 flagship replacing the m18 at the rebrand. Core "
                "Ultra 200HX, RTX 50-series to a 175 W TGP RTX 5090 "
                "(Dell's figure), 'Cryo-chamber' cooling. AC path carries "
                "over: 19.5 V barrel, 1-Wire adapter ID, hybrid "
                "supplement. New: USB PD charging on the Thunderbolt "
                "ports."
            ),
        )
    ),
    adapters=[
        AdapterOption(
            id="barrel-360",
            name="360 W barrel (7.4 mm)",
            watts=360,
            connector="barrel",
            voltage=19.5,
            amps=18.46,
            recognized=True,
            description=(
                L(
                    standard=(
                        "The default brick for the 18 Area-51: 19.5 V at 18.46 A "
                        "with the PSID center-pin handshake. Sized so that CPU and "
                        "GPU can both hold their full power limits with margin for "
                        "charging and peripherals."
                    ),
                    novice=(
                        "The adapter that comes with the 18 Area-51. It supplies "
                        "19.5 volts at up to 18.46 amps through the round plug, "
                        "and the pin in the centre of the plug lets the laptop "
                        "read the adapter's identity chip (the PSID) to confirm "
                        "its rating. It is sized so the processor and the "
                        "graphics chip can both run at their full power limits at "
                        "the same time, with some left over for charging the "
                        "battery and for anything plugged into the ports."
                    ),
                    expert=(
                        "Default 18 Area-51 brick: 19.5 V, 18.46 A, PSID "
                        "centre-pin handshake. Holds CPU and GPU at full power "
                        "limits with margin for charging and peripherals."
                    ),
                )
            ),
        ),
        AdapterOption(
            id="barrel-280",
            name="280 W barrel (7.4 mm)",
            watts=280,
            connector="barrel",
            voltage=19.5,
            amps=14.36,
            recognized=True,
            description=(
                L(
                    standard=(
                        "A recognized but smaller Dell brick — the m18 R2's "
                        "standard adapter. It runs the machine, but a combined "
                        "CPU+GPU burn overshoots its budget and the battery "
                        "supplements the difference, draining slowly while "
                        "plugged in."
                    ),
                    novice=(
                        "A smaller genuine Dell adapter, the one that normally "
                        "comes with the m18 R2. The laptop reads its identity "
                        "chip, accepts it, and runs from it. The catch shows up "
                        "under heavy load. With the processor and the graphics "
                        "chip both working hard, the laptop wants more than this "
                        "adapter's 280 watts. The battery makes up the shortfall, "
                        "so its charge level creeps down even though the laptop "
                        "is plugged in."
                    ),
                    expert=(
                        "Recognized but undersized: the m18 R2's standard brick. "
                        "Runs the machine; a combined CPU+GPU burn overshoots its "
                        "budget and the battery supplements, draining slowly on "
                        "AC."
                    ),
                )
            ),
        ),
        AdapterOption(
            id="usbc-100",
            name="100 W USB-C PD (budget-limited)",
            watts=100,
            connector="usbc",
            voltage=20.0,
            amps=5.0,
            recognized=True,
            description=(
                L(
                    standard=(
                        "A 100 W USB Power Delivery charger on a Thunderbolt port. "
                        "Dell's owner's manual lists USB PD charging as supported "
                        "on this machine (at least 90 W to run and charge, 100 W "
                        "for ExpressCharge) — the m18 R2 before it had no USB-C "
                        "charging input at all. USB-C negotiates its contract "
                        "digitally (no PSID pin needed), so the laptop recognizes "
                        "it, but 100 W is under half what even light gaming draws "
                        "here. It charges an idle or powered-off laptop; under "
                        "load the battery carries most of the deficit and drains "
                        "while plugged in. Travel fallback, not a power supply."
                    ),
                    novice=(
                        "A 100 watt USB-C charger of the kind used for phones and "
                        "thin laptops, plugged into one of the Thunderbolt ports. "
                        "It follows the USB Power Delivery standard. Dell's "
                        "owner's manual says this machine supports charging that "
                        "way: it needs at least 90 watts to run and charge, and "
                        "100 watts for the fast mode Dell calls ExpressCharge. "
                        "The m18 R2 before it could not charge over USB-C at all. "
                        "A USB-C charger and the laptop agree on the power level "
                        "by exchanging digital messages, so no identity pin is "
                        "needed and the laptop recognizes the charger. The "
                        "trouble is the size. 100 watts is less than half of what "
                        "even light gaming draws on this machine. It will charge "
                        "the laptop when it is idle or switched off. Under load "
                        "the battery has to supply most of the missing power, and "
                        "it runs down while plugged in. Treat it as something to "
                        "carry when travelling, and not as the laptop's power "
                        "supply."
                    ),
                    expert=(
                        "100 W USB PD on a Thunderbolt port. Supported per the "
                        "owner's manual (90 W minimum to run and charge, 100 W "
                        "for ExpressCharge); the m18 R2 had no USB-C charging "
                        "input. Digitally negotiated, so recognized without a "
                        "PSID, but under half of light-gaming draw: the battery "
                        "carries the deficit under load. Travel fallback."
                    ),
                )
            ),
        ),
        AdapterOption(
            id="barrel-unknown",
            name="360 W barrel · damaged ID pin",
            watts=360,
            connector="barrel",
            voltage=19.5,
            amps=18.46,
            recognized=False,
            description=(
                L(
                    standard=(
                        "A full-wattage brick whose PSID chip can no longer be "
                        "read over the center pin. Plenty of power on the rail, "
                        "but the EC reports 'Unknown', disables charging, and caps "
                        "performance — wattage the platform can't verify is "
                        "wattage it won't budget for."
                    ),
                    novice=(
                        "A full-size 360 watt adapter whose identity chip (the "
                        "PSID) can no longer be read through the pin in the "
                        "centre of the plug. There is plenty of power available "
                        "on the cable. The laptop's housekeeping computer, the "
                        "embedded controller or EC, still reports the adapter as "
                        "\"Unknown\". It stops charging the battery and limits "
                        "performance. The reasoning is simple. If the laptop "
                        "cannot check how many watts an adapter can supply, it "
                        "will not plan on having them."
                    ),
                    expert=(
                        "Full-wattage brick with an unreadable PSID. Power is on "
                        "the rail, but the EC reports 'Unknown', disables "
                        "charging and caps performance: unverifiable wattage is "
                        "not budgeted."
                    ),
                )
            ),
        ),
    ],
)

# ---------------------------------------------------------------------------
# Alienware 16 Aurora (AC16250) — the entry 16-inch, on small bricks (DCI-342)
# ---------------------------------------------------------------------------
# Read on 2026-12-19 from Dell's US product page and its five configuration
# pages (see anatomy.py sources):
#   - "130W power adapter" and "180W power adapter", by weight; the 130 W one
#     "required for configurations with NVIDIA GeForce RTX 3050 and 4050
#     graphics", the 180 W one "required for configurations with NVIDIA
#     GeForce RTX 5070 graphics". Nothing is said for the RTX 5050 and 5060.
#   - "3-Cell Battery, 60 Whr (Integrated)" on the RTX 4050 build and
#     "6-Cell Battery, 96 Whr" on the RTX 5050, 5060 and 5070 builds.
#   - "Up to 115W" Total Performance Power, "the combined maximum of TGP and
#     TDP"; "Up to 85W" Total Graphics Power; "Up to 45W" CPU Thermal Design
#     Power. Dell does not give the graphics power of each build.
# Intel's page for the Core 7 240H gives 45 W Processor Base Power (and 115 W
# Maximum Turbo Power, which this profile does not use: Dell's 115 W cap is on
# both chips together).
# NOT read: Dell's owner's manual (dell.com/support answers 403). So these are
# the twin's estimates, and the descriptions below say so: the adapters'
# voltage, amps and plug (taken from Dell's other barrel adapters), the packs'
# voltage, the charge rate (standard, not ExpressCharge), which brick ships
# with the RTX 5050 and 5060, and ``idle_w`` (about 20 W for a 16-inch 300-nit
# machine, scaled down from the 18-inch profiles' 25 and 28 W).
# The 115 W cap itself is applied by the engine (engine.COMBINED_CAP_W).

AURORA_REST_W = 20.0  # estimate
AURORA_CPU_W = 45.0  # Dell: "Up to 45W CPU Thermal Design Power"
AURORA_GPU_W = 85.0  # Dell: "Up to 85W Total Graphics Power"

_AURORA_ADAPTER = {
    130: (
        " Dell's owner's manual rates it at 19.5 V and 6.67 A, on a round "
        "plug 7.4 mm across. That the laptop reads the wattage from a pin in "
        "the plug is the twin's assumption, from Dell's other barrel "
        "adapters."
    ),
    180: (
        " Dell's owner's manual rates it at 19.5 V and 9.23 A, on a round "
        "plug 7.4 mm across, and calls 180 W the best size for every RTX "
        "50-series build: a smaller adapter works but charges the battery "
        "more slowly."
    ),
}


def _aurora_130(required: bool) -> AdapterOption:
    tail_std = (
        " Dell requires this adapter on RTX 3050 and RTX 4050 builds."
        if required
        else " Dell requires this adapter on RTX 3050 and RTX 4050 builds and "
        "the 180 W one on the RTX 5070; its page does not say which comes "
        "with this graphics chip."
    )
    tail_novice = (
        " Dell says builds with the RTX 3050 or RTX 4050 graphics chip must "
        "use this adapter."
        if required
        else " Dell says builds with the RTX 3050 or RTX 4050 graphics chip "
        "must use this adapter, and builds with the RTX 5070 must use the 180 "
        "watt one. For this graphics chip its page does not say which adapter "
        "is in the box."
    )
    return AdapterOption(
        id="barrel-130",
        name="130 W barrel",
        watts=130,
        connector="barrel",
        voltage=19.5,
        amps=6.67,
        recognized=True,
        description=L(
            standard=(
                "The smaller of the two bricks Dell lists for the 16 Aurora. "
                "After about 20 W for the rest of the machine and 45 W for "
                "the processor, it has 65 W left for graphics. Dell lets both "
                "chips draw 115 W together, which with the rest comes to 135 "
                "W, so at that limit the battery supplies 5 W. Under a game "
                "it has nothing spare to charge the battery."
                + tail_std
                + _AURORA_ADAPTER[130]
            ),
            novice=(
                "The smaller of the two power adapters Dell lists for this "
                "laptop. It can supply 130 watts. The screen, memory, storage "
                "and fans take about 20 of those (the twin's estimate), and "
                "the processor takes up to 45, which leaves 65 watts for the "
                "graphics chip. Dell allows the two chips to draw 115 watts "
                "between them. Add the other 20 and the laptop can ask for "
                "135 watts, 5 more than this adapter has. The battery makes "
                "up those 5 watts. While a game is running there is nothing "
                "left over to charge the battery."
                + tail_novice
                + _AURORA_ADAPTER[130]
            ),
            expert=(
                "130 W brick: 65 W of graphics beside a 45 W processor and "
                "an estimated 20 W rest. At Dell's 115 W combined cap the "
                "system wants 135 W and the pack supplies 5 W. No charge "
                "headroom under a game."
                + tail_std
                + _AURORA_ADAPTER[130]
            ),
        ),
    )


def _aurora_unknown() -> AdapterOption:
    return AdapterOption(
        id="barrel-unknown",
        name="130 W barrel · damaged ID pin",
        watts=130,
        connector="barrel",
        voltage=19.5,
        amps=6.67,
        recognized=False,
        description=L(
            standard=(
                "The same 130 W brick with a centre pin that no longer "
                "reads. The laptop cannot learn the wattage, reports the "
                "adapter as 'Unknown', stops charging and caps both chips. "
                "This assumes the 16 Aurora identifies its adapter the way "
                "Dell's other barrel adapters are identified; Dell's "
                "owner's manual gives the plug's size and not how the "
                "laptop reads the wattage."
            ),
            novice=(
                "The same 130 watt adapter, but the thin pin in the middle "
                "of its plug is bent or broken. That pin is how a Dell "
                "laptop asks the adapter how many watts it can supply. With "
                "no answer, the laptop lists the adapter as \"Unknown\", "
                "refuses to charge the battery and slows both chips down to "
                "be safe. The twin assumes this laptop checks its adapter "
                "the same way Dell's other round-plug adapters are checked. "
                "Dell's owner's manual gives the size of the plug and does "
                "not say how the check works."
            ),
            expert=(
                "130 W brick, ID pin unreadable: 'Unknown' adapter, no "
                "charge, capped CPU and GPU. Assumes the same adapter ID "
                "scheme as Dell's other barrel adapters; the manual gives the "
                "plug's size only."
            ),
        ),
    )


AURORA_16 = LaptopProfile(
    id="aurora-16",
    name="Alienware 16 Aurora",
    family="Aurora",
    cpu="Intel Core 7 240H",
    cpu_max_w=AURORA_CPU_W,
    gpu="GeForce RTX 5060 Laptop",
    gpu_tgp_w=AURORA_GPU_W,
    battery=Battery(wh=96.0, cells=6, voltage=11.7, express_charge=False),
    default_adapter_id="barrel-130",
    idle_w=AURORA_REST_W,
    anatomy_id="aurora-16",
    description=L(
        standard=(
            "Dell's entry 16-inch Alienware (model AC16250), sold with a 130 "
            "W or a 180 W adapter where the 18-inch flagships get 280 W or "
            "360 W. Dell's page caps the two chips together at 115 W (it "
            "calls this Total Performance Power), with up to 85 W for "
            "graphics and up to 45 W for the processor. This build has the "
            "RTX 5060 and the 6-cell 96 Wh battery. Dell does not publish "
            "each build's graphics power, so the 85 W here is the family's "
            "ceiling. The battery's 11.7 V is from Dell's owner's "
            "manual. The 20 W for the rest of the machine and the standard "
            "charge rate are the twin's estimates; the manual says the pack "
            "also takes ExpressCharge, which is not modelled here."
        ),
        novice=(
            "Dell's lowest-priced 16-inch Alienware gaming laptop (model "
            "AC16250). Its power adapter is small: 130 or 180 watts, where "
            "the big 18-inch models get 280 or 360. Dell's own page says the "
            "processor and the graphics chip may draw 115 watts between "
            "them, with at most 85 for the graphics chip and at most 45 for "
            "the processor. This version has the RTX 5060 graphics chip and "
            "the larger battery, which holds 96 watt-hours. Dell does not "
            "say how many watts each graphics chip is given, so the twin "
            "uses the 85 watt ceiling. The battery's voltage, 11.7 volts, "
            "is in Dell's owner's manual. Two numbers here are the twin's "
            "own estimates and not Dell's: about 20 watts for the screen, "
            "memory, storage and fans, and how fast the battery charges. "
            "Dell's manual also lists a faster charging mode, ExpressCharge, "
            "which the twin leaves out for this laptop."
        ),
        expert=(
            "AC16250, RTX 5060, 6-cell 96 Wh, 130 W or 180 W brick. Dell: "
            "115 W combined cap, 85 W TGP and 45 W CPU ceilings; per-build "
            "TGP unpublished. Pack 11.7 V (manual). Rest of machine (20 "
            "W) and charge rate are estimates; the pack's ExpressCharge "
            "modes are not modelled."
        ),
    ),
    adapters=[
        _aurora_130(required=False),
        AdapterOption(
            id="barrel-180",
            name="180 W barrel",
            watts=180,
            connector="barrel",
            voltage=19.5,
            amps=9.23,
            recognized=True,
            description=L(
                standard=(
                    "The larger brick, which Dell requires on RTX 5070 "
                    "builds. It covers the 115 W Dell allows both chips plus "
                    "about 20 W for the rest with 45 W to spare, so the "
                    "battery charges while a game runs and never has to "
                    "help. Its page does not say whether this graphics chip "
                    "ships with it."
                    + _AURORA_ADAPTER[180]
                ),
                novice=(
                    "The larger of the two power adapters, 180 watts. Dell "
                    "says builds with the RTX 5070 graphics chip must use "
                    "it. The most this laptop can ask for is about 135 "
                    "watts: the 115 Dell allows the two chips, plus about "
                    "20 for everything else. This adapter covers that with "
                    "45 watts left over. So the battery never has to help, "
                    "and it keeps charging while a game runs. Dell's page "
                    "does not say whether a laptop with this graphics chip "
                    "comes with this adapter."
                    + _AURORA_ADAPTER[180]
                ),
                expert=(
                    "180 W brick, required by Dell on the RTX 5070. 45 W "
                    "over the 135 W worst case (115 W cap plus an estimated "
                    "20 W rest): no hybrid, charge headroom under load. "
                    "Pairing with this GPU unstated."
                    + _AURORA_ADAPTER[180]
                ),
            ),
        ),
        _aurora_unknown(),
    ],
)

AURORA_16_60WH = LaptopProfile(
    id="aurora-16-60wh",
    name="Alienware 16 Aurora · 60 Wh",
    family="Aurora",
    cpu="Intel Core 7 240H",
    cpu_max_w=AURORA_CPU_W,
    gpu="GeForce RTX 4050 Laptop",
    gpu_tgp_w=AURORA_GPU_W,
    battery=Battery(wh=60.0, cells=3, voltage=11.4, express_charge=False),
    default_adapter_id="barrel-130",
    idle_w=AURORA_REST_W,
    anatomy_id="aurora-16",
    description=L(
        standard=(
            "The lowest-priced 16 Aurora build: RTX 4050, the 3-cell 60 Wh "
            "battery, and the 130 W adapter, which Dell requires on RTX "
            "3050 and RTX 4050 builds. The same 115 W cap on both chips "
            "applies. Dell does not give the RTX 4050's graphics power in "
            "this chassis, so the twin runs it at the family's 85 W "
            "ceiling, which makes this the worst case for the small brick "
            "and the small battery. The 20 W for the rest of the machine, "
            "the 11.4 V battery voltage and the standard charge rate are "
            "the twin's estimates. Dell's owner's manual gives this pack "
            "11.7 V; no sum in the twin uses the voltage."
        ),
        novice=(
            "The cheapest version of the 16 Aurora. It has the RTX 4050 "
            "graphics chip, the smaller battery (60 watt-hours, three "
            "cells) and the 130 watt power adapter. Dell says versions "
            "with this graphics chip must use that adapter. The same rule "
            "applies as on the other version: the processor and graphics "
            "chip may draw 115 watts between them. Dell does not say how "
            "many watts the RTX 4050 is given in this laptop. The twin "
            "assumes the most Dell allows any Aurora, 85 watts, so what "
            "you see here is the hardest case for the small adapter and "
            "the small battery. About 20 watts for the rest of the "
            "machine, the battery's 11.4 volts and the charging speed are "
            "the twin's estimates, not Dell's figures. Dell's owner's "
            "manual says 11.7 volts for this battery. Nothing the twin "
            "works out uses the voltage."
        ),
        expert=(
            "AC16250 base build: RTX 4050, 3-cell 60 Wh, 130 W brick "
            "(required by Dell). 115 W combined cap; the RTX 4050's TGP is "
            "unpublished and run at the 85 W family ceiling as a worst "
            "case. Rest of machine, pack voltage (11.4 V; Dell's manual: "
            "11.7 V, used in no sum) and charge rate are estimates."
        ),
    ),
    adapters=[_aurora_130(required=True), _aurora_unknown()],
)

# What GET /api/coverage tells the reader about its own numbers.
AURORA_COVERAGE_NOTE = L(
    novice=(
        "Three numbers in this table are Dell's, read from its product page: "
        "the two adapter sizes, the battery size, and the limits on the "
        "chips (115 watts for both together, at most 85 for graphics, at "
        "most 45 for the processor). One number is the twin's estimate: "
        "about 20 watts for everything else in the laptop. Dell does not "
        "say how many watts each graphics chip is given, so the lower table "
        "works the sum for several values. The hours assume a full battery, "
        "a steady draw, and a laptop that stops borrowing from the battery "
        "at 20%, which is the twin's rule and not a Dell figure."
    ),
    plain=(
        "From Dell's product page: the 130 W and 180 W adapters, the battery "
        "size, and the limits of 115 W for both chips together, 85 W for "
        "graphics and 45 W for the processor. The twin's estimate: about 20 "
        "W for the rest of the machine. Dell does not give each build's "
        "graphics power, so the lower table works the sum for a range of "
        "values. The hours assume a full battery, a steady draw, and that "
        "the battery stops helping at 20%, which is the twin's rule."
    ),
    standard=(
        "Dell's figures (product page): the 130 W and 180 W adapters, the "
        "battery capacity, the 115 W cap on both chips, 85 W TGP and 45 W "
        "CPU. The twin's estimate: 20 W for the rest of the machine. Dell "
        "does not publish each build's graphics power, so the sweep works "
        "the sum over a range. Hours run from a full pack to the twin's 20% "
        "hybrid floor at a constant draw on rated Wh, with no discharge loss."
    ),
    technical=(
        "Sourced from Dell's product page: 130 W and 180 W adapters, pack "
        "Wh, 115 W combined cap, 85 W TGP, 45 W CPU. Estimated: 20 W rest "
        "of machine. Per-build TGP is unpublished, hence the sweep. Hours: "
        "full pack to the twin's 20% hybrid floor, constant draw, rated Wh, "
        "lossless."
    ),
    expert=(
        "Dell: adapter W, pack Wh, 115 W cap, 85 W TGP, 45 W CPU. Estimate: "
        "20 W rest. TGP per build unpublished, so swept. Hours = 0.8 x Wh / "
        "shortfall."
    ),
)
COVERAGE_NOTE = (
    "The watts for the rest of the machine are the twin's figure, not "
    "Dell's. Hours run from a full pack to the twin's 20% hybrid floor at a "
    "constant draw on the pack's rated watt-hours, with no discharge loss."
)
COVERAGE_NOTES: dict[str, str] = {
    "aurora-16": AURORA_COVERAGE_NOTE,
    "aurora-16-60wh": AURORA_COVERAGE_NOTE,
}

PROFILES: dict[str, LaptopProfile] = {
    p.id: p for p in (M18_R2, AREA51_18, AURORA_16, AURORA_16_60WH)
}
DEFAULT_PROFILE = M18_R2
