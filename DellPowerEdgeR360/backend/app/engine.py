"""Pure closet engine for the Dell PowerEdge R360.

``simulate(build)`` returns the deterministic trace of one build: the buyer's
choices, Dell's rules naming the highest ASHRAE class the build keeps (and
every part that keeps it out of a hotter one), the supply checked against
the wall outlet, each class's ceiling at the site's altitude, and then an
afternoon in the closet: at noon the closet's air conditioner trips, and the
room warms past the A2, A3 and A4 ceilings in turn. No FastAPI, no I/O, no
timers, no randomness; the frontend owns the playback clock.

The one idea is that **the room decides what may go in the box**. The
verdicts are lookups in ``rules.py`` (Dell's manual and product page); the
closet is ``room.py``, a one-node model whose constants are illustrative.
What the engine adds is the consequence: the class a build keeps is the
ceiling it runs to when the cooling stops, so a part the room refuses is
hours of ride-through the closet does not get.
"""

from __future__ import annotations

from .leveling import L
from .models import Build, BuildRequest, ClassRow, ClosetState, Counter, Finding, RoomModel
from .room import HORIZON_S, ROOM, TICK_S, crossing_s, gradient_over_c, simulate_room
from .rules import (
    A3A4_CPU_MAX_W,
    CARD_LABEL,
    CLASS_IDS,
    CPU_BY_MODEL,
    DEFAULT_BUILD,
    GRADIENT_C_PER_15_MIN,
    GRADIENT_C_PER_HOUR,
    MATRICES,
    PSU_LABEL,
    RULES,
    SLOT_LABEL,
    blocking,
    ceiling_c,
    check,
    class_ceiling_c,
    findings,
    highest_class,
    outlet_ok,
)
from .rules import Build as RuleBuild

_CPU = ["cpu", "heatsink"]
_ROOM = ["fans", "drives"]
#: The part each A3/A4 refusal lives in on the map.
_PART_REGION = {"cpu-95": "cpu", "slot-boss": "boss", "gpu-a2": "gpu", "gpu-a2-no-riser": "gpu",
                "card-over25": "riser", "psu-1": "psus"}
_PART_WORDS = {"cpu-95": "the {tdp} W processor", "slot-boss": "the BOSS-N1 boot module",
               "gpu-a2": "the A2 GPU", "gpu-a2-no-riser": "the A2 GPU",
               "card-over25": "the card over 25 W", "psu-1": "the single power supply"}


def to_rules(req: BuildRequest) -> RuleBuild:
    """The request as ``rules.Build``; ``KeyError`` for anything unknown."""
    if req.gpu not in ("yes", "no"):
        raise KeyError(req.gpu)
    return check(RuleBuild(req.cpu, req.slot, req.gpu == "yes", req.card, req.psus,
                           req.psu_type, req.outlet_v, req.altitude_m, req.slopes))


def _words(parts: list[str], tdp: int) -> list[str]:
    return [_PART_WORDS[p].format(tdp=tdp) for p in parts]


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _hours(seconds: float | None) -> float | None:
    return None if seconds is None else round(seconds / 3600, 2)


