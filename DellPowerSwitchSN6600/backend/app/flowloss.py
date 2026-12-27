"""Loss of flow on a switch with no fans (TI-062). Pure: no FastAPI, no IO,
no timers.

With the pumps stopped, one switch's electrical power goes into the mass that
happens to be there: its cold plates and the coolant standing inside them.
One lumped temperature for that mass gives

    t_limit = C x headroom / P

NVIDIA's: 3.3 kW typical, 340 ml of coolant per switch, the ASIC temperature
bands (warning from 100 °C, firmware shutdown from 110 °C, hardware shutdown
from 120 °C), five fan units with N+1 redundancy on the air-cooled SN6600.
The twin's estimates: the copper mass and its heat capacity, the headroom in
plate-and-coolant temperature, that the junction rises degree for degree with
the plate, that power holds until the shutdown, and that the rack then removes
busbar power. NVIDIA's pages read do not say what the switch does on loss of
flow; the temperature bands are what it says about a hot ASIC.
"""

from __future__ import annotations

from .engine import (
    COOLANT_CP_J_PER_KG_K,
    COOLANT_DENSITY_KG_PER_L,
    COOLANT_DESIGN_TEMP_C,
    LOOP,
    SWITCHES,
    SWITCH_TYPICAL_WATTS,
    _FULL,
    _STANDBY,
    coolant_rise_c,
    fans_in_rack,
    heat_ledger,
    rack_flow_lpm,
    rack_tbps,
    simulate,
    AIR_SIBLING_FAN_UNITS,
    PORTS_PER_SWITCH,
)
from .anatomy import SWITCHES_PER_RACK
from .leveling import L
from .models import (
    FlowLossResponse,
    FlowLossState,
    RackState,
    RideThroughCase,
    SourceLink,
    ThermalBand,
)

FLOW_LOST = "flow-lost"

#: Estimate: copper in one switch's cold plates. No mass is published.
COPPER_KG = 1.5
#: Textbook specific heat of copper; the plate material is not published.
COPPER_CP_J_PER_KG_K = 385.0
#: NVIDIA: total coolant volume of one SN6600-LD.
TRAPPED_COOLANT_L = 0.34
#: Estimate: how far the plate-and-coolant temperature can rise before the
#: ASIC junction reaches NVIDIA's firmware shutdown.
HEADROOM_K = 30.0
#: Illustrative lumped temperature while the coolant flows.
START_TEMP_C = COOLANT_DESIGN_TEMP_C
#: NVIDIA: ASIC temperature bands of the SN6000 family.
ASIC_WARNING_C, ASIC_FIRMWARE_SHUTDOWN_C, ASIC_HARDWARE_SHUTDOWN_C = 100, 110, 120

#: What the page's two controls offer.
COOLANT_OPTIONS_L = (TRAPPED_COOLANT_L, 0.5, 1.0)
HEADROOM_OPTIONS_K = (15.0, 20.0, HEADROOM_K, 40.0)


def heat_capacity_j_per_k(
    coolant_l: float = TRAPPED_COOLANT_L, copper_kg: float = COPPER_KG
) -> float:
    """Heat capacity of one switch's cold plates and standing coolant. The
    coolant figures are ``twinkit.fluids``' at the design temperature."""
    coolant = coolant_l * COOLANT_DENSITY_KG_PER_L * COOLANT_CP_J_PER_KG_K
    return copper_kg * COPPER_CP_J_PER_KG_K + coolant


def ride_through_s(watts: float, heat_capacity: float, headroom_k: float) -> float:
    """Seconds for ``watts`` to warm ``heat_capacity`` (J/K) by ``headroom_k``."""
    if watts <= 0 or heat_capacity <= 0 or headroom_k <= 0:
        raise ValueError("watts, heat capacity and headroom must be positive")
    return heat_capacity * headroom_k / watts


# --- the trace ---------------------------------------------------------------

