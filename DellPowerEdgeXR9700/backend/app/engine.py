"""Pure trace engine for the PowerEdge XR9700.

``simulate()`` returns the deterministic trace of a sealed outdoor server
from a cold-soaked start at -40 °C, through going on air, to the hottest
afternoon it is rated for. Same purity rule as every other twin in this
repo: no FastAPI, no IO, no timers, no randomness. The frontend owns the
playback clock, and each ``PowerOnState`` is plain data the renderer
consumes. ``cycle_cost`` marks the long stage (the hot afternoon) so the UI
dwells on it.

The one idea is a seal. No outside air passes through the enclosure, so the
heat ledger has one exit: every component is looked up on the map, heat
made inside the enclosure goes to the outer exchanger once the pump is
running (or soaks into cold metal before it is), and only a component the
map does not place inside the enclosure could be carried off by outside
air. There is none, so ``vented_watts`` and the airflow computed from it
are zero on every step.

The honest cost is computed, not asserted: with ambient air as the only
sink, silicon temperature is ambient plus solar rise plus two thermal
resistances times the load, and the margin to the limit is smallest when
the weather is hottest. Dell publishes the ratings (-40 to 46 °C, IP66, up
to 15 sectors). The sequence, the wattages, the thermal resistances, the
pump control and the cold-start threshold are this twin's illustrative
model, calibrated so that the model's own limit lands near Dell's rating;
favor a correct mental model over measured numbers (project scope
guardrail).
"""

from __future__ import annotations

from .anatomy import ANATOMY, MAX_SECTORS, RATED_MAX_C, RATED_MIN_C
from .leveling import L
from .models import HEAT_KINDS, PowerOnState

# --- Illustrative thermal model (none of these are Dell figures) ----------
#: Silicon temperature the model treats as the limit, °C.
SILICON_LIMIT_C = 95.0
#: Coolant-to-ambient resistance of the outer exchanger at full pump, K/W.
R_SHELL_K_PER_W = 0.05
#: SoC-to-coolant resistance of the cold plate, K/W (applied to SoC watts).
R_PLATE_K_PER_W = 0.08
#: Extra rise of the exchanger's surroundings in direct sun, K.
SOLAR_RISE_C = 8.0
#: Coolant temperature the pump control holds when the weather allows, °C.
COOLANT_TARGET_C = 45.0
#: The pump never runs slower than this fraction of full flow.
MIN_PUMP_FRACTION = 0.10
#: The model will not start the SoC below this temperature, °C.
COLD_BOOT_MIN_C = 0.0
#: Heat capacity of the board, plate and coolant the heater warms, J/K.
WARMED_MASS_J_PER_K = 3600.0
#: Air-side constants for turning vented heat into an airflow figure.
AIR_J_PER_M3_K = 1.2 * 1005.0
AIR_RISE_K = 15.0
M3S_TO_CFM = 2118.88

_BY_ID = {r.id: r for r in ANATOMY.regions}
_ENCLOSURE = _BY_ID["enclosure"]


def _inside(region_id: str) -> bool:
    """True if the map draws this heat source wholly inside the enclosure."""
    r = _BY_ID.get(region_id)
    if r is None or r.kind not in HEAT_KINDS:
        return False
    e = _ENCLOSURE
    return e.x < r.x and r.x + r.w < e.x + e.w and e.y < r.y and r.y + r.h < e.y + e.h


def heat_ledger(budget: dict[str, int], pump_on: bool) -> tuple[int, int, int, int]:
    """(inside, shell, warming, vented) watts for one electrical budget.

    ``budget`` maps a region id to the watts it dissipates. Heat is routed by
    where the map puts the component. A component inside the sealed
    enclosure has one way out: with the pump running its heat reaches the
    outer exchanger (``shell``); with the pump off it soaks into the cold
    metal around it (``warming``). A component the map does not place inside
    the enclosure is not sealed in, and its heat is carried off by outside
    air (``vented``). The anatomy has no such component."""
    sealed = sum(w for rid, w in budget.items() if _inside(rid))
    vented = sum(w for rid, w in budget.items() if not _inside(rid))
    shell = sealed if pump_on else 0
    warming = 0 if pump_on else sealed
    return sealed + vented, shell, warming, vented