def build_model(b: RuleBuild = DEFAULT_BUILD) -> Build:
    cpu = CPU_BY_MODEL[b.cpu]
    top = highest_class(b)
    ok_outlet = outlet_ok(b)
    refused = top == "" or not ok_outlet
    hot = blocking(b, "A3")
    rows = []
    for cls in MATRICES[b.slopes].classes:
        ceiling = class_ceiling_c(cls.id, b.altitude_m, b.slopes)
        rows.append(ClassRow(
            id=cls.id, sea_level_c=cls.max_c, ceiling_c=round(ceiling, 2),
            slope_m_per_c=cls.derate_m_per_c,
            allowed=bool(top) and CLASS_IDS.index(cls.id) <= CLASS_IDS.index(top),
            crossing_hours=_hours(crossing_s(ceiling)),
        ))
    if top == "":
        reason = "Table 4: an A2 GPU with neither riser nor BOSS-N1 is not supported in any room."
    elif not ok_outlet:
        reason = (f"Product page: the 700 W Titanium supply is \"200-240V ONLY, not for 100-120V outlet\", "
                  f"and this closet's outlet is {b.outlet_v} V.")
    elif top == "A2":
        reason = (f"A3/A4 list: {_join(_words(hot, cpu.tdp_watts))} "
                  f"{'is' if len(hot) == 1 else 'are'} not supported above A2.")
    else:
        reason = f"Nothing in the A3/A4 list binds: the build keeps {top} ({rows[2].sea_level_c:g} °C at sea level)."
    found = [
        Finding(rule=f.rule, verdict=f.verdict, text=f.text, source=RULES[f.rule].source,
                quote=RULES[f.rule].quote, url=RULES[f.rule].url, verified=RULES[f.rule].verified)
        for f in findings(b)
    ]
    limit = ceiling_c(b)
    return Build(
        cpu=cpu.model, cpu_family=cpu.family, cpu_cores=cpu.cores, cpu_tdp_watts=cpu.tdp_watts,
        slot=b.slot, slot_label=SLOT_LABEL[b.slot], gpu=b.gpu, card=b.card, card_label=CARD_LABEL[b.card],
        psus=b.psus, psu_type=b.psu_type, psu_label=PSU_LABEL[b.psu_type], outlet_v=b.outlet_v,
        altitude_m=b.altitude_m, slopes=b.slopes, highest_class=top, refused=refused, reason=reason,
        headline=("Refused" if refused else f"Keeps {top}: up to {limit:.1f} °C here"),
        ceiling_c=None if limit is None else round(limit, 2),
        blocking=_words(hot, cpu.tdp_watts), findings=found, classes=rows,
        room=RoomModel(
            c_kj_per_k=round(ROOM.c_j_per_k / 1000, 1), ua_w_per_k=ROOM.ua_w_per_k,
            it_watts=ROOM.it_watts, building_c=ROOM.building_c, tau_hours=round(ROOM.tau_s / 3600, 2),
            settles_c=round(ROOM.settles_c, 1), initial_gradient_c_per_h=round(ROOM.initial_gradient_c_per_h, 1),
        ),
    )


def _counters(b: Build, closet: float, hours: float) -> list[Counter]:
    limit = b.ceiling_c
    out = [
        Counter(label="highest class the build keeps", value=b.highest_class or "none", hero=True),
        Counter(label="its ceiling at this altitude", value="—" if limit is None else f"{limit:.1f} °C"),
        Counter(label="parts Dell's A3/A4 list refuses", value=str(len(b.blocking))),
        Counter(label="closet (illustrative)", value=f"{closet:.1f} °C"),
        Counter(label="hours since cooling stopped", value=f"{hours:.2f} h"),
    ]
    if limit is not None:
        out.append(Counter(label="headroom", value=f"{limit - closet:+.1f} °C"))
    r = b.room
    out.append(Counter(
        label="closet constants (estimated)",
        value=f"{r.c_kj_per_k:g} kJ/K, {r.ua_w_per_k:g} W/K, {r.it_watts:g} W of IT, building {r.building_c:g} °C",
    ))
    return out


def _state(step: int, b: Build, *, closet: float, hours: float, **kw) -> ClosetState:
    c = {r.id: r.ceiling_c for r in b.classes}
    limit = b.ceiling_c if b.ceiling_c is not None else 0.0
    return ClosetState(
        step=step, hours_since_cooling_stopped=round(hours, 2), closet_c=round(closet, 2),
        ceiling_a2_c=c["A2"], ceiling_a3_c=c["A3"], ceiling_a4_c=c["A4"],
        build_ceiling_c=limit, headroom_c=round(limit - closet, 2) if b.ceiling_c is not None else 0.0,
        parts_blocking_a3=len(b.blocking), counters=_counters(b, closet, hours), **kw,
    )


