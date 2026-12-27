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
sink, the margin to the limit is smallest when the weather is hottest. In
shade the silicon sits at ambient plus two thermal resistances times the
load. The sunlit afternoon solves an energy balance on the shell
(``weather.py``: paint, orientation, wind, sky temperature, a design day)
and reports its worst quarter-hour. Dell publishes the ratings (-40 to 46 °C, IP66, up
to 15 sectors). The sequence, the wattages, the thermal resistances, the
pump control and the cold-start threshold are this twin's illustrative
model, calibrated so that the model's own limit lands near Dell's rating;
favor a correct mental model over measured numbers (project scope
guardrail).
"""

from __future__ import annotations

from twinkit import air

from .anatomy import ANATOMY, MAX_SECTORS, RATED_MAX_C, RATED_MIN_C
from .leveling import L
from .models import (HEAT_KINDS, PowerOnState, WeatherHour, WeatherResponse,
                     WeatherWind)
from .ridethrough import bracket
from .weather import (DesignDay, Peak, Shell, absorbed_sun_w, calibrate_a_conv,
                      design_day, design_day_peak, pole_mounted_faces,
                      shell_temperature, sky_temperature_c)

# --- Illustrative thermal model (none of these are Dell figures) ----------
#: Silicon temperature the model treats as the limit, °C.
SILICON_LIMIT_C = 95.0
#: Coolant-to-ambient resistance of the outer exchanger at full pump, K/W.
R_SHELL_K_PER_W = 0.05
#: SoC-to-coolant resistance of the cold plate, K/W (applied to SoC watts).
R_PLATE_K_PER_W = 0.08
#: The flat "sun" the model used before the shell balance, K. Legacy: no
#: trace step reads it. A regression test keeps the old 92.7 °C reproducible.
SOLAR_RISE_C = 8.0
#: Coolant-to-shell resistance inside the exchanger at full pump, K/W.
R_IN_K_PER_W = 0.01
#: The reference the finned area is calibrated to: no sun, this breeze, this
#: air. There the balance gives R_SHELL_K_PER_W exactly.
REF_WIND_MS = 1.0
REF_AIR_C = 46.0
#: The installer's levers: paint absorptance, where the broad faces point,
#: and the wind the site can count on.
PAINTS: dict[str, float] = {"white": 0.25, "gray": 0.5, "dark": 0.9}
ORIENTATIONS: tuple[str, ...] = ("ew", "ns")
WINDS_MS: dict[str, float] = {"calm": 0.0, "breeze": 1.0, "windy": 3.0}
DEFAULT_PAINT, DEFAULT_ORIENTATION, DEFAULT_WIND = "gray", "ew", "breeze"
#: Coolant temperature the pump control holds when the weather allows, °C.
COOLANT_TARGET_C = 45.0
#: The pump never runs slower than this fraction of full flow.
MIN_PUMP_FRACTION = 0.10
#: The model will not start the SoC below this temperature, °C.
COLD_BOOT_MIN_C = 0.0
#: Heat capacity of the board, plate and coolant the heater warms, J/K: an
#: estimate, about 4 kg of aluminium, not the whole box. The trace warms it
#: with no leak to the shell; ``coldstart.py`` adds one.
WARMED_MASS_J_PER_K = 3600.0
#: Air-side constants for turning vented heat into an airflow figure.
AIR_J_PER_M3_K = air.CONSTANT_DENSITY * air.CP_AIR  # 1206 J/(m3 K), twinkit.air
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


def _throttle(base_c: float, full_rise: float) -> tuple[float, int]:
    """(coolant °C, pump %): the pump as thermostat above ``base_c``, the
    temperature the throttled resistance stands on."""
    if base_c + full_rise >= COOLANT_TARGET_C:
        return round(base_c + full_rise, 1), 100
    fraction = max(MIN_PUMP_FRACTION, full_rise / (COOLANT_TARGET_C - base_c))
    return round(base_c + full_rise / fraction, 1), round(fraction * 100)


def loop_point(shell_watts: int, ambient_c: float, sun: bool,
               paint: str = DEFAULT_PAINT, orientation: str = DEFAULT_ORIENTATION,
               wind: str = DEFAULT_WIND) -> tuple[float, int]:
    """(coolant °C, pump %) for a heat load and a day.

    At full flow the coolant sits above the air (in shade) or above the sunlit
    shell. When that is cooler than the target, the control slows the pump
    (modeled as resistance rising in proportion) to hold the target, down to
    a minimum speed. When it is hotter, the pump is already flat out and
    there is nothing more to give.

    In shade the whole coolant-to-air resistance is ``R_SHELL_K_PER_W``. In
    sun the shell balance gives the shell's temperature at the worst
    quarter-hour, and the pump acts on the resistance inside the exchanger."""
    if not sun:
        return _throttle(ambient_c, shell_watts * R_SHELL_K_PER_W)
    t_shell = sunlit_shell(shell_watts, ambient_c, paint, orientation, wind)[0]
    return _throttle(t_shell, shell_watts * R_IN_K_PER_W)


def silicon_c(budget: dict[str, int], ambient_c: float, sun: bool,
              paint: str = DEFAULT_PAINT, orientation: str = DEFAULT_ORIENTATION,
              wind: str = DEFAULT_WIND) -> float:
    """SoC temperature with the pump running: coolant plus the plate's rise."""
    _, shell, _, _ = heat_ledger(budget, pump_on=True)
    coolant, _ = loop_point(shell, ambient_c, sun, paint, orientation, wind)
    return round(coolant + budget.get("soc", 0) * R_PLATE_K_PER_W, 1)


