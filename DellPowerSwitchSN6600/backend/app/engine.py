"""Pure bring-up engine for a rack of eight PowerSwitch SN6600-LD.

``simulate()`` returns the deterministic trace of the rack going from dry
and dark to carrying traffic. Same purity rule as every other twin in this
repo: no FastAPI, no IO, no timers — the frontend owns the playback clock,
and each ``RackState`` is plain data.

The one idea is that the switch joins the coolant loop, so the engine keeps
a heat ledger and an order:

* **The ledger.** Each step gives one switch an electrical budget by
  component (region id -> watts). ``heat_ledger`` multiplies by the eight
  switches and routes each component's heat by where it sits on the map: a
  part with a cold plate under it (``anatomy.on_cold_plate``) gives its heat
  to liquid, anything else gives it to air. Every heat source in the opened
  switch sits on the plate, so the air term comes out 0. It is computed,
  and the tests show that a load placed off the plate lands in air.
* **The fans.** ``fans_in_rack`` is eight times NVIDIA's listed fan-unit
  count for the SN6600-LD, which is "N/A": zero. The air-cooled SN6600 on
  the same ASIC lists five.
* **The order.** Flow is zero until the fill, at design value (8 x NVIDIA's
  5.7 lpm) from the verify step on, and no watt is drawn and no link is up
  before that. NVIDIA's manual: "Failure to fully flood the cooling system
  with liquid before powering on may cause significant damage."
* **The rise.** ``coolant_rise_c`` is Q = m_dot * cp * dT at the rack's
  flow, with assumed PG25 properties.

Sourced: 102.4 Tb/s, 128 ports, 3.3 kW typical with fully retimed optics,
5.7 lpm, no fan units (NVIDIA); eight per rack (Dell, via Techzine).
Illustrative: the split of 3.3 kW between optics, ASIC and management
board, the partial budgets during bring-up, the fill flow, the PG25
property values, and every timing.
"""

from __future__ import annotations

from twinkit import fluids

from .anatomy import SWITCHES_PER_RACK, on_cold_plate
from .leveling import L
from .models import Arithmetic, RackState

# --- the constants -----------------------------------------------------------

#: NVIDIA: Spectrum-6 throughput per switch.
SWITCH_TBPS = 102.4
#: NVIDIA: 128 ports of 800 Gb/s in 64 OSFP cages.
PORTS_PER_SWITCH = 128
CAGES_PER_SWITCH = 64
#: NVIDIA: typical power with fully retimed optics (2,790 W with TRO).
SWITCH_TYPICAL_WATTS = 3_300
#: NVIDIA: liquid flow rate per system; multiply by switches per rack.
SWITCH_FLOW_LPM = 5.7
#: NVIDIA's hardware table lists fan units for the SN6600-LD as N/A.
FAN_UNITS_PER_SWITCH = 0
RACK_UNITS_PER_SWITCH = 2
SUPPLY_MIN_C, SUPPLY_MAX_C = 17, 45
#: NVIDIA's air-cooled SN6600: same ASIC, 3RU, five fan units, 3.94 kW typical.
AIR_SIBLING_TYPICAL_WATTS = 3_940
AIR_SIBLING_FAN_UNITS = 5
AIR_SIBLING_RACK_UNITS = 3

#: NVIDIA names the coolant (PG25), not its properties. They are read from
#: the shared table: Dow's typical properties for DOWFROST at 30 % propylene
#: glycol by volume (``twinkit.fluids.DOWFROST_30V``), the nearest table to
#: PG25 that was opened.
COOLANT_FLUID = fluids.DOWFROST_30V
#: Temperature the properties are read at. Illustrative: a mid-loop coolant
#: temperature, and a printed row of the table (so nothing is interpolated).
COOLANT_DESIGN_TEMP_C = 40.0
COOLANT_DENSITY_KG_PER_L = fluids.rho(COOLANT_FLUID, COOLANT_DESIGN_TEMP_C) / 1000.0
COOLANT_CP_J_PER_KG_K = fluids.cp(COOLANT_FLUID, COOLANT_DESIGN_TEMP_C) * 1000.0
#: Illustrative reduced pump rate while the loop is being flooded.
FILL_FLOW_LPM = 16.0