def _build_step(b: Build) -> ClosetState:
    gpu = "an NVIDIA A2 GPU" if b.gpu else "no GPU"
    supplies = f"{b.psus} x {b.psu_label.split(',')[0]}"
    where = "at sea level" if b.altitude_m == 0 else f"at {b.altitude_m:,} m"
    return _state(
        0, b, closet=ROOM.start_c, hours=0.0, phase="build",
        label=f"A {b.cpu_family} {b.cpu} build for a closet {where}",
        description=L(
            novice=(
                f"A small business is buying one server for the cupboard where its network gear "
                f"lives. That cupboard is not a data center: it has a wall air conditioner, an "
                f"ordinary wall socket and a door that people open every day. The server is the "
                f"Dell PowerEdge R360, a thin box with one processor. The choices on the order "
                f"are: the {b.cpu_family} {b.cpu} processor ({b.cpu_cores} cores, {b.cpu_tdp_watts} "
                f"watts of heat when it works hard), {b.slot_label.lower()}, {gpu}, "
                f"{b.card_label.lower()}, and {supplies} power supplies plugged into a "
                f"{b.outlet_v} volt socket. The cupboard is {where}. Each of these choices looks "
                f"like a question about the server. Dell's rules turn every one of them into a "
                f"question about the room."
            ),
            standard=(
                f"A PowerEdge R360 is being configured for a comms closet {where}: one "
                f"{b.cpu_family} {b.cpu} ({b.cpu_cores} cores, {b.cpu_tdp_watts} W TDP), "
                f"{b.slot_label}, {gpu}, {b.card_label.lower()}, and {supplies} on a "
                f"{b.outlet_v} V outlet. The closet is not a data hall: a wall air conditioner, a "
                f"wall outlet, a door. Dell's manual turns each of these choices into a rule about "
                f"the room the server may live in."
            ),
            expert=(
                f"R360 build: {b.cpu} ({b.cpu_tdp_watts} W), {b.slot}, GPU {'A2' if b.gpu else 'none'}, "
                f"card {b.card}, {b.psus} x {b.psu_type}, {b.outlet_v} V, {b.altitude_m} m."
            ),
        ),
        active_regions=_CPU + ["boss" if b.slot == "boss" else "riser", "psus"] + (["gpu"] if b.gpu else []),
        elapsed_seconds=0,
    )


def _rules_step(b: Build, hot_parts: list[str]) -> ClosetState:
    lit = _ROOM + [_PART_REGION[p] for p in hot_parts]
    if b.highest_class == "":
        label = "Dell's Table 4: an A2 GPU needs the riser or the BOSS-N1"
        text = L(
            novice=(
                "Dell's manual has a table for builds that include the A2 graphics card. It lists "
                "three ways to fill the back of the server: with the riser card, with the BOSS-N1 "
                "boot card, or with neither. For a build with the graphics card and neither of the "
                "other two, the table says Not supported, and that is true whatever room the "
                "server goes in. So this build cannot be ordered, and nothing else is checked."
            ),
            standard=(
                "Table 4 of the manual (thermal restriction matrix with GPU) reads Not supported "
                "for Config 3, without riser and N1-BOSS. An A2 GPU with neither is refused in "
                "every class, so no room takes this build and the trace ends here."
            ),
            expert="Table 4, GPU in Config 3: Not supported in any class. Refused.",
        )
    elif b.highest_class == "A2":
        named = _join(b.blocking)
        label = f"Dell's A3/A4 list: {named} hold{'s' if len(b.blocking) == 1 else ''} this build to A2"
        text = L(
            novice=(
                f"Dell's manual sorts rooms into classes by how warm the air can get. Class A2 is "
                f"up to 35 °C, A3 up to 40 °C and A4 up to 45 °C. A closet that sometimes gets warm "
                f"needs a server rated for A3 or A4, and the manual lists what such a server may not "
                f"contain. This build has {named} in it, and the list says no to "
                f"{'it' if len(b.blocking) == 1 else 'each of them'}. So the build is only allowed "
                f"in an A2 room, up to 35 °C. Nothing in it is broken. The parts are fine; it is the "
                f"room that is no longer allowed to get warm. Swap {'it' if len(b.blocking) == 1 else 'them'} "
                f"for an 80 watt processor, no boot card, no graphics card and two power supplies, "
                f"and the same box may live at 40 or 45 °C."
            ),
            standard=(
                f"Dell's manual lists what an R360 may not contain in an ASHRAE A3 (40 °C) or A4 "
                f"(45 °C) room: a processor over 80 W, the BOSS-N1 (M.2) module, the A2 GPU, "
                f"non-Dell or over-25 W cards, and anything but two supplies in redundant mode. "
                f"This build has {named}, so it keeps only A2: 10 to 35 °C. Each part is legal on "
                f"its own (Table 3 rates every configuration to 35 °C); what it costs is the room. "
                f"The configurator names all of them, not just the first."
            ),
            expert=(
                f"A3/A4 list refuses {named}. Highest class A2 (35 °C at ≤900 m). Table 3 allows "
                f"every part at 35 °C."
            ),
        )
    else:
        label = "Dell's A3/A4 list: nothing in this build binds, so it keeps A4"
        text = L(
            novice=(
                f"Dell's manual sorts rooms into classes by how warm the air can get: A2 up to "
                f"35 °C, A3 up to 40 °C, A4 up to 45 °C. For the two warm classes it lists what the "
                f"server may not contain: a processor over 80 watts, the BOSS-N1 boot card, the A2 "
                f"graphics card, a card over 25 watts, or a single power supply. This build has none "
                f"of them. Its processor is {b.cpu_tdp_watts} watts, and it has two supplies. So "
                f"it may live in a room as warm as 45 °C, ten degrees warmer than a build with any "
                f"one of those parts."
            ),
            standard=(
                f"Dell's A3/A4 list (no processor over 80 W, no BOSS-N1, no A2 GPU, no card over "
                f"25 W, two supplies in redundant mode) does not bind: the {b.cpu} is "
                f"{b.cpu_tdp_watts} W and there are two supplies. The build keeps A4, 5 to 45 °C at "
                f"or below 900 m: ten degrees of room more than any build that carries one of "
                f"the listed parts."
            ),
            expert=f"A3/A4 list: no binding rule ({b.cpu_tdp_watts} W ≤ {A3A4_CPU_MAX_W} W, 2 PSUs). Keeps A4.",
        )
    return _state(1, b, closet=ROOM.start_c, hours=0.0, phase="rules", label=label, description=text,
                  active_regions=lit or list(_CPU), elapsed_seconds=60, cycle_cost=3)


