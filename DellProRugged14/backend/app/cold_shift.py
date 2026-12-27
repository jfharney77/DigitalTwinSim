"""The same shift in freezing air (DCI-218). Pure, like the engine.

The pack physics is :mod:`twinkit.battery.cold`; this module runs the twin's
own schedule over it, second by second, at -29 °C. The default mild trace
does not pass through here.

What the schedule assumes, all of it the twin's reading:

* Both seated packs start at 30 °C, warm from the cab. The air is -29 °C from
  then on, the cab stretches included.
* A spare is 30 °C from an inner pocket, or has been in the unheated vehicle
  for 20 or 90 minutes.
* One pack supplies at a time. The selector moves to the other when the first
  falls to 10% or can no longer give the load. Before a scheduled pull it
  moves off the pack coming out, if the other one can take the load.
* A machine that has lost power starts again only when a pack is seated that
  can give the 26 W a boot needs. The boot's own energy (0.18 Wh) is left out.
* Where the laptop's heat goes is not known, so the run is made three ways.
"""

from __future__ import annotations

from functools import lru_cache

from twinkit.battery import cold

from .builds import BUILDS, MANUAL_13_BATTERY, MANUAL_13_ENVIRONMENT, MANUAL_14_BATTERY, NOTEBOOKCHECK_13
from .engine import _CAB, _SUN, PACK_WH_FULL, _steps
from .leveling import L
from .models import (
    BuildFact,
    ColdCase,
    ColdCooling,
    ColdResistanceRow,
    ColdRuntime,
    ColdSensitivityRow,
    ColdShiftState,
    ColdTables,
    ColdWarming,
)

AMBIENT_C = -29.0
WARM_C = 30.0
BOOT_W = 26.0
#: Share of the laptop's own dissipation assumed to reach a pack.
HEAT_SHARE = 0.25
HANDOVER_SOC = 0.10

#: Spare policy -> seconds the spare has been cooling in the vehicle.
SPARES: dict[str, int] = {"pocket": 0, "vehicle20": 20 * 60, "vehicle90": 90 * 60}
SPARE_NAME = {
    "pocket": "a spare from an inner pocket",
    "vehicle20": "a spare left 20 minutes in the vehicle",
    "vehicle90": "a spare left 90 minutes in the vehicle",
}

#: id -> (share to the supplying pack, share to a seated pack that is idle)
HEAT_CASES: dict[str, tuple[float, float]] = {
    "none": (0.0, 0.0),
    "supplying": (HEAT_SHARE, 0.0),
    "every": (HEAT_SHARE, HEAT_SHARE),
}
HEAT_LABEL = {
    "none": "none of the laptop's heat reaches a pack",
    "supplying": "a quarter reaches the pack that is supplying",
    "every": "a quarter reaches each seated pack",
}
#: The case the trace plays.
TRACE_CASE = "supplying"


def pack_model(**changes) -> cold.PackModel:
    base = cold.PackModel(capacity_ah=cold.capacity_from_wh(PACK_WH_FULL))
    return base.with_(**changes) if changes else base


MODEL = pack_model()
BAYS = ("left", "right")


def spare_temp(spare: str) -> float:
    return cold.cooled(MODEL, WARM_C, AMBIENT_C, SPARES[spare])


def _load(step_load: dict, build_id: str) -> dict:
    build = BUILDS[build_id]
    return build.sun if step_load is _SUN else build.cab if step_load is _CAB else step_load