#: Lumped heat capacity and times for the default assumptions.
_C = heat_capacity_j_per_k()
_T_SHUTDOWN = ride_through_s(SWITCH_TYPICAL_WATTS, _C, HEADROOM_K)
#: The warning band starts 10 K of junction below the firmware shutdown.
_WARNING_HEADROOM_K = HEADROOM_K - (ASIC_FIRMWARE_SHUTDOWN_C - ASIC_WARNING_C)
_T_WARNING = ride_through_s(SWITCH_TYPICAL_WATTS, _C, _WARNING_HEADROOM_K)
_T_HEATING = _T_WARNING / 2
#: Illustrative: how long the repair and the restart take.
_REPAIR_S = 1_800


def _temp_at(seconds: float) -> float:
    return START_TEMP_C + SWITCH_TYPICAL_WATTS * seconds / _C


def flow_lost() -> list[RackState]:
    """The healthy trace, then the pumps stop, then the restart."""
    trace = simulate()
    last = trace[-1]
    design = rack_flow_lpm()
    stop = last.elapsed_seconds + 3_600
    wet = ["coldplate", "uqd", *SWITCHES]
    hot = ["busbar", "mgmt-board", "asic", "cages", "cdu", *wet]

    def step(
        phase: str,
        label: str,
        description: str,
        *,
        active: list[str],
        per_switch: dict[str, int],
        flow: float,
        links: bool,
        elapsed: int,
        since: float | None,
        verified: bool,
        cost: int = 2,
    ) -> FlowLossState:
        it, liquid, air = heat_ledger(per_switch)
        temp = START_TEMP_C if since is None else _temp_at(since)
        return FlowLossState(
            step=last.step + 1 + len(added),
            phase=phase,
            label=label,
            description=description,
            active_regions=active,
            switches_flooded=SWITCHES_PER_RACK,
            flow_lpm=flow,
            it_watts=it,
            liquid_watts=liquid,
            air_watts=air,
            fans_in_rack=fans_in_rack(),
            coolant_rise_c=coolant_rise_c(liquid, flow),
            links_up=PORTS_PER_SWITCH * SWITCHES_PER_RACK if links else 0,
            switching_tbps=rack_tbps() if links else 0.0,
            elapsed_seconds=elapsed,
            cycle_cost=cost,
            coolant_temp_c=round(temp, 1),
            seconds_since_flow_lost=None if since is None else round(since, 1),
            heat_stored_kj=round((temp - START_TEMP_C) * _C / 1000.0, 1),
            flow_verified=verified,
        )

    added: list[FlowLossState] = []
    added.append(step(
        "flowlost",
        "Both pumps stop with the rack at full load",
        L(
            novice=(
                "Something stops both pumps: a power fault at the pump unit, "
                "say. The liquid stands still in the pipes. The switches "
                "know nothing yet and keep working at full power, so the "
                "rack is still making 26,400 watts of heat. None of it is "
                "being carried away now. It can only go into the metal "
                "plates and the small amount of liquid inside each switch, "
                "about a third of a litre. There is no fan to fall back on."
            ),
            plain=(
                "Both CDU pumps stop (the twin's example fault). Flow is "
                "zero, but each switch still draws 3.3 kW and every link is "
                "up. The heat has nowhere to go except the cold plates and "
                "the 340 ml of coolant standing in each switch."
            ),
            standard=(
                "Loss of flow. Both pumps stop (the twin's example; a single "
                "failure in an N+1 pump set would not do this) with the rack "
                "at 26.4 kW. From this instant each switch's 3.3 kW goes "
                "into its own cold plates and the 340 ml of coolant inside "
                "it, about 1.9 kJ for every degree. Links are still up and "
                "nothing on the rack meter but flow has changed yet."
            ),
            technical=(
                "t = 0: q -> 0, P = 3.3 kW per switch held. C = 1.5 kg Cu x "
                "385 (est.) + 0.34 L coolant (NVIDIA volume, Dow PG30 "
                "properties) = 1.93 kJ/K. dT/dt = P/C = 1.7 K/s. Pump "
                "spin-down ignored."
            ),
            expert="q = 0 at 3.3 kW/switch. C = 1.93 kJ/K, 1.7 K/s.",
        ),
        active=hot, per_switch=_FULL, flow=0.0, links=True,
        elapsed=stop, since=0.0, verified=False,
    ))
    added.append(step(
        "heating",
        "Standing coolant warms by 1.7 degrees a second",
        L(
            novice=(
                "Six seconds later the plates and the standing liquid are "
                "already ten degrees warmer. Nothing has gone wrong that a "
                "person on the network could see: all the connections are "
                "still up. Heat is simply piling up, about one and a half "
                "degrees or more every second, and there is very little "
                "material to soak it up."
            ),
            plain=(
                "About 6 seconds in, the lumped plate-and-coolant "
                "temperature has risen 10 °C, to 50 °C. Links are still up. "
                "The rise is steady because the twin holds power constant."
            ),
            standard=(
                "Six seconds in. The lumped temperature has risen 10 K to "
                "50 °C, and each switch is holding about 19 kJ it could not "
                "shed. No link has dropped and no packet is lost yet, which "
                "is why a traffic graph gives no warning here. The sum uses "
                "one temperature for plate and coolant; the ASIC's junction "
                "heats ahead of it."
            ),
            technical=(
                "t = 5.85 s: T_lump = 50 C, E = P t = 19.3 kJ per switch. "
                "Lumped model; junction-to-plate transient not modelled."
            ),
            expert="5.9 s: 50 C lumped, 19 kJ stored, links up.",
        ),
        active=hot, per_switch=_FULL, flow=0.0, links=True,
        elapsed=stop + round(_T_HEATING), since=_T_HEATING, verified=False,
    ))
    added.append(step(
        "warning",
        "ASIC high-temperature warning: performance may degrade",
        L(
            novice=(
                "After about 12 seconds the main chip reaches the "
                "temperature its maker calls a high-temperature warning, 100 "
                "degrees. The maker says the switch may now run more slowly. "
                "The twin keeps the connections up and the power the same, "
                "because nothing published says how much it slows. There are "
                "only about 6 seconds left, far too few for a person to walk "
                "over and fix a pump."
            ),
            plain=(
                "About 12 seconds in, the ASIC is taken to reach 100 °C, "
                "NVIDIA's warning band, where performance may degrade. No "
                "slowdown is modelled: how much the switch sheds is not "
                "published. About 6 seconds remain."
            ),
            standard=(
                "The warning band. NVIDIA's SN6000 manual puts a high "
                "temperature warning at 100 to 109 °C on the ASIC, with "
                "performance that may degrade. The twin assumes the junction "
                "gets there at 60 °C of plate and coolant, 11.7 s after the "
                "pumps stop. It does not model a throttle: no figure for one "
                "is published, and power shed here would stretch the time."
            ),
            technical=(
                "t = 11.7 s: T_j taken as 100 C (junction tracks the lump, "
                "assumption), NVIDIA warning 100-109 C. P held; throttle "
                "depth unpublished."
            ),
            expert="11.7 s: ASIC warning band (100 C). No throttle modelled.",
        ),
        active=["asic", "mgmt-board", "cdu", *wet], per_switch=_FULL, flow=0.0,
        links=True, elapsed=stop + round(_T_WARNING), since=_T_WARNING,
        verified=False,
    ))
    added.append(step(
        "shutdown",
        "Firmware shuts the ASICs down and every link drops",
        L(
            novice=(
                "About 18 seconds after the pumps stopped, the chip reaches "
                "110 degrees. The switch's own software turns the chip off to "
                "save it, and all 1,024 connections go down at once, in all "
                "eight switches. The twin then assumes the rack turns the "
                "electricity off, for the same reason it waited for liquid "
                "before turning it on. So a network that was fine 18 seconds "
                "ago is now completely down."
            ),
            plain=(
                "About 17.5 seconds after the pumps stopped, the ASIC is "
                "taken to reach 110 °C, where NVIDIA says firmware shuts it "
                "down. All 1,024 links drop. The twin then has the rack "
                "remove busbar power (an assumption)."
            ),
            standard=(
                "Protective shutdown, 17.5 s after the pumps stopped. At 110 "
                "°C NVIDIA's manual lists a firmware-driven ASIC shutdown, "
                "with a hardware one at 120 °C behind it. All eight switches "
                "heat alike, so all 1,024 links drop together. Each switch "
                "holds about 58 kJ. Removing busbar power afterwards is the "
                "twin's reading of its own interlock; no published sequence "
                "was found. The 17.5 s is a high estimate for the junction, "
                "which heats ahead of the plate."
            ),
            technical=(
                "t = C dT/P = 1.93 kJ/K x 30 K / 3.3 kW = 17.5 s. T_j = 110 "
                "C: firmware ASIC shutdown (NVIDIA); 120 C hardware. linksUp "
                "-> 0. Busbar drop assumed. E = 57.9 kJ per switch."
            ),
            expert="17.5 s: firmware ASIC trip at 110 C, 0 links, busbar off (assumed).",
        ),
        active=["asic", "rack-controller", "cdu", *wet], per_switch={},
        flow=0.0, links=False, elapsed=stop + round(_T_SHUTDOWN),
        since=_T_SHUTDOWN, verified=False, cost=4,
    ))
    added.append(step(
        "restore",
        "Pumps restarted: coolant moves again, power stays off",
        L(
            novice=(
                "Someone finds the fault and restarts the pumps. Liquid moves "
                "again and carries away the heat that was trapped. The "
                "electricity stays off. Seeing a pump running is not enough: "
                "the same checks as on the first day come first."
            ),
            plain=(
                "The pumps are restarted after an illustrative half hour. "
                "Flow is back at 45.6 L/min and the plates cool to where "
                "they began. No switch is powered yet."
            ),
            standard=(
                "Flow restored after an illustrative 30 minutes. The "
                "standing heat leaves with the coolant and the plates return "
                "to their flowing temperature. The busbar stays off: a "
                "running pump is not yet verified flow in eight branches."
            ),
            technical=(
                "q = 45.6 L/min (illustrative 30 min repair). T_lump back to "
                "40 C. itWatts = 0, flow unverified."
            ),
            expert="q restored, unverified. 0 W.",
        ),
        active=["cdu", *LOOP[1:]], per_switch={}, flow=design, links=False,
        elapsed=stop + _REPAIR_S, since=None, verified=False,
    ))
    added.append(step(
        "reverify",
        "Flow verified and leak-checked again",
        L(
            novice=(
                "The rack's controller confirms that liquid is moving through "
                "every switch at the right rate, and the joints are checked "
                "for drips. Only now is the electricity allowed back on. It "
                "is the same order as the first time the rack was started."
            ),
            plain=(
                "Design flow is confirmed in the loop and the connections "
                "are checked for leaks, the same gate as at first bring-up. "
                "Still no power."
            ),
            standard=(
                "The bring-up gate again: 45.6 L/min verified and the "
                "connections checked for leaks before any power. NVIDIA "
                "states the leak check for first power-on; applying it to a "
                "restart, and holding the busbar on a flow signal, are the "
                "twin's reading."
            ),
            technical=(
                "Verify: 8 x 5.7 L/min, leak check. Busbar interlock as at "
                "bring-up (twin's). itWatts = 0."
            ),
            expert="Flow re-verified, gate open. 0 W.",
        ),
        active=["rack-controller", "facility", *LOOP], per_switch={},
        flow=design, links=False, elapsed=stop + _REPAIR_S + 900, since=None,
        verified=True,
    ))
    added.append(step(
        "repower",
        "Busbar live again, ASICs held in reset",
        L(
            novice=(
                "The electricity comes back on and each switch's small "
                "built-in computer wakes up. The main chip is still held off "
                "while the software starts, as it was the first time."
            ),
            plain=(
                "The busbar is energized again. The management boards boot "
                "and the ASICs stay in reset: 960 W for the rack, all of it "
                "into moving coolant."
            ),
            standard=(
                "Power returns behind verified flow. The management boards "
                "come up first with the ASICs in reset, 960 W for the rack "
                "(illustrative), and the ledger closes in coolant again."
            ),
            technical=(
                "48 V on, 8 x 120 W (illustrative), ASIC in reset, dT 0.3 C."
            ),
            expert="48 V on. 960 W, ASIC in reset.",
        ),
        active=["busbar", "rack-controller", "mgmt-board", "facility", *LOOP],
        per_switch=_STANDBY, flow=design, links=False,
        elapsed=stop + _REPAIR_S + 960, since=None, verified=True,
    ))
    added.append(step(
        "relink",
        "Software loaded and 1,024 links trained again",
        L(
            novice=(
                "The switches load their software, wake their chips and "
                "reconnect all 1,024 cables' worth of links. The network is "
                "back. About eighteen seconds without liquid caused it; "
                "getting it back took the repair and then a fresh start-up "
                "of many minutes. The repair and restart times here are "
                "made up for the example."
            ),
            plain=(
                "The network OS reloads, the ASICs leave reset and the ports "
                "train. The rack is back at 819.2 Tb/s and 26.4 kW."
            ),
            standard=(
                "Back to line rate: 819.2 Tb/s, 26.4 kW, 45.6 L/min, 8.7 °C "
                "rise. The outage lasted the repair plus a second bring-up "
                "from the verify step, not the 18 seconds it took to cause. "
                "Every time here after the shutdown is illustrative."
            ),
            technical=(
                "NOS up, ports train, 1,024 links, 26,400 W liquid. Restart "
                "timings illustrative."
            ),
            expert="Relinked: 819.2 Tb/s. Outage >> 17.5 s.",
        ),
        active=["busbar", "rack-controller", "mgmt-board", "asic", "cages",
                "facility", *LOOP],
        per_switch=_FULL, flow=design, links=True,
        elapsed=stop + _REPAIR_S + 1_260, since=None, verified=True,
    ))
    return [*trace, *added]