def _outlet_step(b: Build) -> ClosetState:
    ok = outlet_ok(b)
    if ok and b.psu_type == "700-titanium":
        label = f"The 700 W Titanium supply on a {b.outlet_v} V outlet: accepted"
    elif ok:
        label = f"The 600 W Platinum supply takes the {b.outlet_v} V outlet"
    else:
        label = f"Refused: the 700 W Titanium supply does not take a {b.outlet_v} V outlet"
    if ok:
        text = L(
            novice=(
                f"Next the power. The supplies on this order are {b.psu_label}. Dell's shop prints "
                f"which wall sockets each supply works with, and this one works with the "
                f"{b.outlet_v} volt socket in this closet. In an American office the ordinary "
                f"socket is 120 volts; a 230 volt socket usually has to be put in by an electrician."
            ),
            standard=(
                f"The supplies are {b.psu_label}. Dell's product page states each supply's input "
                f"range, and the closet's {b.outlet_v} V outlet is inside it. (A US office's "
                f"ordinary outlet is 120 V; the 700 W Titanium needs 200 to 240 V.)"
            ),
            expert=f"{b.psu_label}: {b.outlet_v} V in range. Accepted.",
        )
    else:
        text = L(
            novice=(
                f"Next the power. This order picked the 700 watt Titanium supplies, the most "
                f"efficient ones Dell sells for this server. Dell's own shop says they work on "
                f"200 to 240 volts only, and adds in plain words: not for a 100 to 120 volt outlet. "
                f"The closet has an ordinary {b.outlet_v} volt socket. So the order is refused. The "
                f"600 watt Platinum supply, which takes anything from 100 to 240 volts, is the one "
                f"that fits this room. Nothing is switched on."
            ),
            standard=(
                f"The order names the 700 W Titanium supply, which Dell's product page lists as "
                f"\"700W MM HLAC (200-240V ONLY, not for 100-120V outlet)\". The closet's outlet is "
                f"{b.outlet_v} V, so the order is refused as picked. The 600 W Platinum "
                f"(100-240 Vac) is the supply this outlet takes. The trace ends here."
            ),
            expert=f"700 W HLAC needs 200-240 V; outlet {b.outlet_v} V. Refused. 600 W MM fits.",
        )
    return _state(2, b, closet=ROOM.start_c, hours=0.0, phase="outlet", label=label, description=text,
                  active_regions=["psus"], elapsed_seconds=120, cycle_cost=2)