SWITCHES = [f"sw-{i}" for i in range(1, SWITCHES_PER_RACK + 1)]
MANIFOLDS = ["manifold-supply", "manifold-return"]
#: Everything coolant passes through.
LOOP = ["cdu", *MANIFOLDS, *SWITCHES, "coldplate", "uqd"]

# Illustrative per-switch electrical budgets (watts, keyed by the region the
# component is drawn as). Only the last one's total is NVIDIA's figure.
_DARK: dict[str, int] = {}
_STANDBY = {"mgmt-board": 120}
_NOS_UP = {"mgmt-board": 160, "asic": 600}
_TRAINING = {"mgmt-board": 160, "asic": 1_100, "cages": CAGES_PER_SWITCH * 26}
_FULL = {"mgmt-board": 186, "asic": 1_450, "cages": CAGES_PER_SWITCH * 26}


# --- the arithmetic ----------------------------------------------------------


def heat_ledger(per_switch: dict[str, int]) -> tuple[int, int, int]:
    """(it_watts, liquid_watts, air_watts) for the rack.

    ``per_switch`` is one switch's electrical budget by region id. Heat is
    routed by the map: a component on the cold plate goes to liquid, a
    component with no plate under it goes to air."""
    it = sum(per_switch.values()) * SWITCHES_PER_RACK
    liquid = sum(w for rid, w in per_switch.items() if on_cold_plate(rid)) * SWITCHES_PER_RACK
    air = sum(w for rid, w in per_switch.items() if not on_cold_plate(rid)) * SWITCHES_PER_RACK
    return it, liquid, air


def rack_flow_lpm(switches: int = SWITCHES_PER_RACK) -> float:
    """NVIDIA: 'The Liquid Flow Rate should be multiplied according to the
    number of switches per rack.'"""
    return round(SWITCH_FLOW_LPM * switches, 1)


def rack_tbps(switches: int = SWITCHES_PER_RACK) -> float:
    return round(SWITCH_TBPS * switches, 1)


def fans_in_rack(switches: int = SWITCHES_PER_RACK) -> int:
    return FAN_UNITS_PER_SWITCH * switches


def coolant_rise_c(watts: int, flow_lpm: float) -> float:
    """Return-minus-supply temperature: Q = m_dot * cp * dT, solved for dT."""
    if flow_lpm == 0:
        return 0.0
    m_dot = flow_lpm / 60.0 * COOLANT_DENSITY_KG_PER_L
    return round(watts / (m_dot * COOLANT_CP_J_PER_KG_K), 1)


ARITHMETIC = Arithmetic(
    switches_per_rack=SWITCHES_PER_RACK,
    switch_tbps=SWITCH_TBPS,
    rack_tbps=rack_tbps(),
    ports_per_switch=PORTS_PER_SWITCH,
    switch_typical_watts=SWITCH_TYPICAL_WATTS,
    switch_flow_lpm=SWITCH_FLOW_LPM,
    rack_flow_lpm=rack_flow_lpm(),
    fan_units_per_switch=FAN_UNITS_PER_SWITCH,
    rack_units_per_switch=RACK_UNITS_PER_SWITCH,
    supply_min_c=SUPPLY_MIN_C,
    supply_max_c=SUPPLY_MAX_C,
    air_sibling_typical_watts=AIR_SIBLING_TYPICAL_WATTS,
    air_sibling_fan_units=AIR_SIBLING_FAN_UNITS,
    air_sibling_rack_units=AIR_SIBLING_RACK_UNITS,
)


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    per_switch: dict[str, int],
    flow_lpm: float,
    flooded: bool,
    elapsed: int,
    cost: int = 1,
    links: bool = False,
) -> RackState:
    it, liquid, air = heat_ledger(per_switch)
    return RackState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        switches_flooded=SWITCHES_PER_RACK if flooded else 0,
        flow_lpm=flow_lpm,
        it_watts=it,
        liquid_watts=liquid,
        air_watts=air,
        fans_in_rack=fans_in_rack(),
        coolant_rise_c=coolant_rise_c(liquid, flow_lpm),
        links_up=PORTS_PER_SWITCH * SWITCHES_PER_RACK if links else 0,
        switching_tbps=rack_tbps() if links else 0.0,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