def airflow_cfm(vented_watts: int) -> float:
    """Outside air needed to carry ``vented_watts`` at a 15 K rise, in CFM."""
    return round(vented_watts / (AIR_J_PER_M3_K * AIR_RISE_K) * M3S_TO_CFM, 1)


def loop_point(shell_watts: int, ambient_c: float, sun: bool) -> tuple[float, int]:
    """(coolant °C, pump %) for a heat load and a day.

    At full flow the coolant sits ``shell_watts * R_SHELL`` above its
    surroundings. When that is cooler than the target, the control slows the
    pump (modeled as resistance rising in proportion) to hold the target,
    down to a minimum speed. When it is hotter, the pump is already flat out
    and there is nothing more to give."""
    sink = ambient_c + (SOLAR_RISE_C if sun else 0.0)
    full_rise = shell_watts * R_SHELL_K_PER_W
    if sink + full_rise >= COOLANT_TARGET_C:
        return round(sink + full_rise, 1), 100
    fraction = max(MIN_PUMP_FRACTION, full_rise / (COOLANT_TARGET_C - sink))
    return round(sink + full_rise / fraction, 1), round(fraction * 100)


def silicon_c(budget: dict[str, int], ambient_c: float, sun: bool) -> float:
    """SoC temperature with the pump running: coolant plus the plate's rise."""
    _, shell, _, _ = heat_ledger(budget, pump_on=True)
    coolant, _ = loop_point(shell, ambient_c, sun)
    return round(coolant + budget.get("soc", 0) * R_PLATE_K_PER_W, 1)


def max_ambient_c(budget: dict[str, int], sun: bool) -> float:
    """The hottest outside air at which ``budget`` stays within the limit."""
    _, shell, _, _ = heat_ledger(budget, pump_on=True)
    return round(
        SILICON_LIMIT_C
        - budget.get("soc", 0) * R_PLATE_K_PER_W
        - shell * R_SHELL_K_PER_W
        - (SOLAR_RISE_C if sun else 0.0),
        1,
    )


def preheat_seconds(budget: dict[str, int], start_c: float) -> int:
    """Seconds for ``budget`` (pump off) to warm the board to the start
    threshold: energy = heat capacity x temperature rise."""
    _, _, warming, _ = heat_ledger(budget, pump_on=False)
    return round(WARMED_MASS_J_PER_K * (COLD_BOOT_MIN_C - start_c) / warming)


# Illustrative electrical budgets, watts by region id.
_STANDBY = {"idrac": 8, "power-conv": 2}
_PREHEAT = {"idrac": 8, "power-conv": 6, "heater": 120}
_BOOT = {"idrac": 10, "power-conv": 18, "soc": 110, "memory": 15,
         "fronthaul": 10, "storage": 5, "pump": 2}
_ON_AIR = {"idrac": 10, "power-conv": 30, "soc": 170, "memory": 22,
           "fronthaul": 40, "storage": 5, "pump": 2}
_LOAD = {"idrac": 10, "power-conv": 42, "soc": 240, "memory": 30,
         "fronthaul": 45, "storage": 8, "pump": 10}
_HOT = {"idrac": 10, "power-conv": 42, "soc": 240, "memory": 30,
        "fronthaul": 45, "storage": 8, "pump": 15}

#: The loop, lit whenever the pump runs: plate, pump, exchanger, the air.
LOOP = ["coldplate", "pump", "exchanger", "outside-air"]

_STANDBY_SECONDS = 60
_PREHEAT_END = _STANDBY_SECONDS + preheat_seconds(_PREHEAT, RATED_MIN_C)


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    budget: dict[str, int],
    ambient: float,
    elapsed: int,
    pump_on: bool = True,
    sun: bool = False,
    soak_c: float | None = None,
    sectors: int = 0,
    cost: int = 1,
) -> PowerOnState:
    inside, shell, warming, vented = heat_ledger(budget, pump_on)
    if pump_on:
        coolant, pump_pct = loop_point(shell, ambient, sun)
        silicon = silicon_c(budget, ambient, sun)
    else:
        # Pump off: board, plate and coolant are one lump at the soak value.
        coolant = silicon = ambient if soak_c is None else soak_c
        pump_pct = 0
    return PowerOnState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        ambient_c=ambient,
        sun_on_shell=sun,
        inside_watts=inside,
        shell_watts=shell,
        warming_watts=warming,
        vented_watts=vented,
        outside_air_through_enclosure_cfm=airflow_cfm(vented),
        heater_watts=budget.get("heater", 0),
        pump_percent=pump_pct,
        coolant_c=coolant,
        silicon_c=silicon,
        headroom_c=round(SILICON_LIMIT_C - silicon, 1),
        sectors_on_air=sectors,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