def max_ambient_c(budget: dict[str, int], sun: bool,
                  paint: str = DEFAULT_PAINT,
                  orientation: str = DEFAULT_ORIENTATION,
                  wind: str = DEFAULT_WIND) -> float:
    """The hottest outside air at which ``budget`` stays within the limit. In
    sun it is the hottest design-day maximum whose worst quarter-hour does."""
    _, shell, _, _ = heat_ledger(budget, pump_on=True)
    soc = budget.get("soc", 0)
    if not sun:
        return round(SILICON_LIMIT_C - soc * R_PLATE_K_PER_W
                     - shell * R_SHELL_K_PER_W, 1)
    low, high = -40.0, 120.0
    for _ in range(20):
        mid = (low + high) / 2
        day = _day(wind, t_max_c=mid)
        peak = design_day_peak(shell, soc, R_PLATE_K_PER_W, day,
                               _shell_for(paint, orientation))
        if peak.silicon_c > SILICON_LIMIT_C:
            high = mid
        else:
            low = mid
    return round((low + high) / 2, 1)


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

# --- The shell in sun and wind --------------------------------------------
#: The effective finned area, m², calibrated once from the constants above.
A_CONV_M2 = calibrate_a_conv(
    R_SHELL_K_PER_W, sum(_HOT.values()), REF_AIR_C, REF_WIND_MS,
    Shell(pole_mounted_faces(DEFAULT_ORIENTATION), PAINTS[DEFAULT_PAINT],
          r_in_k_per_w=R_IN_K_PER_W),
)


def _shell_for(paint: str, orientation: str) -> Shell:
    return Shell(pole_mounted_faces(orientation), PAINTS[paint],
                 a_conv_m2=A_CONV_M2, r_in_k_per_w=R_IN_K_PER_W)


def _day(wind: str, t_max_c: float = RATED_MAX_C) -> DesignDay:
    return DesignDay(t_max_c=t_max_c, wind_ms=WINDS_MS[wind])


def hot_peak(paint: str = DEFAULT_PAINT, orientation: str = DEFAULT_ORIENTATION,
             wind: str = DEFAULT_WIND) -> Peak:
    """The worst quarter-hour of the 46 °C design day at full load."""
    return design_day_peak(sum(_HOT.values()), _HOT["soc"], R_PLATE_K_PER_W,
                           _day(wind), _shell_for(paint, orientation))


def sunlit_shell(q_w: float, ambient_c: float, paint: str, orientation: str,
                 wind: str) -> tuple[float, float]:
    """(shell °C, absorbed sunlight W) at the design day's worst quarter-hour,
    with the air there at ``ambient_c``."""
    day, shell = _day(wind), _shell_for(paint, orientation)
    q_sun = absorbed_sun_w(day, shell, hot_peak(paint, orientation, wind).solar_hour)
    return shell_temperature(q_w + q_sun, ambient_c, day, shell), q_sun