def simulate() -> list[RackState]:
    """The rack's journey from dry and dark to carrying traffic, as pure data."""
    design = rack_flow_lpm()
    return [
        _state(
            step=0,
            phase="off",
            label="Racked, dry and dark",
            description=L(
                novice=(
                    "The rack is in place and nothing is running. The eight "
                    "switches are still in their crates or resting part-way "
                    "in. There is no liquid anywhere yet. Each switch left "
                    "the factory with its cooling passages filled with "
                    "nitrogen, a harmless gas, at a little above normal air "
                    "pressure. That is a simple test: if the pressure is "
                    "still there on arrival, nothing cracked or came loose "
                    "on the way. Look for what the map does not have. There "
                    "is no fan anywhere in it. These switches cannot cool "
                    "themselves with air at all, which is why the next few "
                    "steps are about pipes and not about networking."
                ),
                plain=(
                    "Nothing is running and the loop is dry. Each SN6600-LD "
                    "ships with its coolant circuit full of nitrogen at "
                    "slight pressure, so a leak from shipping shows as lost "
                    "pressure before any liquid is involved. The switches "
                    "have no fans and no power supplies, so there is nothing "
                    "they can do on their own: they need the rack's coolant "
                    "and the rack's busbar. All counters are zero."
                ),
                standard=(
                    "Dry and dark. Each SN6600-LD arrives with its coolant "
                    "circuit charged with nitrogen to at least 1 psi; a "
                    "module that arrives below that gets a pressure-hold "
                    "test (refill to 50 psi, wait 12 hours, expect more than "
                    "48 psi) before it goes near a manifold. The switch has "
                    "no fan units and no power supply units, so it cannot "
                    "run on a bench the way an air-cooled switch can. "
                    "Everything it needs comes from the rack: coolant "
                    "through two couplers and 48 V on a busbar. Flow, watts "
                    "and links are all zero, and the fan count is zero for a "
                    "different reason: there are none to count."
                ),
                technical=(
                    "t = 0. Loop dry; modules hold factory N2 at >= 1 psi "
                    "(else pressure-hold: 50 psi, 12 h, > 48 psi). No PSU, "
                    "no fan units (NVIDIA: N/A): no stand-alone operating "
                    "mode. flowLpm = 0, itWatts = 0, linksUp = 0, "
                    "fansInRack = 8 x 0."
                ),
                expert="Dry, dark, N2-charged. No PSU, no fans. All counters 0.",
            ),
            active=[],
            per_switch=_DARK,
            flow_lpm=0.0,
            flooded=False,
            elapsed=0,
        ),
        _state(
            step=1,
            phase="seat",
            label="Eight switches seated: couplers mate, clips land on the busbar",
            description=L(
                novice=(
                    "Each switch is slid into the rack and pushed home. Two "
                    "things connect at the back as it goes in, with no "
                    "hoses or cables to attach by hand. A pair of "
                    "self-sealing couplers plugs into the rack's two pipes, "
                    "one for cold liquid coming in and one for warm liquid "
                    "going out. A metal clip lands on the bar that will "
                    "carry electricity. Nothing flows yet in either: the "
                    "pump is off and the bar is not live. The nitrogen is "
                    "left inside on purpose. It will be pushed out by the "
                    "liquid in the next step, not let out into the room "
                    "first."
                ),
                plain=(
                    "All eight switches are pushed home. Each one's two "
                    "UQD8 couplers blind-mate with the supply and return "
                    "manifolds (no hoses), and its power clip lands on the "
                    "48 V busbar, which is still off. The nitrogen stays in "
                    "the switches for now; NVIDIA says not to purge it "
                    "before insertion. Flow and power are both still zero."
                ),
                standard=(
                    "The eight switches are seated. Each has one cold and "
                    "one hot UQD8 coupler that blind-mate into the rack "
                    "manifolds as the chassis goes in; NVIDIA's manual uses "
                    "no extension hoses and says not to purge the nitrogen "
                    "before insertion. The same motion lands the power "
                    "clip on the 48 V busbar, which stays de-energized. "
                    "The rack is now one plumbing circuit with eight "
                    "parallel branches and no liquid in it. Seating is "
                    "mechanical work, 33 kg per switch, and it is the last "
                    "step a person does by hand."
                ),
                technical=(
                    "8 x SN6600-LD seated: UQD8 v2 blind-mate, 1 cold + 1 "
                    "hot each, no hoses, N2 retained (NVIDIA). Busbar clips "
                    "engaged, bar de-energized. Eight parallel branches, "
                    "dry. flowLpm = 0, itWatts = 0."
                ),
                expert="Seated: UQD8 blind-mate x16, busbar clips on, bar dead. Dry.",
            ),
            active=[*SWITCHES, *MANIFOLDS, "uqd"],
            per_switch=_DARK,
            flow_lpm=0.0,
            flooded=False,
            elapsed=1_800,
            cost=2,
        ),
        _state(
            step=2,
            phase="fill",
            label="The loop floods and the nitrogen is vented",
            description=L(
                novice=(
                    "Now the liquid goes in. A pump unit under the "
                    "switches, called the CDU, pushes a mix of water and "
                    "propylene glycol (a kind of antifreeze) up the cold "
                    "pipe and into all eight switches. As the liquid "
                    "arrives it pushes the nitrogen ahead of it, and a "
                    "valve on the pump unit lets the gas escape. The valve "
                    "stays open until what reaches it is liquid with no "
                    "bubbles. This is the slowest part of the whole "
                    "start-up, and it has to be finished properly. A "
                    "pocket of gas left over a hot chip would carry no "
                    "heat away, and with no fans there is nothing else to "
                    "save the chip. The power is still off."
                ),
                plain=(
                    "The CDU fills the loop with PG25 (25% propylene "
                    "glycol, 75% water). The coolant pushes the factory "
                    "nitrogen out of each switch, and the CDU's "
                    "gas-release valve stays open until only liquid comes "
                    "through. This is the longest stage in the trace. It "
                    "cannot be rushed: a gas pocket over the ASIC removes "
                    "no heat, and the switch has no fans as a fallback. "
                    "Flow is at a reduced fill rate, and there are still "
                    "no watts."
                ),
                standard=(
                    "The CDU floods the loop. PG25, a 25% propylene glycol "
                    "mix, rises through the supply manifold into all eight "
                    "switches and displaces the factory nitrogen, which "
                    "leaves through the CDU's gas-release valve; the valve "
                    "stays open until only coolant is flowing. Each switch "
                    "holds just 340 ml, but the purge is the stage that "
                    "takes the time, and it is the one NVIDIA's manual "
                    "attaches a warranty warning to: failing to fully "
                    "flood the cooling system before powering on may cause "
                    "significant damage. In an air-cooled switch the "
                    "equivalent step does not exist. The twin holds its "
                    "longest dwell here. The busbar is still dead."
                ),
                technical=(
                    "CDU fill: PG25 displaces N2 through the gas-release "
                    "valve until bubble-free. 8 x 340 ml in the switches "
                    "plus manifolds. Reduced fill flow (16 lpm, "
                    "illustrative). switchesFlooded 0 -> 8. Max cycleCost. "
                    "itWatts = 0; NVIDIA: flood fully before power-on."
                ),
                expert="Flood PG25, vent N2 to bubble-free. Flooded 8/8. Max dwell. 0 W.",
            ),
            active=["cdu", *MANIFOLDS, *SWITCHES, "coldplate", "uqd"],
            per_switch=_DARK,
            flow_lpm=FILL_FLOW_LPM,
            flooded=True,
            elapsed=5_400,
            cost=6,
        ),
        _state(
            step=3,
            phase="verify",
            label="Flow verified: 45.6 litres a minute, no leaks",
            description=L(
                novice=(
                    "With the pipes full, the pump is brought up to "
                    "working speed and everything is checked. Each switch "
                    "needs 5.7 litres of liquid a minute, so eight of them "
                    "need 45.6. Every joint is looked at for drips. The "
                    "rack's controller, the small box at the top right, "
                    "now knows that liquid is moving through every switch. "
                    "That knowledge is the permission slip for the next "
                    "step. Until this moment the power stays off and no "
                    "network connection has been attempted, even though "
                    "the switches have been sitting in the rack for a "
                    "couple of hours."
                ),
                plain=(
                    "The CDU runs at design flow: 5.7 litres per minute "
                    "per switch, 45.6 for the rack, with the heat "
                    "exchanger now coupled to facility water. Every "
                    "connection is checked for leaks before power, as "
                    "NVIDIA's manual requires. The rack controller now has "
                    "what it needs to release the busbar. Watts and links "
                    "are still zero: flow comes strictly first."
                ),
                standard=(
                    "Design flow. NVIDIA's figure is 5.7 litres per minute "
                    "per switch, multiplied by the switches in the rack: "
                    "45.6 for eight, at a 16.5 psi drop that does not "
                    "multiply because the branches are in parallel. "
                    "Facility water is on the other side of the CDU's heat "
                    "exchanger, and every connection is checked for leaks "
                    "before any power is applied. This is the gate. From "
                    "here on the loop runs at this flow on every step, and "
                    "nothing before here drew a watt or raised a link. "
                    "Holding the busbar on a verified-flow signal is the "
                    "twin's reading of NVIDIA's instruction; Dell has not "
                    "published how its rack controller enforces it."
                ),
                technical=(
                    "flowLpm = 8 x 5.7 = 45.6 (NVIDIA: multiply per rack; "
                    "dP 16.5 psi, not additive). Supply 17-45 C allowed. "
                    "Leak check on all 16 couplers before power (NVIDIA). "
                    "Gate for busbar enable (twin's interlock; Dell "
                    "sequencing unpublished). itWatts = 0, linksUp = 0."
                ),
                expert="45.6 lpm verified, leak-checked. Gate open. Still 0 W, 0 links.",
            ),
            active=["rack-controller", "facility", *LOOP],
            per_switch=_DARK,
            flow_lpm=design,
            flooded=True,
            elapsed=7_200,
            cost=3,
        ),
        _state(
            step=4,
            phase="power",
            label="The 48 V busbar goes live",
            description=L(
                novice=(
                    "Now the electricity is switched on. The bar across "
                    "the top of the rack goes live at 48 volts, and each "
                    "switch's small built-in computer wakes up. The big "
                    "switching chip is still held off. About 120 watts per "
                    "switch is being used, and you can already see the "
                    "rule the rest of the trace follows: every watt of "
                    "electricity turns into heat, and all of that heat "
                    "shows up in the liquid column. The air column stays "
                    "at zero. The liquid warms by a fraction of a degree "
                    "on its way through."
                ),
                plain=(
                    "The rack energizes the 48 V busbar. In each switch "
                    "the BMC and the x86 management processor start; the "
                    "Spectrum-6 stays in reset. About 120 W per switch "
                    "(illustrative), 960 W for the rack, and the ledger "
                    "starts: all 960 W leave in coolant, none in air, "
                    "because the management board sits on the cold plate "
                    "like everything else."
                ),
                standard=(
                    "The busbar is energized and the first watts are "
                    "drawn. Each switch's BMC and 8-core x86 management "
                    "board come up; the Spectrum-6 is held in reset. The "
                    "twin budgets 120 W per switch here (illustrative), "
                    "960 W for the rack. The heat ledger opens with it, "
                    "and it routes heat by geometry: the management board "
                    "has the cold plate under it, so its watts go to "
                    "liquid. Nothing in the switch is off the plate, so "
                    "the air term is zero, and it will stay zero. Coolant "
                    "rise at this load is about 0.3 degrees C."
                ),
                technical=(
                    "48 VDC busbar on (40-60 V range). BMC + x86 up, ASIC "
                    "in reset. 8 x 120 W = 960 W (illustrative). Ledger: "
                    "liquidWatts = 960, airWatts = 0 (all sources on "
                    f"plate). dT = 960 / (0.775 kg/s x {COOLANT_CP_J_PER_KG_K:,.0f}) "
                    "= 0.3 C."
                ),
                expert="48 V on. BMC/CPU up, ASIC in reset. 960 W, all to liquid. dT 0.3 C.",
            ),
            active=["busbar", "rack-controller", "mgmt-board", "facility", *LOOP],
            per_switch=_STANDBY,
            flow_lpm=design,
            flooded=True,
            elapsed=7_260,
        ),
        _state(
            step=5,
            phase="nos",
            label="The network OS boots and programs the Spectrum-6",
            description=L(
                novice=(
                    "Each switch's built-in computer loads its operating "
                    "system, the software that runs the switch, and then "
                    "wakes the big switching chip and loads it with its "
                    "instructions. The chip is the hottest part of the "
                    "box, and it is now drawing power for the first time, "
                    "though it is not passing any data. Power use climbs "
                    "to about 760 watts a switch. The liquid is carrying "
                    "all of it. No connection to another machine is up "
                    "yet, because the plug-in modules at the front, which "
                    "turn electrical signals into light, are still off."
                ),
                plain=(
                    "The network operating system boots on the management "
                    "board and brings the Spectrum-6 out of reset. The "
                    "ASIC idles with no ports enabled: about 760 W per "
                    "switch, 6,080 W for the rack (illustrative). All of "
                    "it leaves in the coolant. The optics have not been "
                    "powered, so no link is up."
                ),
                standard=(
                    "The network operating system boots and programs the "
                    "ASIC. The Spectrum family runs NVIDIA Cumulus Linux "
                    "and SONiC; which builds Dell supports on the "
                    "SN6600-LD is not something this twin could confirm. "
                    "The Spectrum-6 leaves reset and loads its tables with "
                    "every port still disabled. The twin budgets 760 W "
                    "per switch at this point (illustrative), 6,080 W for "
                    "the rack, and the ASIC's share joins the liquid "
                    "column because the ASIC sits on the plate. Rise is "
                    "about 2 degrees C. Links are still zero."
                ),
                technical=(
                    "NOS up on the x86 board (Spectrum: Cumulus Linux / "
                    "SONiC; Dell's supported list unconfirmed). ASIC out "
                    "of reset, ports admin-down. 8 x 760 = 6,080 W "
                    "(illustrative), all liquid. dT 2.0 C. linksUp = 0."
                ),
                expert="NOS up, ASIC programmed, ports down. 6.1 kW to liquid. dT 2.0 C.",
            ),
            active=["busbar", "mgmt-board", "asic", "facility", *LOOP],
            per_switch=_NOS_UP,
            flow_lpm=design,
            flooded=True,
            elapsed=7_500,
            cost=2,
        ),
        _state(
            step=6,
            phase="linktrain",
            label="Optics power up and 1,024 ports train",
            description=L(
                novice=(
                    "Now the front of each switch comes alive. Each of "
                    "its 64 sockets holds a module that turns electrical "
                    "signals into light for the fibre cables, and each "
                    "module uses about 26 watts. That sounds small, but "
                    "there are 512 of them in the rack, and together they "
                    "use more electricity than the main chips do. In an "
                    "ordinary switch, fans blow air across fins on every "
                    "module. Here a cooled metal plate presses on each "
                    "one. Each socket carries two connections, and every "
                    "connection now tunes itself to its cable and its "
                    "partner at the far end. When that finishes, all "
                    "1,024 connections in the rack are up. This is the "
                    "first moment the rack is a network, and it comes "
                    "more than two hours after the first switch was "
                    "pushed in."
                ),
                plain=(
                    "The optics are powered and the ports train. Each of "
                    "the 64 cages per switch holds a module of roughly "
                    "26 W (illustrative), which is more heat in total "
                    "than the ASIC. The cages have riding heat sinks on "
                    "the coolant circuit, so this heat also leaves in "
                    "liquid. 128 ports per switch, 1,024 for the rack, "
                    "come up. About 23.4 kW now, all of it in the liquid "
                    "column. Links are the last thing to arrive, after "
                    "flow, power and software."
                ),
                standard=(
                    "The optics power up and the links train. Each switch "
                    "has 64 OSFP cages, two 800 Gb/s ports apiece on "
                    "200G-class lanes, and the modules are the largest "
                    "heat source in the box: the twin budgets 26 W each "
                    "(illustrative), 1,664 W per switch against 1,100 W "
                    "for the ASIC at this stage. The cages are NVIDIA's "
                    "RHS type, a riding heat sink that belongs to the "
                    "cage and sits on the coolant circuit, so the modules' "
                    "heat goes the same way as the ASIC's. All 1,024 "
                    "ports in the rack come up. This is the second half "
                    "of the one idea: links are the last thing in the "
                    "sequence, and flow was the first. The rack draws "
                    "about 23.4 kW and the coolant rises 7.7 degrees C."
                ),
                technical=(
                    "64 x OSFP (RHS cages on the coolant circuit) per "
                    "switch, 2 x 800G each on 200G lanes; 8 x 128 = "
                    "1,024 ports train. Budget 64 x 26 W optics + 1,100 W "
                    "ASIC + 160 W board = 2,924 W per switch "
                    "(illustrative split), 23,392 W rack, all liquid. "
                    "dT 7.7 C. linksUp 0 -> 1,024."
                ),
                expert="Optics on (RHS cages on plate), 1,024 ports train. 23.4 kW liquid. dT 7.7 C.",
            ),
            active=["busbar", "mgmt-board", "asic", "cages", "facility", *LOOP],
            per_switch=_TRAINING,
            flow_lpm=design,
            flooded=True,
            elapsed=7_800,
            cost=4,
            links=True,
        ),
        _state(
            step=7,
            phase="traffic",
            label="Line rate: 26.4 kW in, 26.4 kW out in coolant, none to air",
            description=L(
                novice=(
                    "The rack is carrying data at full speed: 819.2 "
                    "terabits every second across the eight switches. "
                    "Each switch is using about 3,300 watts, the figure "
                    "its maker publishes, so the rack uses 26,400. Now "
                    "read the two columns. Electricity in: 26,400 watts. "
                    "Heat carried off by the liquid: 26,400 watts. Heat "
                    "blown into the room: zero, and fans: zero. The "
                    "liquid goes in cold and comes out about 9 degrees "
                    "warmer, and that is the entire cooling system. The "
                    "same eight switches in their air-cooled form would "
                    "need 40 fans and half as much rack space again, and "
                    "would put over 31,000 watts of warm air into the "
                    "room."
                ),
                plain=(
                    "Full load. Each switch draws NVIDIA's typical 3.3 kW "
                    "(with fully retimed optics), so the rack draws "
                    "26.4 kW and carries 819.2 Tb/s. The ledger: "
                    "26,400 W electrical, 26,400 W to liquid, 0 W to air, "
                    "0 fans. Coolant rises 8.7 degrees C at 45.6 l/min. "
                    "Eight air-cooled SN6600 on the same chip would be "
                    "24U instead of 16U, with 40 fans and 31.5 kW going "
                    "into room air."
                ),
                standard=(
                    "The one idea, in numbers. The rack forwards at line "
                    "rate, 8 x 102.4 = 819.2 Tb/s, and each switch draws "
                    "the 3.3 kW NVIDIA lists as typical with fully "
                    "retimed optics: 26.4 kW for the rack. Every "
                    "component that turns that into heat sits on the "
                    "cold-plate circuit, so the ledger closes with "
                    "nothing left over: 26,400 W to liquid, 0 W to air, "
                    "from a rack with 0 fans. At 45.6 litres per minute "
                    "the coolant leaves 8.7 degrees C warmer than it "
                    "arrived. The air-cooled SN6600 carries the same "
                    "Spectrum-6 in 3RU with five fans and a 3.94 kW "
                    "typical draw, so eight of those are 24U, 40 fans "
                    "and 31.5 kW into the room. The ledger counts heat "
                    "by where components sit; warmth radiating from the "
                    "chassis skin is real, unpublished and not modelled."
                ),
                technical=(
                    "8 x 3,300 W (NVIDIA typical, FRO) = 26,400 W; 8 x "
                    "102.4 = 819.2 Tb/s. Ledger: liquidWatts = itWatts = "
                    "26,400, airWatts = 0, fansInRack = 0. dT = 26,400 / "
                    f"(45.6/60 x {COOLANT_DENSITY_KG_PER_L:.2f} x "
                    f"{COOLANT_CP_J_PER_KG_K:,.0f}) = 8.7 C (Dow's 30% glycol "
                    "table for PG25). Air sibling x8: 24U, 40 fans, 31,520 W "
                    "to air. Chassis-skin loss unmodelled."
                ),
                expert="819.2 Tb/s. 26.4 kW in = 26.4 kW liquid, 0 air, 0 fans. dT 8.7 C at 45.6 lpm.",
            ),
            active=["busbar", "rack-controller", "mgmt-board", "asic", "cages", "facility", *LOOP],
            per_switch=_FULL,
            flow_lpm=design,
            flooded=True,
            elapsed=8_100,
            cost=2,
            links=True,
        ),
        _state(
            step=8,
            phase="steady",
            label="Steady: the network rack is one more branch of the loop",
            description=L(
                novice=(
                    "An hour later nothing has changed, and that is the "
                    "result. The switches keep passing data, the liquid "
                    "keeps carrying 26,400 watts away, and the room's air "
                    "is not involved. To the building, this rack of "
                    "network switches now looks like the racks of AI "
                    "servers beside it: a thing you feed cold liquid and "
                    "electricity, and get warm liquid back from. It also "
                    "means the network now depends on the pumps. If the "
                    "liquid stops, there is no fan to keep a switch "
                    "alive while someone fixes it."
                ),
                plain=(
                    "Steady state: 819.2 Tb/s, 26.4 kW, all of it leaving "
                    "in 45.6 l/min of coolant, 8.7 degrees C warmer on "
                    "the return. The network rack is now plumbed and "
                    "powered like the GPU racks it connects. The price "
                    "is a dependency: with no fans, a switch has no "
                    "fallback if flow stops, so the loop's pumps and "
                    "leak detection become part of the network's "
                    "availability."
                ),
                standard=(
                    "Steady state. Nothing moves on the counters: "
                    "819.2 Tb/s, 26.4 kW, 45.6 litres per minute, an "
                    "8.7 degree rise, air and fans at zero. To the "
                    "facility the networking rack is now one more branch "
                    "of the same loop that cools the GPU racks, at about "
                    "a quarter of one's heat. The cost is stated "
                    "plainly: a fanless switch has no degraded mode. "
                    "Loss of flow is loss of the switch, so pump "
                    "redundancy, leak detection and the order this trace "
                    "followed are now part of how available the network "
                    "is. What the switch does on a loss of flow is not "
                    "in the pages of NVIDIA's manual this twin read."
                ),
                technical=(
                    "Steady: 819.2 Tb/s, 26,400 W = liquidWatts, "
                    "airWatts 0, 45.6 lpm, dT 8.7 C. Rack is a loop "
                    "branch at ~26 kW. No fan fallback: flow loss = "
                    "switch loss; behaviour on flow loss not documented "
                    "in the sources read."
                ),
                expert="Steady. 26.4 kW liquid, 0 air. No fan fallback: flow is availability.",
            ),
            active=["busbar", "rack-controller", "mgmt-board", "asic", "cages", "facility", *LOOP],
            per_switch=_FULL,
            flow_lpm=design,
            flooded=True,
            elapsed=11_700,
            links=True,
        ),
    ]