@lru_cache(maxsize=None)
def _run(spare: str, case: str, build_id: str) -> tuple[dict, ...]:
    """The second-by-second ledger; one record per stretch of the schedule."""
    share_supplying, share_idle = HEAT_CASES[case]
    packs: dict[str, cold.PackState | None] = {b: cold.PackState(1.0, WARM_C) for b in BAYS}
    names: dict[str, str | None] = {"left": "A", "right": "B"}
    source, on = "left", True
    interruptions = swaps = elapsed = 0
    delivered = 0.0
    out: list[dict] = []

    def can(bay: str, watts: float) -> bool:
        state = packs[bay]
        return state is not None and cold.p_avail(MODEL, state) >= watts

    for s in _steps():
        load = _load(s["load"], build_id)
        watts = load["compute"] + load["display"] + load["radio"]
        pulled = None
        charge_note = ""
        restarted = cannot_boot = False
        if "move_off" in s:
            other = "right" if s["move_off"] == "left" else "left"
            if source == s["move_off"] and can(other, watts):
                source = other
        if "remove" in s:
            bay = s["remove"]
            pulled = packs[bay]
            if pulled is not None:
                charge_note = cold.charge(MODEL, pulled, 45.0, 1.0)[2] or "charge accepted"
                pulled = (names[bay], pulled.temp_c, pulled.soc)
            packs[bay], names[bay] = None, None
        if "insert" in s:
            bay, name = s["insert"]
            packs[bay], names[bay] = cold.PackState(1.0, spare_temp(spare)), name
            swaps += 1
            if not on:
                if can(bay, BOOT_W):
                    on, source, restarted = True, bay, True
                else:
                    cannot_boot = True

        drawn = {b: 0.0 for b in BAYS}
        loss = {b: 0.0 for b in BAYS}
        off = 0
        lost_after: int | None = None
        for second in range(s["duration"]):
            chosen = None
            if on:
                stay = packs[source]
                if can(source, watts) and stay is not None and stay.soc > HANDOVER_SOC:
                    chosen = source
                else:
                    able = [b for b in BAYS if can(b, watts)]
                    if able:
                        chosen = max(able, key=lambda b: (packs[b].soc > HANDOVER_SOC, packs[b].soc, b == source))
                if chosen is None:
                    on = False
                    interruptions += 1
                    lost_after = second
                else:
                    source = chosen
            for bay in BAYS:
                state = packs[bay]
                if state is None:
                    continue
                if bay == chosen:
                    packs[bay], r = cold.step(MODEL, state, watts, AMBIENT_C, share_supplying, 1.0)
                    drawn[bay] += r.delivered_wh
                    loss[bay] += r.current_a ** 2 * cold.resistance(MODEL, state.temp_c) / 3600.0
                else:
                    extra = share_idle * watts if on else 0.0
                    packs[bay] = cold.step(MODEL, state, 0.0, AMBIENT_C, 0.0, 1.0, extra)[0]
            if chosen is None:
                off += 1
        delivered += drawn["left"] + drawn["right"]
        hours = 0.0
        if on and packs[source] is not None:
            held = packs[source]
            hours = cold.discharge(
                MODEL, watts, AMBIENT_C, share_supplying,
                start_temp_c=held.temp_c, soc=held.soc, dt_s=10.0,
            ).hours

        out.append(dict(
            schedule=s, load=load, watts=watts, on=on, restarted=restarted,
            cannot_boot=cannot_boot, lost_after=lost_after, off=off, pulled=pulled,
            charge_note=charge_note, interruptions=interruptions, swaps=swaps,
            source=source if on else "none", packs=dict(packs), names=dict(names),
            drawn=drawn, loss=loss, delivered=delivered, hours=hours, elapsed=elapsed,
        ))
        elapsed += s["duration"]
    return tuple(out)


# --- words ---------------------------------------------------------------------

_PLACE = [
    "Two packs seated, warm from the cab", "Boot at -29 °C", "Morning at -29 °C",
    "Outdoors at -29 °C", "Handover in the cold", "Left pack pulled",
    "Cold-shift spare into the left bay", "Afternoon outdoors", "Back in the cab",
    "Right pack pulled", "Cold-shift spare into the right bay", "End of the cold shift",
]


def _minutes(seconds: int) -> str:
    return f"{seconds} s" if seconds < 120 else f"{round(seconds / 60)} min"


def _label(i: int, r: dict) -> str:
    if r["lost_after"] is not None:
        return f"{_PLACE[i]} — power lost"
    if r["restarted"]:
        return f"{_PLACE[i]} — the machine boots again"
    if r["cannot_boot"]:
        return f"{_PLACE[i]} — it cannot boot the machine"
    if not r["on"]:
        return f"{_PLACE[i]} — still off"
    return _PLACE[i]


def _pack_text(r: dict, bay: str) -> str:
    state = r["packs"][bay]
    if state is None:
        return f"the {bay} bay is open"
    return (
        f"the {bay} pack is at {state.temp_c:.1f} °C, {state.soc:.0%} charged, and can give "
        f"{cold.p_avail(MODEL, state):.1f} W"
    )