def _altitude_step(b: Build) -> ClosetState:
    rows = {r.id: r for r in b.classes}
    a2, a3, a4 = rows["A2"].ceiling_c, rows["A3"].ceiling_c, rows["A4"].ceiling_c
    reading = ("the manual's tables: 1 °C per 300 m for every class above 900 m"
               if b.slopes == "manual"
               else "the technical guide as DCI-102 quotes it (not re-read): 300, 175 and 125 m per °C above 900 m")
    if b.altitude_m <= 900:
        label = f"At {b.altitude_m:,} m nothing is derated: {a2:g}, {a3:g} and {a4:g} °C"
    else:
        label = f"At {b.altitude_m:,} m the ceilings fall to {a2:.1f}, {a3:.1f} and {a4:.1f} °C"
    return _state(
        3, b, closet=ROOM.start_c, hours=0.0, phase="altitude", label=label,
        description=L(
            novice=(
                f"Thin air cools worse than thick air, so Dell lowers each class's limit high up. "
                f"This closet is at {b.altitude_m:,} metres. The twin is using {reading}. That puts "
                f"the A2 limit at {a2:.1f} °C, A3 at {a3:.1f} °C and A4 at {a4:.1f} °C here. This "
                f"build is allowed up to {b.ceiling_c:.1f} °C. Dell's two documents do not agree on "
                f"the slopes, and the manual's own A3/A4 page says the lowering starts at 950 m while "
                f"its tables say 900 m; the twin uses the tables."
            ),
            standard=(
                f"Above 900 m each class's maximum falls with altitude; the twin applies {reading}. "
                f"At {b.altitude_m:,} m: A2 {a2:.2f} °C, A3 {a3:.2f} °C, A4 {a4:.2f} °C. This "
                f"build's ceiling is {b.ceiling_c:.2f} °C. The manual's A3/A4 section says 950 m "
                f"where its Tables 1 to 3 say 900 m; the twin derates from 900 m."
            ),
            expert=f"{b.altitude_m} m, slopes={b.slopes}: A2 {a2:.2f}, A3 {a3:.2f}, A4 {a4:.2f} °C. Build {b.ceiling_c:.2f} °C.",
        ),
        active_regions=list(_ROOM), elapsed_seconds=180, cycle_cost=2,
    )


def _crossings(b: Build, temps: list[float]) -> dict[int, str]:
    """Tick index -> class id, for each class ceiling the simulated closet
    crosses within the horizon. Where two ceilings fall on one tick (they
    can meet at altitude), the build's own class names the step."""
    out: dict[int, str] = {}
    for r in b.classes:
        for i, t in enumerate(temps):
            if t >= r.ceiling_c:
                if i not in out or r.id == b.highest_class:
                    out[i] = r.id
                break
    return out