def sink_c(q_w: float, ambient_c: float, sun: bool, paint: str = DEFAULT_PAINT,
           orientation: str = DEFAULT_ORIENTATION, wind: str = DEFAULT_WIND) -> float:
    """What the loop rejects to, °C (DCI-236): the air, plus what the sun adds.

    The sun's rise is the shell's temperature less what the same shell would
    reach with the same load, air and wind and no sunlight on it. In shade it
    is zero and the sink is the air."""
    if not sun:
        return round(ambient_c, 1)
    sunlit, _ = sunlit_shell(q_w, ambient_c, paint, orientation, wind)
    unlit = shell_temperature(q_w, ambient_c, _day(wind), _shell_for(paint, orientation))
    return round(ambient_c + sunlit - unlit, 1)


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
    paint: str = DEFAULT_PAINT,
    orientation: str = DEFAULT_ORIENTATION,
    wind: str = DEFAULT_WIND,
) -> PowerOnState:
    inside, shell, warming, vented = heat_ledger(budget, pump_on)
    weather: dict = {}
    if pump_on and sun:
        t_shell, q_sun = sunlit_shell(shell, ambient, paint, orientation, wind)
        weather = dict(sun_watts=round(q_sun), sky_c=round(sky_temperature_c(ambient), 1),
                       shell_c=round(t_shell, 1), wind_ms=WINDS_MS[wind],
                       paint=paint, orientation=orientation)
    if pump_on:
        coolant, pump_pct = loop_point(shell, ambient, sun, paint, orientation, wind)
        silicon = silicon_c(budget, ambient, sun, paint, orientation, wind)
        sink = sink_c(shell, ambient, sun, paint, orientation, wind)
    else:
        # Pump off: board, plate and coolant are one lump at the soak value.
        sink = coolant = silicon = ambient if soak_c is None else soak_c
        pump_pct = 0
    headroom = round(SILICON_LIMIT_C - silicon, 1)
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
        sink_c=sink,
        coolant_c=coolant,
        silicon_c=silicon,
        limit_c=SILICON_LIMIT_C,
        headroom_c=headroom,
        pump_stop_seconds=bracket(headroom, inside, R_PLATE_K_PER_W,
                                  WARMED_MASS_J_PER_K) if pump_on else None,
        sectors_on_air=sectors,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
        **weather,
    )