def _words(r: dict) -> str:
    watts, s = r["watts"], r["schedule"]
    span = _minutes(s["duration"])
    if r["lost_after"] is not None:
        event = (
            f"Power is lost {_minutes(r['lost_after'])} in: neither seated pack can give "
            f"{watts:g} W."
        )
    elif r["restarted"]:
        event = f"The pack just seated can give the {BOOT_W:g} W a boot needs, so the machine starts again."
    elif r["cannot_boot"]:
        event = (
            f"The pack just seated cannot give the {BOOT_W:g} W a boot needs, so the machine "
            "stays off."
        )
    elif not r["on"]:
        event = "The machine is off and draws nothing from either pack."
    else:
        event = f"The {r['source']} bay carries the load."
    pulled = ""
    if r["pulled"]:
        name, temp, soc = r["pulled"]
        refusal = (
            "plugged in out here it would refuse to charge, because Dell allows no charging below 0 °C"
            if r["charge_note"].startswith("charge refused") else "it is warm enough to charge"
        )
        pulled = f" Pack {name} comes out at {temp:.1f} °C with {soc:.0%} left; {refusal}."
    packs = f"At the end {_pack_text(r, 'left')}; {_pack_text(r, 'right')}."
    return L(
        novice=(
            f"It is -29 °C outside. For {span} the schedule wants {watts:g} watts (watts are how "
            f"fast energy is used). A cold battery resists giving energy out, so what matters is "
            f"not only how full a pack is but how many watts it can give right now. {event}{pulled} "
            f"{packs}"
        ),
        standard=f"{span} at {watts:g} W in -29 °C air. {event}{pulled} {packs}",
        expert=(
            f"{watts:g} W x {span}. {event}{pulled} "
            + "; ".join(
                f"{b}: {p.temp_c:.1f} °C, {p.soc:.0%}, {cold.p_avail(MODEL, p):.1f} W"
                if (p := r["packs"][b]) else f"{b}: open"
                for b in BAYS
            )
        ),
    )


def run_cold(spare: str = "pocket", case: str = TRACE_CASE,
             build_id: str = "rb14250") -> list[ColdShiftState]:
    """The cold shift as trace states."""
    states: list[ColdShiftState] = []
    for i, r in enumerate(_run(spare, case, build_id)):
        s, load, packs = r["schedule"], r["load"], r["packs"]

        def of(bay: str, fn, digits: int):
            return None if packs[bay] is None else round(fn(packs[bay]), digits)

        lit: list[str] = []
        if r["on"]:
            lit = [f"bay-{r['source']}", *s["active_regions"]]
        states.append(ColdShiftState(
            step=i,
            phase=s["phase"],
            label=_label(i, r),
            description=_words(r),
            active_regions=lit,
            power_interruptions=r["interruptions"],
            batteries_present=sum(1 for b in BAYS if packs[b] is not None),
            swaps_completed=r["swaps"],
            supplying_bay=r["source"],
            left_bay_pack=r["names"]["left"],
            right_bay_pack=r["names"]["right"],
            left_bay_wh=of("left", lambda p: cold.remaining_wh(MODEL, p.soc), 3) or 0.0,
            right_bay_wh=of("right", lambda p: cold.remaining_wh(MODEL, p.soc), 3) or 0.0,
            left_bay_drawn_wh=round(r["drawn"]["left"], 4),
            right_bay_drawn_wh=round(r["drawn"]["right"], 4),
            left_bay_loss_wh=round(r["loss"]["left"], 4),
            right_bay_loss_wh=round(r["loss"]["right"], 4),
            unserved_wh=round(r["watts"] * r["off"] / 3600.0, 4),
            compute_watts=load["compute"],
            display_watts=load["display"],
            radio_watts=load["radio"],
            system_watts=round(r["watts"], 3),
            delivered_wh_total=round(r["delivered"], 3),
            supplying_hours=round(r["hours"], 2),
            elapsed_seconds=r["elapsed"],
            duration_seconds=s["duration"],
            cycle_cost=s["cost"],
            left_bay_temp_c=of("left", lambda p: p.temp_c, 2),
            right_bay_temp_c=of("right", lambda p: p.temp_c, 2),
            left_bay_avail_w=of("left", lambda p: cold.p_avail(MODEL, p), 2),
            right_bay_avail_w=of("right", lambda p: cold.p_avail(MODEL, p), 2),
            left_bay_soc=of("left", lambda p: p.soc, 4),
            right_bay_soc=of("right", lambda p: p.soc, 4),
            powered=r["off"] == 0,
            off_seconds=r["off"],
            charge_note=r["charge_note"],
        ))
    return states


def _case(spare: str, case: str, build_id: str) -> ColdCase:
    records = _run(spare, case, build_id)
    lost = next((r["elapsed"] + r["lost_after"] for r in records if r["lost_after"] is not None), None)
    off = sum(r["off"] for r in records)
    return ColdCase(
        id=case,
        label=HEAT_LABEL[case],
        power_interruptions=records[-1]["interruptions"],
        power_lost_at_seconds=lost,
        delivered_wh=round(records[-1]["delivered"], 3),
        unserved_wh=round(sum(r["watts"] * r["off"] for r in records) / 3600.0, 3),
        off_seconds=off,
    )