def simulate() -> list[PowerOnState]:
    """The box's journey from a frozen start to its hottest rated day."""
    return [
        _state(
            step=0,
            phase="off",
            label="Mounted, sealed and dark at -40 °C",
            description=L(
                novice=(
                    "It is a winter morning before dawn, and the air is 40 "
                    "degrees below freezing. The box has been bolted to its "
                    "pole and its cables are plugged in, but it has no "
                    "power yet, so everything inside it is exactly as cold "
                    "as the air outside. Look at the drawing: the big "
                    "rectangle is the sealed case, and there is no opening "
                    "in it anywhere. No vent, no fan, no filter. That is "
                    "the point of this machine, and it is also why starting "
                    "it on a morning like this takes some care. Dell "
                    "announced the XR9700 in February 2026 and said it "
                    "would be on sale in the second half of that year. We "
                    "could not confirm that it has shipped, so what you "
                    "are watching is a model of the design and not a "
                    "recording of a real one."
                ),
                plain=(
                    "A winter morning at -40 °C, the bottom of Dell's rated "
                    "range. The box is mounted and cabled but has no power, "
                    "so its electronics are as cold as the air. The "
                    "enclosure has no vent, fan or filter: nothing lets "
                    "outside air in. Dell announced the XR9700 in February "
                    "2026 with availability stated for the second half of "
                    "2026; shipment is not confirmed here, and this trace "
                    "models the design."
                ),
                standard=(
                    "A winter morning at -40 °C, the bottom of the range "
                    "Dell rates the XR9700 for. The box hangs on its pole "
                    "with power and fibre connected through sealed entries "
                    "and nothing energized, so the board, the coolant and "
                    "the shell are all cold-soaked to the air temperature. "
                    "The enclosure is fully closed: IP66, no vent, no "
                    "filter, no fan drawing outside air through it. The "
                    "counter for outside air through the enclosure reads "
                    "zero here and will read zero on every step. Dell "
                    "announced the product on February 25, 2026 and said "
                    "it would be globally available in the second half of "
                    "2026; this twin could not confirm shipment, so the "
                    "trace models the announced design, with illustrative "
                    "wattages and temperatures."
                ),
                technical=(
                    "Cold soak at -40 °C (rated minimum). Mounted, cabled "
                    "through sealed entries, unpowered; board, coolant and "
                    "shell at ambient. IP66 enclosure, no air path. "
                    "Announced 2026-02-25, GA stated 2H 2026, shipment "
                    "unconfirmed; values illustrative."
                ),
                expert=(
                    "Cold-soaked at -40 °C, unpowered, sealed. Announced; "
                    "shipment unconfirmed. Illustrative values."
                ),
            ),
            active=[],
            budget={},
            ambient=RATED_MIN_C,
            elapsed=0,
            pump_on=False,
        ),
        _state(
            step=1,
            phase="standby",
            label="Site power arrives and the management controller wakes alone",
            description=L(
                novice=(
                    "Electricity reaches the box through one of the sealed "
                    "cable entries at the bottom. The main processor does "
                    "not start. A much smaller computer inside, called the "
                    "iDRAC, wakes up by itself on a trickle of power. Its "
                    "job is to look after the big one, and its first act "
                    "is to read the temperature sensors. They all say the "
                    "same thing: 40 below. The iDRAC decides that is too "
                    "cold to start the main chip, and holds it off. That "
                    "decision, and the temperature at which it would "
                    "change its mind, are our model of how such a box "
                    "would behave; Dell has not published the details."
                ),
                plain=(
                    "Power arrives through a sealed entry and only the "
                    "iDRAC wakes: the small always-on management "
                    "controller that supervises the server. It reads the "
                    "temperature sensors, finds the board at -40 °C, and "
                    "holds the main processor off. A few watts are being "
                    "used, and with the pump stopped they simply soak "
                    "into the cold metal. The hold-off rule is this "
                    "twin's model; Dell has not published the cold-start "
                    "sequence."
                ),
                standard=(
                    "Site power arrives through a sealed cable entry, and "
                    "the only thing that wakes is the iDRAC (integrated "
                    "Dell Remote Access Controller: the small always-on "
                    "computer that supervises a PowerEdge server, the "
                    "subject of this repo's iDRAC twin). It reads the "
                    "board's temperature sensors, finds everything at -40 "
                    "°C, and holds the host off. About ten watts are "
                    "flowing, and with the pump stopped none of it is "
                    "reaching the outer exchanger: the ledger books it as "
                    "warming, heat soaking into cold metal. Dell documents "
                    "iDRAC on this server and the -40 °C rating; that the "
                    "controller gates the host on temperature, and the 0 "
                    "°C threshold used here, are the twin's reading of how "
                    "a box with a heater module would be sequenced."
                ),
                technical=(
                    "Standby rail up; iDRAC boots alone, reads sensors at "
                    "-40 °C, holds host power. ~10 W, pump off, all booked "
                    "as warmingWatts. Temperature-gated host release and "
                    "the 0 °C threshold are modeled, not published."
                ),
                expert=(
                    "Standby: iDRAC only, host held at -40 °C. ~10 W into "
                    "thermal mass. Gating modeled."
                ),
            ),
            active=["cable-seals", "power-conv", "idrac"],
            budget=_STANDBY,
            ambient=RATED_MIN_C,
            elapsed=_STANDBY_SECONDS,
            pump_on=False,
        ),
        _state(
            step=2,
            phase="preheat",
            label="The heater warms the board while the pump stays off",
            description=L(
                novice=(
                    "Now the heater switches on. It works like the heated "
                    "rear window of a car: electricity goes in, warmth "
                    "comes out, and the frozen electronics slowly climb "
                    "from 40 below to the freezing point of water. This "
                    "takes about twenty minutes in our model. Notice what "
                    "is not happening: the pump is still off. The cooling "
                    "liquid exists to carry heat out to the cold air, "
                    "which is exactly what you do not want while you are "
                    "trying to warm things up. So the liquid sits still, "
                    "and the sealed case that normally makes cooling "
                    "harder now helps, by keeping the heater's warmth in. "
                    "A trade report says the XR9700 has a heater module; "
                    "the timing and the wattage here are our own "
                    "illustration."
                ),
                plain=(
                    "The heater module switches on and the board warms "
                    "from -40 °C toward 0 °C, about twenty minutes in "
                    "this model. The pump stays off on purpose: the loop "
                    "exists to move heat to the outside air, which would "
                    "undo the heater's work. With the coolant still, the "
                    "sealed enclosure keeps the warmth in. A heater "
                    "module is reported for the XR9700; its wattage, the "
                    "threshold and the timing here are illustrative."
                ),
                standard=(
                    "The heater module switches on. The Mobile Network "
                    "reports that the XR9700 pairs its liquid loop with an "
                    "intelligent heater module to cover both thermal "
                    "extremes; this step is the twin's model of what that "
                    "module is for. About 120 W warms the board, the cold "
                    "plate and the coolant in it from -40 °C to the "
                    "model's 0 °C start threshold, and the time that takes "
                    "is arithmetic: heat capacity times temperature rise, "
                    "divided by power, about eighteen minutes here. The "
                    "pump stays off, because the loop's whole job is to "
                    "carry heat to the outside air, and running it now "
                    "would pour the heater's output into a -40 °C morning. "
                    "So the ledger still reads zero at the exchanger and "
                    "books every watt as warming. The seal that makes a "
                    "hot day hard makes this step easier: there is no "
                    "draught through the box to steal the heat."
                ),
                technical=(
                    "Heater on (~120 W, illustrative), pump off. Lumped "
                    "mass (3.6 kJ/K, illustrative) from -40 to 0 °C: t = "
                    "C·ΔT/P ≈ 18 min. shellWatts == 0, warmingWatts == "
                    "insideWatts. Heater module reported (The Mobile "
                    "Network); sequence and values modeled."
                ),
                expert=(
                    "Preheat: ~120 W into 3.6 kJ/K, -40 to 0 °C in ~18 "
                    "min. Pump off, nothing to the shell. Modeled."
                ),
            ),
            active=["cable-seals", "power-conv", "idrac", "heater", "coldplate"],
            budget=_PREHEAT,
            ambient=RATED_MIN_C,
            elapsed=_PREHEAT_END,
            pump_on=False,
            soak_c=COLD_BOOT_MIN_C,
            cost=4,
        ),
        _state(
            step=3,
            phase="boot",
            label="The pump starts and the Xeon 6 SoC boots",
            description=L(
                novice=(
                    "The electronics are warm enough. The heater switches "
                    "off, and two things start together: the main "
                    "processor and the pump. The processor runs its "
                    "start-up checks and loads its operating system, and "
                    "as it works it makes heat of its own, more than the "
                    "heater did. The pump begins to push the liquid "
                    "round: past the hot chip, out through the wall to "
                    "the metal heat exchanger on the outside, and back. "
                    "From this moment the two heat counters agree: the "
                    "heat leaving at the outside surface equals the "
                    "power being used inside, to the watt. In our model "
                    "the pump is only turning at a tenth of its speed. "
                    "The air outside is so cold that if the liquid moved "
                    "any faster it would chill the chip it is supposed "
                    "to be looking after."
                ),
                plain=(
                    "At the start threshold the heater switches off and "
                    "the host is released. The Xeon 6 SoC boots, and the "
                    "pump starts at its minimum speed. From here on the "
                    "ledger has one exit: heat rejected at the outer "
                    "exchanger equals the power dissipated inside. The "
                    "pump crawls because the outside air is at -40 °C; "
                    "the model slows it so the loop does not overcool "
                    "the board. That control is the twin's reading."
                ),
                standard=(
                    "At the threshold the iDRAC switches the heater off "
                    "and releases the host. The Xeon 6 SoC runs its "
                    "firmware, trains its memory and boots the operating "
                    "system, and now makes more heat than the heater did. "
                    "The pump starts with it, and the ledger changes "
                    "character: with coolant moving, every watt "
                    "dissipated inside the enclosure reaches the outer "
                    "exchanger, so shell heat equals inside power exactly "
                    "and the warming term drops to zero. In the model the "
                    "pump runs at a tenth of full speed. The exchanger is "
                    "sized for a 46 °C afternoon, and at -40 °C it is far "
                    "too good: at full flow it would hold the coolant "
                    "below freezing, so the control throttles the flow "
                    "and lets the loop run warm. Dell has not published a "
                    "pump control scheme; this one is illustrative, and "
                    "it is there because a sealed box must manage both "
                    "ends of the range with the same hardware."
                ),
                technical=(
                    "Host released at 0 °C; heater off; SoC firmware, "
                    "memory training, OS boot (~170 W inside, "
                    "illustrative). Pump at 10% minimum: loop_point() "
                    "throttles flow against a -40 °C sink. shellWatts == "
                    "insideWatts from here; warmingWatts == 0. Pump "
                    "control modeled."
                ),
                expert=(
                    "Host up at 0 °C, heater off, pump at 10%. Shell = "
                    "inside from here. Pump law modeled."
                ),
            ),
            active=["cable-seals", "power-conv", "idrac", "soc", "memory",
                    "storage", *LOOP],
            budget=_BOOT,
            ambient=RATED_MIN_C,
            elapsed=_PREHEAT_END + 240,
            cost=2,
        ),
        _state(
            step=4,
            phase="onair",
            label="Cloud RAN starts and 15 sectors go on air",
            description=L(
                novice=(
                    "The computer is running, and now it starts the job "
                    "it was put on the pole to do. A mobile phone mast "
                    "has two halves: the radios and antennas at the top, "
                    "and a computer that works out what the radios should "
                    "send and makes sense of what they receive. This box "
                    "is that computer. Its network ports light up, it "
                    "connects to the radios over fibre-optic cable, and "
                    "the mast begins to carry phone calls and data. Each "
                    "direction an antenna faces is called a sector, and "
                    "Dell says one of these boxes can serve up to 15 of "
                    "them, depending on how it is set up. Nobody had to "
                    "climb the pole with a laptop to make this happen: "
                    "the box fetched its own settings over the network."
                ),
                plain=(
                    "The Cloud RAN software starts: the part of a 5G "
                    "base station that used to be a dedicated appliance, "
                    "running here as software on the Xeon. The fronthaul "
                    "ports link to the radio units on the mast, and the "
                    "sectors go on air, up to 15 per server by Dell's "
                    "figure. iDRAC's zero-touch provisioning means the "
                    "box pulled its configuration from the network, with "
                    "no engineer on site beyond the one who mounted it."
                ),
                standard=(
                    "The host is up and the radio software starts. Cloud "
                    "RAN moves a base station's baseband processing (the "
                    "distributed unit, which turns user data into the "
                    "samples a radio transmits and back) from a dedicated "
                    "appliance onto a general-purpose server; vRAN Boost, "
                    "the accelerator integrated in the Xeon 6 SoC, does "
                    "the forward error correction that dominates that "
                    "work. The fronthaul ports link to the radio units on "
                    "the mast and the sectors go on air: 15 here, the "
                    "maximum Dell quotes per server, depending on "
                    "configuration. Dell says the XR9700 runs the same "
                    "Cloud RAN software validated on its indoor sibling, "
                    "the XR8720t, and that iDRAC provides zero-touch "
                    "provisioning, so the box configured itself from the "
                    "network. Load has risen to about 280 W in this "
                    "illustrative trace, all of it leaving at the "
                    "exchanger, and it is still -40 °C outside, so the "
                    "pump is still crawling."
                ),
                technical=(
                    "Cloud RAN DU stack up; vRAN Boost handles FEC; "
                    "fronthaul links to the RUs; sectorsOnAir 0 to 15 "
                    "(Dell's maximum, configuration-dependent). ZTP via "
                    "iDRAC. ~280 W inside (illustrative), all at the "
                    "shell; pump still near minimum at -40 °C."
                ),
                expert=(
                    "DU stack up, 15 sectors on air, ZTP. ~280 W, shell = "
                    "inside, pump near minimum."
                ),
            ),
            active=["cable-seals", "power-conv", "idrac", "soc", "memory",
                    "storage", "fronthaul", *LOOP],
            budget=_ON_AIR,
            ambient=RATED_MIN_C,
            elapsed=_PREHEAT_END + 600,
            sectors=MAX_SECTORS,
            cost=2,
        ),
        _state(
            step=5,
            phase="load",
            label="A working day: every watt leaves through the sealed shell",
            description=L(
                novice=(
                    "The story now skips ahead several months to an "
                    "ordinary spring day, 20 °C and overcast. The box is "
                    "busy: the mast is carrying a full load of traffic, "
                    "and the same computer is also running an AI job, "
                    "perhaps studying video from a camera at the "
                    "junction below. It is using close to 400 watts, "
                    "about as much as a small microwave oven, and all of "
                    "that becomes heat. Now look at the counters, "
                    "because this is the whole idea of the machine. Heat "
                    "leaving at the outside surface: equal to the power "
                    "used inside, exactly. Outside air passing through "
                    "the box: zero. The roadside dust, the rain and the "
                    "salt are all out there in that air, and none of it "
                    "gets in, because the air itself never gets in. Heat "
                    "crosses the wall as warm liquid in a pipe. Air does "
                    "not cross it at all."
                ),
                plain=(
                    "The trace skips ahead to a mild day, 20 °C and "
                    "overcast, with the site busy: full radio traffic "
                    "plus AI inference on the same processor. About 385 "
                    "W is dissipated inside the enclosure, and the ledger "
                    "shows where it goes: all of it is rejected at the "
                    "outer exchanger, and none is carried out by air, "
                    "because no outside air passes through the box. The "
                    "pump runs at about three quarters speed to hold the "
                    "coolant at its target, and the processor has some "
                    "30 °C of margin."
                ),
                standard=(
                    "The trace skips ahead to a mild working day: 20 °C, "
                    "overcast, the radio workload at full traffic and "
                    "edge AI inference (Dell names real-time video "
                    "analytics among the uses) running beside it on the "
                    "same Xeon through Intel AMX. About 385 W is "
                    "dissipated inside the enclosure in this illustrative "
                    "trace. This is the step the twin exists for. The "
                    "heat rejected at the outer exchanger equals the "
                    "power dissipated inside, exactly, and the outside "
                    "air through the enclosure is zero: the engine routes "
                    "each component's heat by where the map draws it, "
                    "every one is inside the sealed wall, and so nothing "
                    "is left for an air stream to carry. Compare the "
                    "air-cooled XR servers in this repo's PhysicsXR app, "
                    "which pull outside air through a dust filter that "
                    "fouls and has to be changed. This box deletes the "
                    "filter by deleting the airflow. The pump is at about "
                    "77% holding the coolant at its 45 °C target, and the "
                    "silicon sits roughly 30 °C under its limit."
                ),
                technical=(
                    "Mild day, 20 °C, no sun: RAN at full traffic plus "
                    "AMX inference, ~385 W inside (illustrative). "
                    "shellWatts == insideWatts, ventedWatts == 0, "
                    "outsideAirThroughEnclosureCfm == 0, each computed "
                    "by routing per-region heat against the map. Pump "
                    "~77% holding 45 °C coolant; headroom ~31 °C."
                ),
                expert=(
                    "20 °C, ~385 W. Shell = inside, zero outside air "
                    "through the box. Pump ~77%, ~31 °C headroom."
                ),
            ),
            active=["enclosure", "cable-seals", "power-conv", "idrac", "soc",
                    "memory", "storage", "fronthaul", *LOOP],
            budget=_LOAD,
            ambient=20.0,
            elapsed=_PREHEAT_END + 600 + 120 * 86_400,
            sectors=MAX_SECTORS,
            cost=3,
        ),
        _state(
            step=6,
            phase="hotday",
            label="The hottest rated afternoon: 46 °C in full sun",
            description=L(
                novice=(
                    "Skip ahead again, to the worst afternoon of summer: "
                    "46 °C in the shade, and the box is not in the shade. "
                    "This is the hottest weather Dell says it is built "
                    "for, and this is where sealing a computer shows its "
                    "price. A computer in a data centre gives its heat to "
                    "air or water that somebody keeps cool. This one can "
                    "only give its heat to the air around the pole, and "
                    "heat only flows from hot things to cooler things. "
                    "So for the heat to leave, the liquid has to be "
                    "hotter than the hot air, and the chip has to be "
                    "hotter than the liquid. The pump is now running "
                    "flat out and has nothing more to give. Look at the "
                    "margin counter: the chip is only a couple of degrees "
                    "below its limit. It is still working, all 15 sectors "
                    "are still on air, and still no outside air has "
                    "entered the box. But there is no spare, and that is "
                    "the honest cost of the seal. The temperatures "
                    "inside are our model; the 46 °C rating is Dell's."
                ),
                plain=(
                    "The trace skips to the top of Dell's rated range: "
                    "46 °C with the sun on the shell. Ambient air is the "
                    "only heat sink, and heat only flows downhill, so "
                    "the coolant must run hotter than the air and the "
                    "silicon hotter than the coolant. The pump is at "
                    "100%, the coolant is in the mid 70s, and the "
                    "processor is about 2 °C under the model's limit. "
                    "Everything still works and the seal still holds, "
                    "but the margin is nearly gone, and past this point "
                    "the only lever left would be shedding load. The "
                    "internal temperatures are illustrative; the 46 °C "
                    "figure is Dell's."
                ),
                standard=(
                    "The trace skips to the top of the rated range: 46 "
                    "°C outside, with direct sun on the shell, which "
                    "reports say Dell's rating accounts for. This is the "
                    "longest stage in the trace and the honest cost of "
                    "the idea. A data hall hands a server air or water "
                    "at a temperature somebody chose. A sealed box on a "
                    "pole has only the weather, and heat flows only "
                    "toward something cooler, so the stack of "
                    "temperatures has to stand on top of the day: 46 °C "
                    "of air, an illustrative 8 °C for the sun, about 20 "
                    "°C across the exchanger to the coolant, about 19 °C "
                    "across the cold plate to the silicon. That puts the "
                    "processor near 93 °C against a modeled 95 °C limit. "
                    "The pump is at 100% and has nothing more to give. "
                    "All 15 sectors are still on air, the ledger still "
                    "closes, and no outside air has entered the "
                    "enclosure; what has run out is margin. The model's "
                    "own ceiling for this load works out at about 48 °C, "
                    "close to Dell's rating because its resistances were "
                    "chosen to land there, not because Dell published "
                    "them. Past the ceiling, the only lever a sealed box "
                    "has is to shed load; that is the twin's reading, "
                    "and Dell has not described its behaviour above 46 "
                    "°C."
                ),
                technical=(
                    "Max dwell. 46 °C ambient + 8 K solar (illustrative), "
                    "~390 W: coolant ≈ 73.5 °C (R_shell 0.05 K/W), "
                    "silicon ≈ 92.7 °C (R_plate 0.08 K/W on 240 W) vs a "
                    "95 °C modeled limit; pump 100%. max_ambient_c() for "
                    "this load ≈ 48 °C, calibrated to sit near Dell's "
                    "rating. Ledger closed, zero outside air through the "
                    "enclosure, 15 sectors up. Behaviour above rating "
                    "unpublished."
                ),
                expert=(
                    "46 °C + sun, ~390 W, pump 100%. Silicon ~93 °C, "
                    "~2 °C headroom. Ledger closed, seal intact. Model "
                    "ceiling ~48 °C."
                ),
            ),
            active=["enclosure", "cable-seals", "power-conv", "idrac", "soc",
                    "memory", "storage", "fronthaul", *LOOP],
            budget=_HOT,
            ambient=RATED_MAX_C,
            sun=True,
            elapsed=_PREHEAT_END + 600 + 200 * 86_400,
            sectors=MAX_SECTORS,
            cost=6,
        ),
        _state(
            step=7,
            phase="evening",
            label="Evening: the sun goes down and the margin comes back",
            description=L(
                novice=(
                    "A few hours later the sun has set and the air has "
                    "cooled to 30 °C. Nothing inside the box has changed: "
                    "the same work, the same 15 sectors, the same power, "
                    "the pump still running at full speed. But the chip "
                    "is now more than 25 degrees below its limit instead "
                    "of 2. That tells you what was squeezing it this "
                    "afternoon. It was not the workload. It was the "
                    "weather. A sealed computer is tied to the day "
                    "outside in a way an indoor one never is. In "
                    "exchange, through a frozen morning, a spring day "
                    "and a scorching afternoon, the counter for outside "
                    "air through the box never moved from zero. Remember "
                    "that this is a model of an announced product; we "
                    "could not confirm that the XR9700 has shipped."
                ),
                plain=(
                    "By evening it is 30 °C and the sun is off the "
                    "shell. The load is unchanged, the pump is still at "
                    "100%, and the processor's margin is back to about "
                    "26 °C. The difference from the afternoon is "
                    "entirely the weather: with ambient as the only "
                    "sink, the box's thermal margin follows the day. "
                    "Across the whole trace, from -40 to 46 °C, outside "
                    "air through the enclosure stayed at zero. Announced "
                    "February 2026; shipment not confirmed here."
                ),
                standard=(
                    "By evening the air is at 30 °C and the sun is off "
                    "the shell. The workload has not changed: the same "
                    "390 W, the same 15 sectors, the pump still at 100%. "
                    "The silicon has fallen to about 69 °C and the "
                    "margin is back to roughly 26 °C. Every degree of "
                    "that recovery came from outside the box, which is "
                    "the lesson of the last two steps taken together: a "
                    "sealed server's thermal margin is a property of the "
                    "weather as much as of the hardware. What the seal "
                    "buys in return is on the other counter. From a -40 "
                    "°C start to a 46 °C afternoon, outside air through "
                    "the enclosure was zero on every step, so there is "
                    "no filter to foul, no fan bearing in the dust and "
                    "no salt on the board. Dell announced the XR9700 on "
                    "February 25, 2026 and said it would be globally "
                    "available in the second half of 2026; this twin "
                    "could not confirm shipment, and its wattages and "
                    "temperatures are illustrative."
                ),
                technical=(
                    "30 °C, no solar, same ~390 W: coolant ≈ 49.5 °C, "
                    "silicon ≈ 68.7 °C, headroom ≈ 26 °C, pump 100%. "
                    "Margin tracks the sink. "
                    "outsideAirThroughEnclosureCfm == 0 on all steps. "
                    "Announced 2026-02-25; shipment unconfirmed; "
                    "illustrative values."
                ),
                expert=(
                    "30 °C, no sun, same load: ~26 °C headroom. Margin "
                    "follows the weather; zero outside air throughout."
                ),
            ),
            active=["cable-seals", "power-conv", "idrac", "soc", "memory",
                    "storage", "fronthaul", *LOOP],
            budget=_HOT,
            ambient=30.0,
            elapsed=_PREHEAT_END + 600 + 200 * 86_400 + 6 * 3600,
            sectors=MAX_SECTORS,
        ),
    ]