def weather_replay(paint: str = DEFAULT_PAINT,
                   orientation: str = DEFAULT_ORIENTATION,
                   wind: str = DEFAULT_WIND) -> WeatherResponse:
    """The hot step again with the installer's three levers moved, the day
    behind it, and what the wind and the sun each cost."""
    peak = hot_peak(paint, orientation, wind)
    state = _state(
        step=6, phase="hotday", label="The hottest rated afternoon, replayed",
        description="", active=list(simulate()[6].active_regions), budget=_HOT,
        ambient=round(peak.air_c, 1), sun=True,
        elapsed=_PREHEAT_END + 600 + 200 * 86_400, sectors=MAX_SECTORS, cost=6,
        paint=paint, orientation=orientation, wind=wind,
    )
    q, soc = sum(_HOT.values()), _HOT["soc"]
    shell = _shell_for(paint, orientation)
    day = design_day(q, soc, R_PLATE_K_PER_W, _day(wind), shell)
    winds = []
    for wind_id, ms in WINDS_MS.items():
        sunlit = hot_peak(paint, orientation, wind_id)
        shaded = design_day_peak(q, soc, R_PLATE_K_PER_W, _day(wind_id), shell,
                                 sun=False)
        winds.append(WeatherWind(
            wind=wind_id, wind_ms=ms,
            silicon_c=round(sunlit.silicon_c, 1),
            shade_silicon_c=round(shaded.silicon_c, 1),
            sun_cost_k=round(sunlit.silicon_c - shaded.silicon_c, 1),
            hottest_day_c=max_ambient_c(_HOT, True, paint, orientation, wind_id),
        ))
    still = next(w for w in winds if w.wind == "calm")
    breeze = next(w for w in winds if w.wind == "breeze")
    return WeatherResponse(
        paint=paint, absorptance=PAINTS[paint], orientation=orientation,
        wind=wind, wind_ms=WINDS_MS[wind], state=state,
        peak_solar_hour=peak.solar_hour, rated_max_c=RATED_MAX_C,
        limit_c=SILICON_LIMIT_C,
        hottest_day_c=next(w.hottest_day_c for w in winds if w.wind == wind),
        calm_cost_k=round(still.shade_silicon_c - breeze.shade_silicon_c, 1),
        winds=winds,
        day=[WeatherHour(solar_hour=p.solar_hour, air_c=round(p.air_c, 1),
                         sun_w=round(p.sun_w), silicon_c=round(p.silicon_c, 1))
             for p in day],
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
                    "illustration. The time is also the best case, with "
                    "no warmth escaping into the cold case; the cold-start "
                    "panel below shows what a leak does to it."
                ),
                plain=(
                    "The heater module switches on and the board warms "
                    "from -40 °C toward 0 °C, about twenty minutes in "
                    "this model. The pump stays off on purpose: the loop "
                    "exists to move heat to the outside air, which would "
                    "undo the heater's work. With the coolant still, the "
                    "sealed enclosure keeps the warmth in. A heater "
                    "module is reported for the XR9700; its wattage, the "
                    "threshold and the timing here are illustrative. The "
                    "time is the lossless floor; the cold-start panel adds a "
                    "leak to the shell."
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
                    "draught through the box to steal the heat. The eighteen "
                    "minutes is the lossless floor: it ignores what leaks "
                    "from the warmed parts to the frozen shell, which the "
                    "cold-start panel below the trace adds."
                ),
                technical=(
                    "Heater on (~120 W, illustrative), pump off. Lumped "
                    "mass (3.6 kJ/K, illustrative) from -40 to 0 °C: t = "
                    "C·ΔT/P ≈ 18 min. shellWatts == 0, warmingWatts == "
                    "insideWatts. Heater module reported (The Mobile "
                    "Network); sequence and values modeled. Lossless floor; "
                    "see the cold-start panel for a leak to the shell."
                ),
                expert=(
                    "Preheat: ~120 W into 3.6 kJ/K, -40 to 0 °C in ~18 "
                    "min. Pump off, nothing to the shell. Modeled; lossless "
                    "floor (cold-start panel adds G)."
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
                    "to the sky, and heat only flows from hot things to "
                    "cooler things. So for the heat to leave, the case "
                    "has to be hotter than the air, the liquid hotter "
                    "than the case, and the chip hotter than the liquid. "
                    "Sunshine warms the case a little more on top. The "
                    "pump is now running flat out and has nothing more to "
                    "give. Look at the margin counter: the chip is about "
                    "7 degrees below its limit. That figure is for a grey "
                    "box in a light breeze. In still air the same box "
                    "would go over the limit, which you can try with the "
                    "weather sliders. It is all an estimate by our model; "
                    "the 46 °C rating is Dell's."
                ),
                plain=(
                    "The trace skips to the top of Dell's rated range: "
                    "46 °C with the sun on the shell. Ambient air and the "
                    "sky are the only places the heat can go, so the "
                    "shell must run hotter than the air, the coolant "
                    "hotter than the shell and the silicon hotter than "
                    "the coolant. The pump is at 100%, the coolant is in "
                    "the high 60s, and the processor is about 7 °C under "
                    "the model's limit for a mid-gray box in a light "
                    "breeze. Take the breeze away and the same box is "
                    "over the limit. These are clear-sky estimates; the "
                    "46 °C figure is Dell's."
                ),
                standard=(
                    "The trace skips to the top of the rated range: 46 "
                    "°C outside, with direct sun on the shell, which "
                    "reports say Dell's rating accounts for. This is the "
                    "longest stage in the trace and the honest cost of "
                    "the idea. A data hall hands a server air or water "
                    "at a temperature somebody chose. A sealed box on a "
                    "pole has only the weather, so the stack of "
                    "temperatures has to stand on top of the day. The "
                    "model balances the shell: sunlight it absorbs and "
                    "heat from the coolant in, wind-driven convection and "
                    "radiation to the sky out. For a mid-gray box with "
                    "its broad faces east and west, in a 1 m/s breeze, on "
                    "a clear summer design day, the shell sits near 65 "
                    "°C, the coolant near 69 °C and the processor near 88 "
                    "°C against a modeled 95 °C limit. The pump is at "
                    "100% and has nothing more to give. All 15 sectors "
                    "are still on air, the ledger still closes, and no "
                    "outside air has entered the enclosure. About 3 °C of "
                    "that temperature is the sun. Losing the breeze would "
                    "cost about 8 °C, more than any paint's sunlight, and "
                    "would put this box over the limit. Paint, "
                    "orientation and wind are the installer's levers. "
                    "These are clear-sky estimates from textbook "
                    "formulas; the 46 °C rating is Dell's, and its "
                    "behaviour above that is unpublished."
                ),
                technical=(
                    "Max dwell. 46 °C ambient, clear-sky design day, "
                    "~390 W plus ~80 W absorbed sun (α 0.5, E-W, 1 m/s): "
                    "shell ≈ 64.8 °C, coolant ≈ 68.7 °C (R_in 0.01 K/W), "
                    "silicon ≈ 87.9 °C (R_plate 0.08 K/W on 240 W) vs a "
                    "95 °C modeled limit; pump 100%. Hottest design-day "
                    "maximum for this box ≈ 53 °C; in still air ≈ 43 °C, "
                    "below the rating. Ledger closed, zero outside air "
                    "through the enclosure, 15 sectors up. Illustrative."
                ),
                expert=(
                    "46 °C + sun (α 0.5, E-W, 1 m/s): silicon ~88 °C, ~7 "
                    "°C headroom, pump 100%. Still air: over the limit. "
                    "Clear-sky estimate."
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
                    "is now about 26 degrees below its limit instead "
                    "of 7. That tells you what was squeezing it this "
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