def cases(spare: str, build_id: str = "rb14250") -> list[ColdCase]:
    return [_case(spare, c, build_id) for c in HEAT_CASES]


def intro(spare: str) -> tuple[str, str]:
    none, supplying, every = cases(spare)
    temp = spare_temp(spare)
    def times(n: int) -> str:
        return "1 interruption" if n == 1 else f"{n} interruptions"

    verdict = (
        f"With a quarter of the laptop's heat reaching the supplying pack, which is what the trace "
        f"plays: {times(supplying.power_interruptions)} and "
        f"{supplying.delivered_wh:.1f} Wh delivered. With none reaching any pack: "
        f"{none.delivered_wh:.1f} Wh. With a quarter reaching each seated pack: "
        f"{every.delivered_wh:.1f} Wh and {times(every.power_interruptions)}."
    )
    return (
        f"The same shift at -29 °C, with {SPARE_NAME[spare]}",
        L(
            novice=(
                "A cold battery cannot give out energy as fast as a warm one, so this shift can "
                f"stop with charge still in the packs. The spares go in at {temp:.1f} °C. {verdict} "
                "Nobody has measured how much of the laptop's own warmth reaches its batteries, "
                "so the answer is shown for three guesses."
            ),
            standard=(
                f"Pack resistance rises as the cells cool, and the machine asks for watts, so a "
                f"pack can cut off with charge left in it. Spares go in at {temp:.1f} °C. {verdict} "
                "The result turns on where the laptop's heat goes, which is a guess."
            ),
            expert=f"Spare at {temp:.1f} °C. {verdict} Heat path is the unmeasured term.",
        ),
    )


def caveats() -> list[str]:
    boot = cold.threshold_temp(MODEL, BOOT_W)
    outdoor = cold.threshold_temp(MODEL, 17.0)
    return [
        L(
            novice=(
                "Dell says the laptop works down to -29 °C, and also says its battery should only "
                "be used down to -20 °C. In this twin a full battery that has gone completely "
                f"cold cannot start the laptop below {boot:.1f} °C. So working at -29 °C depends "
                "on something the twin does not include, and Dell does not say what it is."
            ),
            standard=(
                "Dell's manuals rate the laptop to operate from -29 °C and the pack to discharge "
                f"from -20 °C. In this model a cold-soaked full pack cannot boot below {boot:.1f} "
                f"°C or carry 17 W below {outdoor:.1f} °C, so operation at -29 °C relies on "
                "something the model does not have. Dell does not say what, and this twin does "
                "not name one."
            ),
            expert=(
                f"Dell: system -29 °C, pack discharge -20 °C. Model boot floor {boot:.1f} °C. "
                "The gap is unexplained by Dell."
            ),
        ),
        L(
            novice=(
                "Real batteries also lose some of their stored energy in the cold, not only their "
                "speed. The twin leaves that out, so the real results would likely be worse."
            ),
            standard=(
                "Only resistance is modelled. Cold cells also lose usable capacity through slow "
                "diffusion, so these runtimes are optimistic."
            ),
            expert="Resistance only; no diffusion capacity loss. Optimistic.",
        ),
        L(
            novice=(
                "The numbers for the battery's inner resistance, how fast it cools and how much "
                "warmth reaches it are estimates, not measurements of this laptop."
            ),
            standard=(
                "Resistance, activation energy, voltage curve, cut-off, heat capacity, thermal "
                "conductance and the heat share are estimates. Within plausible values of them the "
                "17 W verdict at -29 °C goes either way."
            ),
            expert="R, Ea, OCV, Vcut, mc, G, f: estimates.",
        ),
    ]


def provenance() -> list[BuildFact]:
    def fact(label, value, how, url=None):
        return BuildFact(label=label, value=value, provenance=how, url=url,
                         read="2026-12-11" if url else None)

    return [
        fact("Pack", "3 cells in series, 53.5 Wh, 11.4 V", "Dell", MANUAL_14_BATTERY),
        fact("Pack discharge temperature", "-20 to 70 °C", "Dell", MANUAL_13_BATTERY),
        fact("Charging refused below", "0 °C", "Dell", MANUAL_14_BATTERY),
        fact("Laptop operating temperature", "-29 to 63 °C (Rugged 13 manual)", "Dell",
             MANUAL_13_ENVIRONMENT),
        fact("Cold boot on battery", "down to -20 °C (Dell's claim)", "reported", NOTEBOOKCHECK_13),
        fact("Capacity", f"{MODEL.capacity_ah:.3f} Ah, from 53.5 Wh and the voltage curve", "estimate"),
        fact("Voltage curve", "3.00 to 4.20 V a cell, eleven points", "estimate"),
        fact("Resistance", "30 mΩ a cell at 25 °C, 35 kJ/mol, 20 mΩ fixed", "estimate"),
        fact("Cut-off", "3.0 V a cell", "estimate"),
        fact("Thermal mass", "0.27 kg at 1,000 J/kg·K (Dell gives a maximum weight of 0.265 kg)",
             "estimate"),
        fact("Conductance to the air", "0.30 W/K", "estimate"),
        fact("Laptop heat reaching a pack", "0 or 0.25 of the load", "estimate"),
    ]


