"""Pure climb engine for the Dell PowerEdge R660xs.

``simulate(build)`` returns the deterministic trace of one build carried from
sea level to the top of the server's altitude range: the configuration and
TDP and the classes Dell's tables allow it, the three class lines at sea
level, then one step per altitude (900 m where derating starts, 1,600 m, the
build's own site, 2,400 m, each crossing of two class lines inside the
range, and 3,048 m). No FastAPI, no I/O, no timers, no randomness.

The one idea is that **altitude erases the class**. The manual derates A2 by
1 °C per 300 m, A3 by 1 °C per 175 m and A4 by 1 °C per 125 m above 900 m.
The lines meet at 3,000 m (A2 and A3) and about 3,043 m (A2 and A4), so what
A3 or A4 buys a build over A2 (``extended_rating_worth_c``) falls from 5 or
10 °C at sea level to nothing at 3,048 m. Every ceiling is Dell's table
arithmetic (``rules.py``); nothing here is a thermal model.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    Build,
    BuildRequest,
    ClimbState,
    Counter,
    Finding,
    OrderableCell,
    OrderableResponse,
    OrderableRow,
)
from .rules import (
    CLASS_IDS,
    CONFIG_BY_ID,
    CONFIGS,
    CROSSINGS,
    DEFAULT_BUILD,
    ENV,
    ISM_ENV_URL,
    ISM_THERMAL_URL,
    MATRIX,
    MAX_ALTITUDE_M,
    TDPS,
    THERMAL,
    build_ceiling_c,
    check,
    class_ceiling_c,
    classes_allowed,
    extended_rating_worth_c,
    fan_note,
    next_tdp,
    orderable,
    part_id,
    table_max_c,
)
from .rules import Build as RuleBuild

#: Altitudes every climb visits besides the crossings and the build's site.
WAYPOINTS_M = (900, 1600, 2400)


def to_rules(req: BuildRequest) -> RuleBuild:
    return check(RuleBuild(req.config, req.tdp, req.altitude_m))


def _findings(b: RuleBuild) -> list[Finding]:
    out = []
    pid = part_id(b.config, b.tdp)
    cfg = CONFIG_BY_ID[b.config]
    top = table_max_c(b.config, b.tdp)
    out.append(Finding(
        rule="table-max", verdict="allows" if top is not None else "refuses",
        text=(f"{cfg.table}: {cfg.label} at {b.tdp} W, {top} °C maximum ({fan_note(b.config, b.tdp)})."
              if top is not None else f"{cfg.table}: {cfg.label} at {b.tdp} W is marked * (not supported)."),
        source=f"{THERMAL}, {cfg.table}", quote=f"{cfg.label}: {b.tdp} W → {top if top is not None else '*'}",
        url=ISM_THERMAL_URL, verified=False,
    ))
    for cls in CLASS_IDS:
        if cls == "A2":
            continue
        cell = MATRIX.parts[pid][cls]
        out.append(Finding(
            rule=f"class-{cls.lower()}", verdict="allows" if cell.verdict == "std" else "blocks",
            text=f"{cls}: {'allowed' if cell.verdict == 'std' else 'not supported'} ({cell.note}).",
            source=cell.table, quote=cell.note, url=ISM_THERMAL_URL, verified=False,
        ))
    out.append(Finding(
        rule="slopes", verdict="note",
        text="Each class loses 1 °C per 300 m (A2), 175 m (A3) or 125 m (A4) above 900 m.",
        source=f"{ENV}, Tables 1 to 3",
        quote="Maximum temperature is reduced by 1°C/300 m (A2), 1°C/175 m (A3), 1°C/125 m (A4) above 900 m",
        url=ISM_ENV_URL, verified=True,
    ))
    return out


def build_model(b: RuleBuild = DEFAULT_BUILD) -> Build:
    cfg = CONFIG_BY_ID[b.config]
    allowed = classes_allowed(b.config, b.tdp)
    got = build_ceiling_c(b.config, b.tdp, b.altitude_m)
    worth = extended_rating_worth_c(b.config, b.tdp, b.altitude_m)
    findings = _findings(b)
    if got is None:
        return Build(config=b.config, config_label=cfg.label, tdp_watts=b.tdp, altitude_m=b.altitude_m,
                     table_max_c=None, fan="", classes_allowed=[], ceiling_c=None, ceiling_class="",
                     headline="Refused: not supported in any class", refused=True,
                     reason=f"{cfg.table} marks {cfg.label} at {b.tdp} W not supported.", findings=findings)
    ceiling, cls = got
    return Build(
        config=b.config, config_label=cfg.label, tdp_watts=b.tdp, altitude_m=b.altitude_m,
        table_max_c=table_max_c(b.config, b.tdp), fan=fan_note(b.config, b.tdp), classes_allowed=allowed,
        ceiling_c=round(ceiling, 2), ceiling_class=cls,
        headline=f"Rated to {allowed[-1]}; {ceiling:.2f} °C at {b.altitude_m:,} m",
        refused=False,
        reason=(f"{allowed[-1]} buys {worth:.2f} °C over A2 at {b.altitude_m:,} m." if allowed[-1] != "A2"
                else "A2 only: the tables allow no warmer class."),
        findings=findings,
    )


def _lines(h: float) -> tuple[float, float, float]:
    return tuple(round(class_ceiling_c(c, h), 2) for c in CLASS_IDS)  # type: ignore[return-value]


def _state(step: int, phase: str, b: RuleBuild, h: float, label: str, description: str, lit: list[str],
           cost: int = 1) -> ClimbState:
    a2, a3, a4 = _lines(h)
    ceiling, cls = build_ceiling_c(b.config, b.tdp, h)  # type: ignore[misc]
    worth = round(extended_rating_worth_c(b.config, b.tdp, h), 2)
    nxt = next_tdp(b.tdp)
    nxt_got = build_ceiling_c(b.config, nxt, h) if nxt is not None else None
    nxt_c = round(nxt_got[0], 2) if nxt_got is not None else None
    allowed = classes_allowed(b.config, b.tdp)
    counters = [
        Counter(label=f"what {allowed[-1]} buys over A2", value=f"{worth:.2f} °C", hero=True),
        Counter(label="altitude", value=f"{h:,.1f} m"),
        Counter(label="A2 / A3 / A4 ceilings", value=f"{a2:.2f} / {a3:.2f} / {a4:.2f} °C"),
        Counter(label="spread between the class lines", value=f"{max(a2, a3, a4) - min(a2, a3, a4):.2f} °C"),
        Counter(label="this build's ceiling", value=f"{ceiling:.2f} °C ({cls} line)"),
        Counter(label=f"the same build at {nxt} W" if nxt else "the next TDP row",
                value=f"{nxt_c:.2f} °C" if nxt_c is not None else "none"),
    ]
    return ClimbState(
        step=step, phase=phase, label=label, description=description, active_regions=lit,
        elapsed_seconds=step * 60, altitude_m=round(h, 1), ceiling_a2_c=a2, ceiling_a3_c=a3, ceiling_a4_c=a4,
        class_spread_c=round(max(a2, a3, a4) - min(a2, a3, a4), 2), build_ceiling_c=round(ceiling, 2),
        build_class=cls, extended_rating_worth_c=worth, next_tdp_ceiling_c=nxt_c, counters=counters,
        cycle_cost=cost,
    )


def _buys(best: str, worth: float) -> str:
    return f"{best} buys {worth:.2f} °C" if best != "A2" else "A2 only, nothing extra to lose"


def _crossing_name(a: str, b: str) -> str:
    return f"{a} meets {b}"


def simulate(b: RuleBuild = DEFAULT_BUILD) -> list[ClimbState]:
    cfg = CONFIG_BY_ID[b.config]
    allowed = classes_allowed(b.config, b.tdp)
    top = table_max_c(b.config, b.tdp)
    if not allowed:
        # Refused: one step, and nothing to carry up the mountain. The state
        # carries the class lines at sea level so the shape stays the same.
        a2, a3, a4 = _lines(0)
        return [ClimbState(
            step=0, phase="build", label=f"Refused: {cfg.label} at {b.tdp} W is not supported",
            description=L(
                novice=(f"Dell's table marks this combination, the {cfg.label.lower()} front with a "
                        f"{b.tdp} watt processor, as not supported. There is nothing to rate."),
                standard=f"{cfg.table} marks {cfg.label} at {b.tdp} W with *: not supported in any class.",
                expert=f"{cfg.label} @ {b.tdp} W: * (not supported).",
            ),
            active_regions=["cpu1", "drives"], elapsed_seconds=0, altitude_m=0, ceiling_a2_c=a2, ceiling_a3_c=a3,
            ceiling_a4_c=a4, class_spread_c=round(a4 - a2, 2), build_ceiling_c=0.0, build_class="",
            extended_rating_worth_c=0.0, next_tdp_ceiling_c=None,
            counters=[Counter(label="classes allowed", value="none", hero=True)],
        )]

    best = allowed[-1]
    steps: list[ClimbState] = []
    sea_worth = extended_rating_worth_c(b.config, b.tdp, 0)

    # 0. The build.
    steps.append(_state(
        0, "build", b, 0,
        label=f"{cfg.label} at {b.tdp} W: rated to {best}",
        description=L(
            novice=(
                f"This PowerEdge R660xs has the {cfg.label.lower()} front and processors of {b.tdp} watts. "
                f"Dell's table says this build may run with room air up to {top} °C. Dell's lists for "
                f"warm rooms then decide which classes it may claim: "
                f"{', '.join(allowed)}. Class A2 means air up to 35 °C, A3 up to 40 °C and A4 up to "
                f"45 °C, all measured at or below 900 metres above sea level."
            ),
            standard=(
                f"{cfg.label}, {b.tdp} W: {cfg.table} gives {top} °C ({fan_note(b.config, b.tdp)}). The A3 "
                f"and A4 lists (Tables 6 to 11) allow {', '.join(allowed)}. A2 is 35 °C, A3 40 °C, A4 "
                f"45 °C at or below 900 m."
            ),
            expert=f"{cfg.label} @ {b.tdp} W: {top} °C, classes {'/'.join(allowed)}.",
        ),
        lit=["cpu1", "cpu2", "drives"] + (["rear"] if cfg.rear else []),
        cost=2,
    ))

    # 1. Sea level.
    steps.append(_state(
        1, "sea-level", b, 0,
        label=f"Sea level: {_buys(best, sea_worth)}" + (" over A2" if best != "A2" else ""),
        description=L(
            novice=(
                f"At sea level the classes are five degrees apart: 35, 40 and 45 °C. This build may "
                f"claim {best}, so it is rated {sea_worth:.0f} °C warmer than a build that can only claim "
                f"A2. That margin is what a cooler configuration or a smaller processor bought."
            ),
            standard=(
                f"At sea level the lines are 35, 40 and 45 °C. Rated to {best}, the build's ceiling is "
                f"{build_ceiling_c(b.config, b.tdp, 0)[0]:.1f} °C: {sea_worth:.1f} °C over A2."  # type: ignore[index]
            ),
            expert=f"0 m: 35/40/45; {best} worth {sea_worth:.1f} °C.",
        ),
        lit=["fans", "drives"],
    ))

    # The climb: waypoints, the build's site, each crossing inside the range, the top.
    points: list[tuple[float, str, str]] = [(float(h), "climb", "") for h in WAYPOINTS_M]
    if 0 < b.altitude_m < MAX_ALTITUDE_M and b.altitude_m not in WAYPOINTS_M:
        points.append((float(b.altitude_m), "climb", "site"))
    for a, c, h in CROSSINGS:
        if h <= MAX_ALTITUDE_M:
            points.append((h, "crossing", _crossing_name(a, c)))
    points.sort(key=lambda p: p[0])
    for h, phase, tag in points:
        i = len(steps)
        worth = extended_rating_worth_c(b.config, b.tdp, h)
        a2, a3, a4 = _lines(h)
        ceiling, cls = build_ceiling_c(b.config, b.tdp, h)  # type: ignore[misc]
        if phase == "crossing":
            label = f"{tag} at {h:,.1f} m: {_buys(best, worth)}"
            description = L(
                novice=(
                    f"At {h:,.0f} metres two of the lines meet: {tag}. The thinner air carries less heat "
                    f"away, and Dell takes more off the warmer classes for each metre of height, so they "
                    f"have been catching up with A2 all the way up. Here A2 allows {a2:.2f} °C, A3 "
                    f"{a3:.2f} °C and A4 {a4:.2f} °C. The extra rating this build paid for is worth "
                    f"{worth:.2f} °C at this height."
                ),
                standard=(
                    f"{tag} at {h:,.1f} m: A2 {a2:.2f}, A3 {a3:.2f}, A4 {a4:.2f} °C. The steeper A3 (1 °C per "
                    f"175 m) and A4 (1 °C per 125 m) slopes have closed the 5 °C gaps. What {best} buys this "
                    f"build over A2: {worth:.2f} °C (it was {sea_worth:.1f} at sea level)."
                ),
                expert=f"{tag} @ {h:,.1f} m: {a2:.2f}/{a3:.2f}/{a4:.2f}; {best} worth {worth:.2f} °C.",
            )
            lit = ["fans", "cpu1", "cpu2"]
        else:
            where = "where derating starts" if h == 900 else ("the build's site" if h == b.altitude_m else "")
            label = f"{h:,.0f} m{f' ({where})' if where else ''}: {_buys(best, worth)}"
            description = L(
                novice=(
                    f"At {h:,.0f} metres the air is thinner and carries less heat, so Dell lowers every "
                    f"class's limit: A2 to {a2:.2f} °C, A3 to {a3:.2f} °C, A4 to {a4:.2f} °C. This build's "
                    f"limit is {ceiling:.2f} °C. What its {best} rating buys over A2 has shrunk to "
                    f"{worth:.2f} °C."
                ),
                standard=(
                    f"{h:,.0f} m{f' ({where})' if where else ''}: A2 {a2:.2f}, A3 {a3:.2f}, A4 {a4:.2f} °C; the build's ceiling "
                    f"{ceiling:.2f} °C on the {cls} line. {best} over A2: {worth:.2f} °C."
                ),
                expert=f"{h:,.0f} m: {a2:.2f}/{a3:.2f}/{a4:.2f}; build {ceiling:.2f} ({cls}); worth {worth:.2f}.",
            )
            lit = ["fans"]
        steps.append(_state(i, phase, b, h, label, description, lit, cost=2 if phase == "crossing" else 1))

    # The top of the range.
    h = float(MAX_ALTITUDE_M)
    a2, a3, a4 = _lines(h)
    worth = extended_rating_worth_c(b.config, b.tdp, h)
    ceiling, cls = build_ceiling_c(b.config, b.tdp, h)  # type: ignore[misc]
    a3a4 = next(x for x in CROSSINGS if x[:2] == ("A3", "A4"))[2]
    steps.append(_state(
        len(steps), "top", b, h,
        label=f"3,048 m, the top of the range: the classes are {max(a2, a3, a4) - min(a2, a3, a4):.2f} °C apart",
        description=L(
            novice=(
                f"At 3,048 metres, the highest place Dell supports this server, the three limits are "
                f"{a2:.2f}, {a3:.2f} and {a4:.2f} °C: almost the same number. A build rated for the warm "
                f"classes and a build rated only for A2 may run in exactly the same room here. The "
                f"rating this build paid for is worth {worth:.2f} °C."
            ),
            standard=(
                f"At 3,048 m (Table 5's maximum) A2 is {a2:.2f}, A3 {a3:.2f} and A4 {a4:.2f} °C. A3 is "
                f"now the lowest line; the build keeps the {cls} line at {ceiling:.2f} °C, and {best} is "
                f"worth {worth:.2f} °C over A2. A3 and A4 would meet at {a3a4:,.1f} m, past the range."
            ),
            expert=f"3,048 m: {a2:.2f}/{a3:.2f}/{a4:.2f}; build {ceiling:.2f} ({cls}); worth {worth:.2f}.",
        ),
        lit=["cpu1", "cpu2", "fans", "drives"],
        cost=2,
    ))
    return steps


# The room grid's words. None of them names a room, an altitude or a count,
# so one registration covers every request.
_GRID_INTRO = L(
    novice=(
        "Start from your room instead of from the server. Set the warmest the room gets and how high "
        "above sea level the building is. Each square is one server you could ask for: a front drive "
        "layout and a processor wattage. A filled square is one Dell says may run there. This is a "
        "temperature limit only, not whether Dell has it in stock or what it costs."
    ),
    standard=(
        "Start from the room: its warmest temperature and the site's altitude. Each cell is one of "
        "11 drive configurations at one of 8 processor base TDPs, lit if Dell's ambient limit for it "
        "reaches the room. The limit is thermal only; it says nothing about stock or price."
    ),
    expert="11 configurations x 8 TDPs; lit where ceiling(h) >= room. Thermal limit only, not availability.",
)
_GRID_HOW = L(
    novice=(
        "A filled square shows how many degrees are left over. A striped square is too warm for that "
        "server, and says the height above which it stopped being allowed; if it just says too warm, "
        "the room is too warm for that server even at sea level. A cross-hatched square is a "
        "combination Dell does not support at any temperature. Press a square to follow that server up "
        "the mountain."
    ),
    standard=(
        "Filled: the margin in °C. Striped: too warm, with the altitude above which the build dropped "
        "out, or \"too warm\" if it is out even at sea level. Cross-hatched: marked * in Table 1. Activate "
        "a cell to open that build's climb."
    ),
    expert="Filled: margin, °C. Striped: drop-out altitude. Cross-hatched: *. Cell opens #build.",
)
_GRID_READING = L(
    novice=(
        "Where a server may use more than one of Dell's temperature classes, this page takes whichever "
        "gives the warmest limit at your height. That is this simulation's reading of the tables, not "
        "a sentence from Dell."
    ),
    standard=(
        "Each cell takes the best line over every class the build is allowed. That is this twin's "
        "reading; taking the warmest class alone would give a lower ceiling above 3,000 m."
    ),
    expert="Ceiling = max over allowed classes (twin's reading, not Dell's words).",
)
_GRID_SOURCE = L(
    novice=(
        "Dell's temperature tables for this server were read only through a tool that summarised the "
        "page, so check them against Dell's own page before relying on a square."
    ),
    standard=(
        "The thermal restriction tables (Tables 1, 2 and 6 to 11) were read only through a summarising "
        "reader: every cell here is summarised, not read by eye. The derating slopes are from the manual."
    ),
    expert="Thermal cells: summarised, not read by eye. Slopes: manual Tables 1 to 3.",
)


def orderable_model(room_c: float, altitude_m: int) -> OrderableResponse:
    cells = orderable(room_c, altitude_m)
    return OrderableResponse(
        room_c=room_c, altitude_m=altitude_m,
        count=sum(c.lit for c in cells), total=len(cells), supported=sum(c.supported for c in cells),
        rows=[OrderableRow(id=c.id, label=c.label) for c in CONFIGS], tdps=list(TDPS),
        cells=[OrderableCell(
            config=c.config, config_label=CONFIG_BY_ID[c.config].label, tdp_watts=c.tdp, supported=c.supported,
            ceiling_c=None if c.ceiling_c is None else round(c.ceiling_c, 2),
            # "+ 0.0" turns a rounded -0.0 into 0.0.
            margin_c=None if c.margin_c is None else round(c.margin_c, 2) + 0.0,
            limit_class=c.limit_class, lit=c.lit, lit_up_to_m=c.lit_up_to_m,
        ) for c in cells],
        title="What your room leaves within Dell's ambient limit",
        intro=_GRID_INTRO, how_to_read=_GRID_HOW, reading=_GRID_READING,
        source_note=_GRID_SOURCE, source_url=ISM_THERMAL_URL,
    )