# --- the calculator ----------------------------------------------------------


def response() -> FlowLossResponse:
    """The ride-through time over the offered assumptions, with the context."""
    cases = [
        RideThroughCase(
            coolant_l=v,
            headroom_k=h,
            heat_capacity_j_per_k=round(heat_capacity_j_per_k(v), 0),
            seconds=round(
                ride_through_s(SWITCH_TYPICAL_WATTS, heat_capacity_j_per_k(v), h), 1
            ),
        )
        for v in COOLANT_OPTIONS_L
        for h in HEADROOM_OPTIONS_K
    ]
    return FlowLossResponse(
        switch_watts=SWITCH_TYPICAL_WATTS,
        copper_kg=COPPER_KG,
        copper_cp_j_per_kg_k=COPPER_CP_J_PER_KG_K,
        default_coolant_l=TRAPPED_COOLANT_L,
        default_headroom_k=HEADROOM_K,
        default_seconds=round(_T_SHUTDOWN, 1),
        start_temp_c=START_TEMP_C,
        limit_temp_c=START_TEMP_C + HEADROOM_K,
        coolant_options_l=list(COOLANT_OPTIONS_L),
        headroom_options_k=list(HEADROOM_OPTIONS_K),
        cases=cases,
        bands=[
            ThermalBand(asic_c="Up to 99 °C", status="Normal",
                        action="Standard operation"),
            ThermalBand(asic_c="100 to 109 °C", status="High temperature warning",
                        action="Performance may degrade"),
            ThermalBand(asic_c="110 to 119 °C", status="Critical temperature",
                        action="Firmware shuts the ASIC down"),
            ThermalBand(asic_c="120 °C and above", status="Critical over-temperature",
                        action="Hardware shuts the ASIC down"),
        ],
        intro=L(
            novice=(
                "If the pumps stop, the heat from a switch can only go into "
                "its metal cooling plates and the little liquid inside it. "
                "Change how much liquid and how much warming room you "
                "assume: the answer stays under a minute every time."
            ),
            standard=(
                "Time from pump stop to protective shutdown for one switch: "
                "heat capacity times temperature headroom, divided by 3.3 "
                "kW. Change the two least certain inputs; every setting "
                "offered gives under a minute."
            ),
            expert="t = C dT / P per switch. All offered settings < 60 s.",
        ),
        air_cooled=L(
            novice=(
                "The air-cooled version of this switch has "
                f"{AIR_SIBLING_FAN_UNITS} fan units, one more than it needs. "
                "If one fails, the others carry on and you get a warning to "
                "replace it, not a countdown. While swapping it, NVIDIA says "
                "not to leave the slot empty for more than 60 seconds."
            ),
            standard=(
                f"The air-cooled SN6600 lists {AIR_SIBLING_FAN_UNITS} fan "
                "units, N+1 redundant. One failed fan is a warning to replace "
                "it, not a countdown, although NVIDIA says not to leave its "
                "slot empty for more than 60 seconds during the swap."
            ),
            expert=f"SN6600 air: {AIR_SIBLING_FAN_UNITS} fans, N+1; hot swap slot open <= 60 s.",
        ),
        protection=L(
            novice=(
                "What protects a real rack is that the pump unit has a spare "
                "pump, so one failure does not stop the liquid. This twin "
                "could not confirm how many pumps Dell's unit for this rack "
                "has. The cooling unit twin lets you try pump failures."
            ),
            standard=(
                "What protects a rack in practice is a CDU with redundant "
                "pumps, so that one failure never becomes a stopped loop. "
                "Whether the CDU in Dell's networking PowerRack has them was "
                "not confirmed here; the CDU twin models an N+1 set."
            ),
            expert="Mitigation: N+1 CDU pumps (Dell networking rack's count unconfirmed).",
        ),
        provenance=L(
            novice=(
                "The maker publishes the power, the liquid volume and the "
                "temperatures at which the chip warns and shuts down. The "
                "weight of the copper and the warming room are this twin's "
                "guesses, and nothing published says what the switch does "
                "when flow stops."
            ),
            standard=(
                "NVIDIA's: 3.3 kW, 340 ml per switch, the ASIC temperature "
                "bands. Estimates: 1.5 kg of copper at 385 J/(kg·K), the "
                "headroom, a junction that rises with the plate, constant "
                "power, and heat lost through the chassis skin ignored. No "
                "published loss-of-flow behaviour was found."
            ),
            expert="NVIDIA: P, V, T_j bands. Est.: Cu mass, headroom, coupling.",
        ),
        sources=[
            SourceLink(
                label="NVIDIA SN6000 manual: thermal threshold definitions",
                url="https://networking-docs.nvidia.com/sn6000hw/thermal-threshold-definitions",
            ),
            SourceLink(
                label="NVIDIA SN6000 manual: liquid cooling specifications",
                url="https://networking-docs.nvidia.com/sn6000hw/liquid-cooling-specifications",
            ),
            SourceLink(
                label="NVIDIA SN6000 manual: specifications (SN6600 fans)",
                url="https://networking-docs.nvidia.com/sn6000hw/specifications",
            ),
            SourceLink(
                label="NVIDIA SN6000 manual: fan unit replacement",
                url="https://networking-docs.nvidia.com/sn6000hw/fru-replacements",
            ),
        ],
    )