def _afternoon(b: Build) -> list[ClosetState]:
    temps = simulate_room()
    start = 240
    rows = {r.id: r for r in b.classes}
    first_hour = gradient_over_c(3600)
    first_15 = gradient_over_c(900)
    steps: list[ClosetState] = []
    steps.append(_state(
        4, b, closet=temps[0], hours=0.0, phase="cooling-stops",
        label="Noon: the closet's air conditioner trips",
        description=L(
            novice=(
                f"The server has been running in the closet for months. At noon on a hot day the "
                f"wall air conditioner trips and nobody notices. The closet is at "
                f"{temps[0]:.0f} °C, the same as the rest of the building, and from now on the only "
                f"way out for the heat of the server and the network gear (about "
                f"{ROOM.it_watts:.0f} watts together, a made-up figure) is through the walls and "
                f"under the door. The room starts to warm by about "
                f"{ROOM.initial_gradient_c_per_h:.1f} °C an hour. Dell also limits how fast the air "
                f"may change temperature: no more than {GRADIENT_C_PER_HOUR:g} °C in an hour or "
                f"{GRADIENT_C_PER_15_MIN:g} °C in 15 minutes. This closet stays well inside that. "
                f"All the closet's numbers are illustrative, but the order in which the limits are "
                f"crossed does not depend on them."
            ),
            standard=(
                f"Noon: the closet's air conditioner trips. The room starts at {temps[0]:.0f} °C "
                f"with {ROOM.it_watts:.0f} W of IT inside (illustrative; Dell publishes no R360 "
                f"draw), C = {ROOM.c_j_per_k / 1000:.0f} kJ/K and UA = {ROOM.ua_w_per_k:g} W/K "
                f"(both illustrative), so it heads for {ROOM.settles_c:.1f} °C with a time "
                f"constant of {ROOM.tau_s / 3600:.1f} h. The first hour adds {first_hour:.1f} °C and "
                f"the first 15 minutes {first_15:.1f} °C, inside the manual's gradient limits "
                f"({GRADIENT_C_PER_HOUR:g} °C per hour, {GRADIENT_C_PER_15_MIN:g} °C per 15 minutes)."
            ),
            expert=(
                f"t=0: T0 {temps[0]:.0f} °C, P {ROOM.it_watts:.0f} W, tau {ROOM.tau_s / 3600:.2f} h, "
                f"T_inf {ROOM.settles_c:.1f} °C, dT/dt {ROOM.initial_gradient_c_per_h:.1f} °C/h (limit 20)."
            ),
        ),
        active_regions=["fans", "drives", "psus"], elapsed_seconds=start, cycle_cost=2,
    ))
    crossings = _crossings(b, temps)
    hourly = {h * 3600 // TICK_S for h in range(1, HORIZON_S // 3600)}
    final = HORIZON_S // TICK_S
    for i in sorted(set(crossings) | hourly):
        t_s = i * TICK_S
        hours = t_s / 3600
        closet = temps[i]
        cls = crossings.get(i)
        if cls is not None:
            r = rows[cls]
            own = r.allowed and cls == b.highest_class
            beyond = r.allowed and cls != b.highest_class
            if own:
                label = f"{hours:.2f} h: the closet passes {r.ceiling_c:.1f} °C, the build's own {cls} ceiling"
            elif beyond:
                label = f"{hours:.2f} h: the closet passes the {cls} ceiling ({r.ceiling_c:.1f} °C); the build keeps a higher class"
            else:
                label = f"{hours:.2f} h: the closet passes the {cls} ceiling ({r.ceiling_c:.1f} °C), which this build may not claim"
            if own:
                text = L(
                    novice=(
                        f"{hours:.2f} hours after the air conditioner stopped, the closet reaches "
                        f"{closet:.1f} °C and passes {r.ceiling_c:.1f} °C, the warmest air Dell allows for "
                        f"this build here. From now on the server is running outside its rating. It does "
                        f"not stop at once, but nothing Dell promises holds any more. That is how long "
                        f"this build gave whoever has to come and fix the air conditioner."
                    ),
                    standard=(
                        f"At {hours:.2f} h the closet passes {r.ceiling_c:.1f} °C, this build's own "
                        f"{cls} ceiling at {b.altitude_m:,} m. The server is now outside its rating. The "
                        f"closed form gives {r.crossing_hours:.2f} h; the simulation crosses on the "
                        f"5-minute tick after it. That is the build's ride-through, and its class bought it."
                    ),
                    expert=f"t={hours:.2f} h: T={closet:.2f} °C > {cls} {r.ceiling_c:.1f} °C (own ceiling). Closed form {r.crossing_hours:.2f} h.",
                )
            elif beyond:
                text = L(
                    novice=(
                        f"{hours:.2f} hours in, the closet passes {r.ceiling_c:.1f} °C, the limit for "
                        f"class {cls}. A build held to {cls} would now be out of its rating. This one is "
                        f"rated for {b.highest_class}, so it carries on inside its limits for a while yet."
                    ),
                    standard=(
                        f"At {hours:.2f} h the closet passes the {cls} ceiling ({r.ceiling_c:.1f} °C). "
                        f"A build held to {cls} would be out of its rating now; this one keeps "
                        f"{b.highest_class} and is still inside."
                    ),
                    expert=f"t={hours:.2f} h: T > {cls} {r.ceiling_c:.1f} °C; build keeps {b.highest_class}.",
                )
            else:
                text = L(
                    novice=(
                        f"{hours:.2f} hours in, the closet passes {r.ceiling_c:.1f} °C, the limit for "
                        f"class {cls}. A build without {_join(b.blocking)} would still be inside its "
                        f"rating at this moment. This one lost that time when the room was checked at "
                        f"the start."
                    ),
                    standard=(
                        f"At {hours:.2f} h the closet passes the {cls} ceiling ({r.ceiling_c:.1f} °C). "
                        f"A build without {_join(b.blocking)} would have reached this point still in its "
                        f"rating; this build left it at the {b.highest_class} crossing."
                    ),
                    expert=f"t={hours:.2f} h: T > {cls} {r.ceiling_c:.1f} °C (not claimable: {_join(b.blocking)}).",
                )
            lit = ["cpu", "heatsink", "fans"] if own else ["fans", "drives"]
        else:
            label = f"{hours:.0f} h without cooling: the closet is at {closet:.1f} °C"
            text = L(
                novice=(
                    f"{hours:.0f} hour{'s' if hours != 1 else ''} after the air conditioner stopped, the "
                    f"closet is at {closet:.1f} °C. It warms more slowly now than at the start, because "
                    f"the warmer it gets the more heat leaks out through the walls."
                ),
                standard=(
                    f"{hours:.0f} h without cooling: {closet:.1f} °C, on the way to "
                    f"{ROOM.settles_c:.1f} °C. The rise slows as leakage through the walls grows with "
                    f"the difference to the building."
                ),
                expert=f"t={hours:.0f} h: T={closet:.2f} °C.",
            )
            lit = ["fans"]
        steps.append(_state(len(steps) + 4, b, closet=closet, hours=hours, phase="heating", label=label,
                            description=text, active_regions=lit, elapsed_seconds=start + t_s))
    closet = temps[final]
    own = rows[b.highest_class]
    gained = [r for r in b.classes if r.crossing_hours is not None]
    a2h = rows["A2"].crossing_hours
    steps.append(_state(
        len(steps) + 4, b, closet=closet, hours=HORIZON_S / 3600, phase="outcome",
        label=f"Eight hours on: the build kept {own.crossing_hours:.2f} h inside its rating",
        description=L(
            novice=(
                f"Eight hours after the air conditioner tripped the closet is at {closet:.1f} °C. "
                f"This build stayed inside Dell's limits for {own.crossing_hours:.2f} hours, because "
                f"it was rated for class {b.highest_class}. A build held to A2 would have had "
                f"{a2h:.2f} hours. The difference was decided on the order form, by the processor, "
                f"the boot card and the power supplies, long before anything got hot. The closet's "
                f"numbers are made up; the order of the crossings is not."
            ),
            standard=(
                f"Eight hours on, the closet is at {closet:.1f} °C. This build ({b.highest_class}) "
                f"stayed inside its rating for {own.crossing_hours:.2f} h; an A2-only build gets "
                f"{a2h:.2f} h in the same closet. The gap was bought on the configurator. The room's "
                f"constants are illustrative; the ordering of the crossings holds for any load. "
                f"Crossings: " + ", ".join(f"{r.id} {r.crossing_hours:.2f} h" for r in gained) + "."
            ),
            expert=(
                f"t=8 h: {closet:.2f} °C. Ride-through {b.highest_class} {own.crossing_hours:.2f} h vs "
                f"A2 {a2h:.2f} h. Crossings: "
                + ", ".join(f"{r.id} {r.crossing_hours:.2f} h" for r in gained) + "."
            ),
        ),
        active_regions=["cpu", "heatsink", "fans", "drives", "psus"],
        elapsed_seconds=start + HORIZON_S, cycle_cost=3,
    ))
    return steps


def simulate(b: RuleBuild = DEFAULT_BUILD) -> list[ClosetState]:
    """One build, from the order form to eight hours after the closet's
    cooling stops. A refused build ends at the step that refuses it."""
    model = build_model(b)
    steps = [_build_step(model), _rules_step(model, blocking(b, "A3") if model.highest_class else
                                             [p for p in ("gpu-a2-no-riser",)])]
    if model.highest_class == "":
        return steps
    steps.append(_outlet_step(model))
    if not outlet_ok(b):
        return steps
    steps.append(_altitude_step(model))
    return steps + _afternoon(model)