# --- the tables of the cold model ----------------------------------------------

_SOAK = ((8.5, 0.0), (8.5, HEAT_SHARE), (17.0, 0.0), (17.0, HEAT_SHARE), (BOOT_W, 0.0))
_WARM = _SOAK[:4]
_SENSITIVITY = (
    (35, 30, 0.30, 0.27), (30, 30, 0.30, 0.27), (40, 30, 0.30, 0.27), (35, 25, 0.30, 0.27),
    (35, 40, 0.30, 0.27), (35, 30, 0.15, 0.27), (35, 30, 0.60, 0.27), (35, 30, 0.30, 0.265),
)


def _runtime(ambient: float, watts: float, share: float, start: float) -> ColdRuntime:
    run = cold.discharge(MODEL, watts, ambient, share, start_temp_c=start)
    return ColdRuntime(
        ambient_c=ambient, watts=watts, heat_share=share, start_temp_c=start,
        hours=round(run.hours, 4), delivered_wh=round(run.delivered_wh, 3), limit=run.limit,
    )


def _warming(share: float) -> ColdWarming:
    state = cold.PackState(1.0, AMBIENT_C)
    seconds, most, first = 0, 0.0, None
    while True:
        avail = cold.p_avail(MODEL, state)
        most = max(most, avail)
        if first is None and avail >= 17.0:
            first = seconds / 60.0
        state, result = cold.step(MODEL, state, 8.5, AMBIENT_C, share, 1.0)
        seconds += 1
        if result.limit:
            return ColdWarming(
                heat_share=share,
                minutes_to_outdoor_watts=None if first is None else round(first, 2),
                most_watts=round(most, 2),
            )


@lru_cache(maxsize=None)
def cold_tables() -> ColdTables:
    resistance = []
    for temp in (25.0, 0.0, -10.0, -20.0, AMBIENT_C):
        full, half, fifth = (cold.p_avail(MODEL, cold.PackState(z, temp)) for z in (1.0, 0.5, 0.2))
        resistance.append(ColdResistanceRow(
            temp_c=temp, resistance_ohm=round(cold.resistance(MODEL, temp), 4),
            avail_full_w=round(full, 2), avail_half_w=round(half, 2), avail_fifth_w=round(fifth, 2),
        ))
    cooling = []
    for watts in (BOOT_W, 17.0):
        threshold = cold.threshold_temp(MODEL, watts)
        cooling.append(ColdCooling(
            watts=watts, threshold_c=round(threshold, 2),
            minutes=round(cold.seconds_to_cool(MODEL, WARM_C, AMBIENT_C, threshold) / 60.0, 2),
        ))
    sensitivity = []
    for ea, r25, g, mass in _SENSITIVITY:
        m = pack_model(ea_j_per_mol=ea * 1000.0, r25_cell_ohm=r25 / 1000.0, g_to_ambient=g,
                       mass_kg=mass)
        sensitivity.append(ColdSensitivityRow(
            ea_kj_per_mol=ea, r25_cell_mohm=r25, g_w_per_k=g, mass_kg=mass,
            outdoor_threshold_c=round(cold.threshold_temp(m, 17.0), 2),
            boot_threshold_c=round(cold.threshold_temp(m, BOOT_W), 2),
            warm_spare_hours=round(
                cold.discharge(m, 17.0, AMBIENT_C, start_temp_c=WARM_C).hours, 3),
        ))
    return ColdTables(
        capacity_ah=round(MODEL.capacity_ah, 4),
        time_constant_s=round(MODEL.thermal_tau_s, 1),
        resistance=resistance,
        cold_soak=[_runtime(t, w, f, t) for t in (25.0, 0.0, -10.0, -20.0, AMBIENT_C) for w, f in _SOAK],
        warm_spare=[_runtime(AMBIENT_C, w, f, WARM_C) for w, f in _WARM],
        cooling=cooling,
        warming=[_warming(0.0), _warming(HEAT_SHARE)],
        sensitivity=sensitivity,
    )
