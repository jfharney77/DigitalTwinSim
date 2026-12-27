"""Pure engine for the Dell PowerEdge R7715: which processor a per-core licence picks.

    work(cpu)          = cores x rate(cpu)
    cost_year(cpu, L)  = hardware(cpu) / years + cores x L + energy(cpu)
    cost_per_work      = cost_year / work
                       = intercept(cpu) + slope(cpu) x L
    best(L)            = the part with the lowest cost per unit of work at L

``L`` is the licence in dollars per core per year. Cost per unit of work is a
straight line in ``L`` for each processor, so the cheapest part over the whole
axis is the lower envelope of eighteen lines, and the licence prices at which
the answer changes (``crossovers``) are where two of those lines meet. They
are computed here, never typed.

Two rate models:

- ``amd-clocks`` (the default): rate = AMD's published all-core boost clock in
  GHz, so work is in core-GHz. The clocks are sourced; taking work to be
  cores x clock is the twin's model. It ignores cache and memory bandwidth.
- ``cube-root`` (the catalog item's estimate): rate = ((TDP - 60 W) / cores)
  ^ (1/3), from dynamic power P ~ f V^2 with V ~ f. A teaching estimate.

Two hardware bases: ``dell-listed`` is Dell's starting price plus the page's
price difference for the processor (sourced, 2026-12-19); ``flat`` is the
catalog item's $20,000 for every build (an estimate). Liquid cooling for parts
over the default heat sink's 240 W and an energy term at TDP are optional.

No FastAPI, no IO, no clock, no randomness (AST-checked).
"""

from __future__ import annotations

from .leveling import L
from .menu import (
    CPU_BY_ID,
    DEFAULT_HEATSINK_LIMIT_W,
    F_SERIES,
    LIQUID_COOLING_USD,
    MENU,
    STARTING_PRICE_USD,
    Cpu,
    fits_default_heatsink,
)
from .models import (
    Assumptions,
    Basis,
    CostAnswer,
    Crossover,
    LicenceState,
    MenuRow,
    PartCost,
    PartLine,
)

HOURS_PER_YEAR = 8760
MOST_CORES = max(MENU, key=lambda c: c.cores).id          # 9845
FEWEST_FAST_CORES = "9175f"                               # 16 cores, the highest clock


# --- the model ---------------------------------------------------------------

def per_core_rate(cpu: Cpu, a: Assumptions) -> float:
    """Work per core. ``amd-clocks``: GHz. ``cube-root``: a relative unit."""
    if a.model == "amd-clocks":
        return cpu.all_core_ghz
    return ((cpu.tdp_w - a.uncore_w) / cpu.cores) ** (1.0 / 3.0)


def work(cpu: Cpu, a: Assumptions) -> float:
    return cpu.cores * per_core_rate(cpu, a)


def listed_price(cpu: Cpu) -> float:
    """Dell's starting price with this processor chosen and nothing else changed."""
    return round(STARTING_PRICE_USD + cpu.price_delta_usd, 2)


def hardware(cpu: Cpu, a: Assumptions) -> float:
    base = listed_price(cpu) if a.hardware == "dell-listed" else a.flat_hardware_usd
    if a.liquid_over_limit and cpu.tdp_w > DEFAULT_HEATSINK_LIMIT_W:
        base += LIQUID_COOLING_USD
    return base


def energy_year(cpu: Cpu, a: Assumptions) -> float:
    """The processor at its TDP all year: an upper estimate, off by default."""
    return cpu.tdp_w / 1000.0 * HOURS_PER_YEAR * a.energy_usd_per_kwh


def line(cpu: Cpu, a: Assumptions) -> tuple[float, float]:
    """(intercept, slope) of cost per unit of work against the licence."""
    w = work(cpu, a)
    return (hardware(cpu, a) / a.years + energy_year(cpu, a)) / w, cpu.cores / w


def cost_year(cpu: Cpu, licence: float, a: Assumptions) -> float:
    return hardware(cpu, a) / a.years + cpu.cores * licence + energy_year(cpu, a)


def cost_per_work(cpu: Cpu, licence: float, a: Assumptions) -> float:
    return cost_year(cpu, licence, a) / work(cpu, a)


def ranked(licence: float, a: Assumptions) -> list[Cpu]:
    """The menu, cheapest per unit of work first. On an exact tie the part with
    the flatter line comes first: it is the one that wins just above."""
    return sorted(MENU, key=lambda c: (cost_per_work(c, licence, a), line(c, a)[1]))


def best(licence: float, a: Assumptions) -> Cpu:
    return ranked(licence, a)[0]


def envelope(a: Assumptions) -> list[tuple[float, Cpu]]:
    """The lower envelope over licence >= 0 as (licence it starts at, part)."""
    current = best(0.0, a)
    at = 0.0
    out = [(0.0, current)]
    while True:
        ci, cs = line(current, a)
        nxt: tuple[float, float, Cpu] | None = None
        for cpu in MENU:
            i, s = line(cpu, a)
            if s >= cs:
                continue  # never catches up: its line is at least as steep
            x = (i - ci) / (cs - s)
            if x < at:
                continue
            if nxt is None or x < nxt[0] or (x == nxt[0] and s < nxt[1]):
                nxt = (x, s, cpu)
        if nxt is None:
            return out
        at, _, current = nxt
        out.append((at, current))


def crossovers(a: Assumptions) -> list[Crossover]:
    env = envelope(a)
    return [
        Crossover(licence_per_core_year=round(x, 2), from_id=prev.id, to_id=cpu.id)
        for (_, prev), (x, cpu) in zip(env, env[1:])
    ]


# --- served shapes -----------------------------------------------------------

def menu_rows() -> list[MenuRow]:
    return [
        MenuRow(
            id=c.id, model=c.model, cores=c.cores, threads=c.threads, tdp_w=c.tdp_w, base_ghz=c.base_ghz,
            cache_mb=c.l3_mb, price_delta_usd=c.price_delta_usd, listed_price_usd=listed_price(c),
            all_core_ghz=c.all_core_ghz, max_ghz=c.max_ghz, amd_list_usd=c.amd_1ku_usd,
            fits_default_heatsink=fits_default_heatsink(c), f_series=c.id in F_SERIES, amd_url=c.amd_url,
        )
        for c in MENU
    ]


def part_cost(cpu: Cpu, licence: float, a: Assumptions, winner: str) -> PartCost:
    hw = hardware(cpu, a)
    return PartCost(
        id=cpu.id, model=cpu.model, cores=cpu.cores, tdp_w=cpu.tdp_w,
        rate=round(per_core_rate(cpu, a), 4), work=round(work(cpu, a), 2),
        hardware_usd=round(hw, 2), hardware_year_usd=round(hw / a.years, 2),
        licence_year_usd=round(cpu.cores * licence, 2), energy_year_usd=round(energy_year(cpu, a), 2),
        cost_year_usd=round(cost_year(cpu, licence, a), 2),
        cost_per_work=round(cost_per_work(cpu, licence, a), 2),
        fits_default_heatsink=fits_default_heatsink(cpu), best=cpu.id == winner,
    )


def table(licence: float, a: Assumptions) -> list[PartCost]:
    """Every part at one licence, in menu order."""
    winner = best(licence, a).id
    return [part_cost(c, licence, a, winner) for c in MENU]


def lines(a: Assumptions) -> list[PartLine]:
    on = {cpu.id for _, cpu in envelope(a)}
    out = []
    for c in MENU:
        i, s = line(c, a)
        out.append(PartLine(id=c.id, model=c.model, cores=c.cores, intercept=round(i, 6), slope=round(s, 6),
                            on_envelope=c.id in on))
    return out


def licence_share_pct(cpu: Cpu, licence: float, a: Assumptions) -> float:
    total = cost_year(cpu, licence, a)
    return round(100.0 * cpu.cores * licence / total, 1) if total else 0.0


def basis(a: Assumptions) -> Basis:
    estimates = ["Work per processor is cores x per-core rate: the twin's model, not a benchmark."]
    if a.model == "amd-clocks":
        unit = "core-GHz"
        rate = "AMD's all-core boost clock for each processor (AMD's product pages)"
    else:
        unit = "relative unit"
        rate = f"Estimate: ((TDP - {a.uncore_w:g} W) / cores) to the power 1/3, the cube-root rule"
        estimates.append(f"The cube-root clock rule and its {a.uncore_w:g} W for everything but the cores.")
    if a.hardware == "dell-listed":
        hw = "Dell's starting price plus the page's price difference for the processor"
    else:
        hw = f"Estimate: ${a.flat_hardware_usd:,.0f} for every build"
        estimates.append(f"The ${a.flat_hardware_usd:,.0f} hardware price, the same for every processor.")
    if a.liquid_over_limit:
        hw += f", plus Dell's ${LIQUID_COOLING_USD:,.2f} liquid cooling for parts over {DEFAULT_HEATSINK_LIMIT_W} W"
        estimates.append(
            f"That every part over {DEFAULT_HEATSINK_LIMIT_W} W takes the liquid option: the page lists no other "
            f"heat sink, and Dell's thermal tables were not read."
        )
    estimates.append(f"Hardware spread over {a.years} years with no resale value.")
    if a.energy_usd_per_kwh:
        estimates.append(f"Energy as the processor's TDP all year at ${a.energy_usd_per_kwh:g} per kWh.")
    return Basis(
        estimate=a.model != "amd-clocks" or a.hardware != "dell-listed",
        work_unit=unit, rate=rate, hardware=hw, estimates=estimates,
    )


def answer(licence: float, a: Assumptions) -> CostAnswer:
    """The menu at one licence under any assumptions: ``POST /api/cost``."""
    win = best(licence, a)
    return CostAnswer(
        assumptions=a, basis=basis(a), licence_per_core_year=licence, best=win.id, best_model=win.model,
        fits_default_heatsink=fits_default_heatsink(win), licence_share_pct=licence_share_pct(win, licence, a),
        table=table(licence, a), lines=lines(a), crossovers=crossovers(a),
    )



# --- the trace ---------------------------------------------------------------

STORY_ID = "amd-clocks"
LIQUID_ID = "with-liquid"
ESTIMATE_ID = "cube-root"

#: Licence prices each trace stops at, in dollars per core per year.
STORY_AXIS = (0, 10, 20, 100, 300, 1000, 2000, 5000, 15000)
ESTIMATE_AXIS = (0, 60, 100, 130, 190, 550, 1000, 2000, 5000)

STORY_PHASES = (
    "no-licence", "licence-starts", "most-cores-lose", "licence-bites", "f-series-wins",
    "fewer-faster-cores", "licence-is-the-server", "sixteen-cores-wait", "sixteen-cores-win",
)
ESTIMATE_PHASES = (
    "estimate-no-licence", "estimate-60", "estimate-100", "estimate-130", "estimate-190",
    "estimate-550", "estimate-1000", "estimate-2000", "estimate-5000",
)

#: scenario id -> (assumptions, axis, phases)
TRACES: dict[str, tuple[Assumptions, tuple[int, ...], tuple[str, ...]]] = {
    STORY_ID: (Assumptions(), STORY_AXIS, STORY_PHASES),
    LIQUID_ID: (Assumptions(liquid_over_limit=True), STORY_AXIS, STORY_PHASES),
    ESTIMATE_ID: (Assumptions(model="cube-root", hardware="flat"), ESTIMATE_AXIS, ESTIMATE_PHASES),
}

#: The step the tour's signature beat points at.
SIGNATURE_PHASE = "licence-is-the-server"


def _usd(x: float) -> str:
    """Whole dollars above $1,000, cents below."""
    return f"${x:,.0f}" if abs(x) >= 1000 else f"${x:,.2f}"


def _state(step: int, phase: str, licence: float, a: Assumptions, label: str, description: str,
           regions: list[str], cost: int = 1) -> LicenceState:
    order = ranked(licence, a)
    win, second = order[0], order[1]
    hw_year = hardware(win, a) / a.years
    return LicenceState(
        step=step, phase=phase, label=label, description=description, active_regions=regions,
        licence_per_core_year=licence, best=win.id, best_model=win.model, best_cores=win.cores,
        best_tdp_w=win.tdp_w, best_cost_per_work=round(cost_per_work(win, licence, a), 2),
        watts_per_core=round(win.tdp_w / win.cores, 2), fits_default_heatsink=fits_default_heatsink(win),
        hardware_year_usd=round(hw_year, 2), licence_year_usd=round(win.cores * licence, 2),
        energy_year_usd=round(energy_year(win, a), 2), cost_year_usd=round(cost_year(win, licence, a), 2),
        licence_share_pct=licence_share_pct(win, licence, a),
        runner_up=second.id, runner_up_cost_per_work=round(cost_per_work(second, licence, a), 2),
        most_cores_cost_per_work=round(cost_per_work(CPU_BY_ID[MOST_CORES], licence, a), 2),
        fewest_fast_cores_cost_per_work=round(cost_per_work(CPU_BY_ID[FEWEST_FAST_CORES], licence, a), 2),
        table=[part_cost(c, licence, a, win.id) for c in MENU],
        estimate=basis(a).estimate, elapsed_seconds=30 * step, cycle_cost=cost,
    )


def _pct_dearer(x: float, than: float) -> str:
    return f"{100.0 * (x / than - 1.0):.1f}%"


def _story(a: Assumptions) -> list[LicenceState]:
    """Nine licence prices under AMD's clocks and Dell's listed prices."""
    cross = crossovers(a)
    first, second, third = (c.licence_per_core_year for c in cross)
    many, few = CPU_BY_ID[MOST_CORES], CPU_BY_ID[FEWEST_FAST_CORES]
    liquid = (
        f" Liquid cooling at ${LIQUID_COOLING_USD:,.2f} is priced into every part over "
        f"{DEFAULT_HEATSINK_LIMIT_W} W."
        if a.liquid_over_limit else ""
    )

    def c(cpu: Cpu, licence: float) -> str:
        return _usd(cost_per_work(cpu, licence, a))

    def win(licence: float) -> Cpu:
        return best(licence, a)

    def share(licence: float) -> str:
        return f"{licence_share_pct(win(licence), licence, a):g}%"

    w0, w2, w4, w8 = win(0), win(20), win(300), win(15000)
    r5, r7 = ranked(1000, a)[1], ranked(5000, a)[1]
    hw6 = hardware(w4, a) / a.years
    year6 = cost_year(w4, 2000, a)
    gap7 = _pct_dearer(cost_per_work(few, 5000, a), cost_per_work(w4, 5000, a))
    gap8 = _pct_dearer(cost_per_work(w4, 15000, a), cost_per_work(few, 15000, a))
    clock_edge = _pct_dearer(few.all_core_ghz, w4.all_core_ghz)
    steps = [
        _state(0, "no-licence", 0, a,
               f"No licence: the {w0.cores}-core {w0.model} is cheapest per unit of work",
               L(
                   novice=(
                       f"Start with software that costs nothing per core. Dell's page lists eighteen "
                       f"processors for this server. Count the work a processor can do as its cores times "
                       f"the speed of each core, and divide what the server costs each year by that. The "
                       f"winner is the chip with the most cores, the {w0.cores}-core {w0.model}: about "
                       f"{c(w0, 0)} for each unit of work in a year. The 16-core {few.model} costs "
                       f"{c(few, 0)}, over five times as much, because the box is not much cheaper and "
                       f"it has a tenth of the cores.{liquid}"
                   ),
                   plain=(
                       f"With no licence the only cost is the server, spread over {a.years} years. Work is "
                       f"cores times AMD's all-core clock. The {w0.cores}-core {w0.model} does the most "
                       f"work for the money, {c(w0, 0)} per core-GHz a year, and the 16-core {few.model} "
                       f"costs {c(few, 0)}: nearly the same box with a tenth of the cores.{liquid}"
                   ),
                   standard=(
                       f"Licence $0. Work = cores x AMD's all-core boost clock; cost = Dell's listed price "
                       f"over {a.years} years. The {w0.model} ({w0.cores} cores, {w0.all_core_ghz:g} GHz) "
                       f"wins at {c(w0, 0)} per core-GHz a year; the {few.model} (16 cores, "
                       f"{few.all_core_ghz:g} GHz) costs {c(few, 0)}.{liquid}"
                   ),
                   technical=(
                       f"L = 0: the intercepts alone. {w0.model} {c(w0, 0)} per core-GHz-year "
                       f"({_usd(hardware(w0, a))} / {a.years} y / {work(w0, a):g} core-GHz); {few.model} "
                       f"{c(few, 0)}.{liquid}"
                   ),
                   expert=f"L=0: {w0.model} {c(w0, 0)}; {few.model} {c(few, 0)} per core-GHz-yr.",
               ),
               ["cpu"]),
        _state(1, "licence-starts", 10, a,
               f"$10 a core: the {win(10).model} still wins, and the licence is {share(10)} of its yearly cost",
               L(
                   novice=(
                       f"Now the software charges $10 a year for every core. That sounds small, but the "
                       f"{win(10).model} has {win(10).cores} cores, so it pays {_usd(win(10).cores * 10)} "
                       f"a year in licences. That is already {share(10)} of everything the server costs "
                       f"in a year. It is still the cheapest way to get work done, at {c(win(10), 10)} a "
                       f"unit, but the chips with fewer cores are catching up."
                   ),
                   plain=(
                       f"At $10 a core a year the {win(10).model} pays {_usd(win(10).cores * 10)} a year "
                       f"for its {win(10).cores} cores, {share(10)} of its yearly cost. It still wins at "
                       f"{c(win(10), 10)} per core-GHz, with the {ranked(10, a)[1].model} close behind at "
                       f"{c(ranked(10, a)[1], 10)}."
                   ),
                   standard=(
                       f"Licence $10 per core per year. The {win(10).model} still wins at {c(win(10), 10)} "
                       f"per core-GHz; its licence is {_usd(win(10).cores * 10)} a year, {share(10)} of "
                       f"the total. The {ranked(10, a)[1].model} is at {c(ranked(10, a)[1], 10)}."
                   ),
                   technical=(
                       f"L = 10: {win(10).model} {c(win(10), 10)}, {ranked(10, a)[1].model} "
                       f"{c(ranked(10, a)[1], 10)} per core-GHz-year; licence share {share(10)}. First "
                       f"crossover at ${first:,.2f}."
                   ),
                   expert=f"L=10: {win(10).model} {c(win(10), 10)}; share {share(10)}; crossover ${first:,.2f}.",
               ),
               ["cpu"]),
        _state(2, "most-cores-lose", 20, a,
               f"$20 a core: the {w2.cores}-core {w2.model} takes over",
               L(
                   novice=(
                       f"At $20 a core the answer changes for the first time. The chip with the most "
                       f"cores no longer wins. The {w2.cores}-core {w2.model} does, because each of its "
                       f"cores runs faster ({w2.all_core_ghz:g} GHz against {many.all_core_ghz:g}), so "
                       f"each licence it pays for buys more work. The twin works out the exact price "
                       f"where the two swap: ${first:,.2f} a core a year."
                   ),
                   plain=(
                       f"Above ${first:,.2f} a core the {many.model} stops winning. At $20 the "
                       f"{w2.cores}-core {w2.model} is cheapest, {c(w2, 20)} against {c(many, 20)} per "
                       f"core-GHz: its cores are faster ({w2.all_core_ghz:g} GHz against "
                       f"{many.all_core_ghz:g}), so each licence buys more."
                   ),
                   standard=(
                       f"Licence $20. The first crossover is at ${first:,.2f}, where the {many.model}'s "
                       f"line meets the {w2.model}'s. At $20 the {w2.model} ({w2.cores} cores, "
                       f"{w2.all_core_ghz:g} GHz) costs {c(w2, 20)} per core-GHz and the {many.model} "
                       f"{c(many, 20)}."
                   ),
                   technical=(
                       f"L = 20, past the first crossover (${first:,.2f}): {w2.model} {c(w2, 20)} vs "
                       f"{many.model} {c(many, 20)} per core-GHz-year. The slope is 1 / clock: "
                       f"{1 / w2.all_core_ghz:.3f} against {1 / many.all_core_ghz:.3f}."
                   ),
                   expert=f"L=20 > ${first:,.2f}: {w2.model} {c(w2, 20)} vs {many.model} {c(many, 20)}.",
               ),
               ["cpu"], cost=2),
        _state(3, "licence-bites", 100, a,
               f"$100 a core: the licence is {share(100)} of the {win(100).model}'s yearly cost",
               L(
                   novice=(
                       f"At $100 a core the {win(100).model} is still the best buy, but look at where "
                       f"the money goes. Its {win(100).cores} licences cost "
                       f"{_usd(win(100).cores * 100)} a year. The server itself, spread over "
                       f"{a.years} years, is {_usd(hardware(win(100), a) / a.years)} a year. So "
                       f"{share(100)} of the yearly bill is software."
                   ),
                   plain=(
                       f"At $100 a core the {win(100).model} wins at {c(win(100), 100)} per core-GHz. Its "
                       f"licences are {_usd(win(100).cores * 100)} a year against "
                       f"{_usd(hardware(win(100), a) / a.years)} a year for the server: {share(100)} of "
                       f"the cost is the licence."
                   ),
                   standard=(
                       f"Licence $100. {win(100).model} at {c(win(100), 100)} per core-GHz; licence "
                       f"{_usd(win(100).cores * 100)} a year, hardware "
                       f"{_usd(hardware(win(100), a) / a.years)} a year, so the licence is {share(100)} "
                       f"of the total. Next crossover at ${second:,.2f}."
                   ),
                   technical=(
                       f"L = 100: {win(100).model} {c(win(100), 100)} per core-GHz-year, licence share "
                       f"{share(100)}; {ranked(100, a)[1].model} second at {c(ranked(100, a)[1], 100)}. "
                       f"Second crossover ${second:,.2f}."
                   ),
                   expert=f"L=100: {win(100).model} {c(win(100), 100)}; share {share(100)}; next ${second:,.2f}.",
               ),
               ["cpu"]),
        _state(4, "f-series-wins", 300, a,
               f"$300 a core: a frequency-optimised part wins, the {w4.cores}-core {w4.model}",
               L(
                   novice=(
                       f"At $300 a core the winner changes again, to the {w4.cores}-core {w4.model}. "
                       f"The F in its name marks a chip built for speed per core: {w4.all_core_ghz:g} "
                       f"GHz with every core busy. It uses {w4.tdp_w} watts, which is more than the "
                       f"{DEFAULT_HEATSINK_LIMIT_W} watts Dell's default heat sink is labelled for, so "
                       f"this build needs a different cooler. The swap happens at ${second:,.2f} a core."
                   ),
                   plain=(
                       f"Above ${second:,.2f} a core the {w4.cores}-core {w4.model} is cheapest: "
                       f"{c(w4, 300)} per core-GHz at $300, against {c(w2, 300)} for the {w2.model}. It "
                       f"is one of five F parts on the menu, built for clock speed, and at {w4.tdp_w} W "
                       f"it is over the default heat sink's {DEFAULT_HEATSINK_LIMIT_W} W label."
                   ),
                   standard=(
                       f"Licence $300, past the second crossover (${second:,.2f}). The {w4.model} "
                       f"({w4.cores} cores, {w4.all_core_ghz:g} GHz, {w4.tdp_w} W) wins at {c(w4, 300)} "
                       f"per core-GHz; the {w2.model} is at {c(w2, 300)}. Dell labels the default heat "
                       f"sink for {DEFAULT_HEATSINK_LIMIT_W} W or less, so this part does not fit it."
                   ),
                   technical=(
                       f"L = 300 > ${second:,.2f}: {w4.model} {c(w4, 300)} vs {w2.model} {c(w2, 300)} "
                       f"per core-GHz-year. {w4.tdp_w} W against the default heat sink's "
                       f"{DEFAULT_HEATSINK_LIMIT_W} W label; {w4.tdp_w / w4.cores:g} W per core."
                   ),
                   expert=f"L=300 > ${second:,.2f}: {w4.model} {c(w4, 300)}; {w4.tdp_w} W > {DEFAULT_HEATSINK_LIMIT_W} W.",
               ),
               ["cpu", "heatsink"], cost=2),
        _state(5, "fewer-faster-cores", 1000, a,
               f"$1,000 a core: the {win(1000).model} leads the {r5.model} by {_pct_dearer(cost_per_work(r5, 1000, a), cost_per_work(win(1000), 1000, a))}",
               L(
                   novice=(
                       f"At $1,000 a core the same chip wins, and the chips chasing it are the other "
                       f"fast ones. The {r5.cores}-core {r5.model} is next. The reason is simple: when "
                       f"nearly all the money is licences, what matters is how much work each licensed "
                       f"core does, and that is its clock speed. The {many.cores}-core chip that won at "
                       f"the start now costs {c(many, 1000)} a unit against {c(win(1000), 1000)}."
                   ),
                   plain=(
                       f"At $1,000 a core the {win(1000).model} costs {c(win(1000), 1000)} per core-GHz "
                       f"and the {r5.model} {c(r5, 1000)}. The {many.model} is at {c(many, 1000)}. With "
                       f"the licence at {share(1000)} of the bill, cost per unit of work is close to the "
                       f"licence divided by the clock."
                   ),
                   standard=(
                       f"Licence $1,000. {win(1000).model} {c(win(1000), 1000)} per core-GHz, "
                       f"{r5.model} {c(r5, 1000)}, {many.model} {c(many, 1000)}. The licence is "
                       f"{share(1000)} of the winner's yearly cost, so the ranking is now close to a "
                       f"ranking by all-core clock."
                   ),
                   technical=(
                       f"L = 1,000: {win(1000).model} {c(win(1000), 1000)}, {r5.model} {c(r5, 1000)}, "
                       f"{many.model} {c(many, 1000)} per core-GHz-year; licence share {share(1000)}. "
                       f"Cost per work tends to L / clock."
                   ),
                   expert=f"L=1000: {win(1000).model} {c(win(1000), 1000)}; {r5.model} {c(r5, 1000)}; share {share(1000)}.",
               ),
               ["cpu"]),
        _state(6, SIGNATURE_PHASE, 2000, a,
               f"$2,000 a core: the licence is {share(2000)} of the yearly cost",
               L(
                   novice=(
                       f"At $2,000 a core the licence is the server. The {w4.model}'s {w4.cores} "
                       f"licences cost {_usd(w4.cores * 2000)} a year. The machine they run on, spread "
                       f"over {a.years} years, costs {_usd(hw6)} a year. Out of every hundred dollars, "
                       f"about {licence_share_pct(w4, 2000, a):.0f} go to software. Choosing a cheaper "
                       f"server would save almost nothing; choosing faster cores saves licences."
                   ),
                   plain=(
                       f"At $2,000 a core the {w4.model} pays {_usd(w4.cores * 2000)} a year in "
                       f"licences and {_usd(hw6)} a year for the hardware: {share(2000)} of "
                       f"{_usd(year6)} is the licence. The server's own price hardly moves the answer; "
                       f"the clock of each licensed core does."
                   ),
                   standard=(
                       f"Licence $2,000. The {w4.model} costs {_usd(year6)} a year, of which "
                       f"{_usd(w4.cores * 2000)} is licence and {_usd(hw6)} is hardware: the licence is "
                       f"{share(2000)}. Per core-GHz it is {c(w4, 2000)}, the {many.model} "
                       f"{c(many, 2000)}, the {few.model} {c(few, 2000)}."
                   ),
                   technical=(
                       f"L = 2,000: {w4.model} {_usd(year6)} a year = {_usd(w4.cores * 2000)} licence + "
                       f"{_usd(hw6)} hardware ({share(2000)} licence). {c(w4, 2000)} per core-GHz-year "
                       f"vs {many.model} {c(many, 2000)}, {few.model} {c(few, 2000)}."
                   ),
                   expert=f"L=2000: licence {share(2000)} of {_usd(year6)}/yr; {w4.model} {c(w4, 2000)}.",
               ),
               ["cpu"], cost=3),
        _state(7, "sixteen-cores-wait", 5000, a,
               f"$5,000 a core: the 16-core {few.model} is still {gap7} dearer than the {win(5000).model}",
               L(
                   novice=(
                       f"You might expect the chip with the fewest, fastest cores to have won by now. "
                       f"It has not. The 16-core {few.model} runs its cores at {few.all_core_ghz:g} GHz, "
                       f"only {clock_edge} faster than the {w4.model}'s {w4.all_core_ghz:g}. That small "
                       f"edge is all a licence can reward, and the {few.model} still has to carry a "
                       f"whole server on 16 cores. At $5,000 a core it is {gap7} more expensive per "
                       f"unit of work."
                   ),
                   plain=(
                       f"At $5,000 a core the {win(5000).model} still wins at {c(win(5000), 5000)} per "
                       f"core-GHz; the {r7.model} is second and the 16-core {few.model} costs "
                       f"{c(few, 5000)}, {gap7} more. Its all-core clock is only {clock_edge} above the "
                       f"{w4.model}'s, so the licence has little to reward."
                   ),
                   standard=(
                       f"Licence $5,000. {win(5000).model} {c(win(5000), 5000)} per core-GHz, "
                       f"{r7.model} {c(r7, 5000)}, {few.model} {c(few, 5000)} ({gap7} dearer). AMD's "
                       f"all-core clocks are {few.all_core_ghz:g} GHz for the {few.model} and "
                       f"{w4.all_core_ghz:g} for the {w4.model}: a {clock_edge} edge, which is the most "
                       f"this model can ever pay the 16-core part."
                   ),
                   technical=(
                       f"L = 5,000: {win(5000).model} {c(win(5000), 5000)}, {few.model} {c(few, 5000)} "
                       f"(+{gap7}). Slopes 1/{w4.all_core_ghz:g} and 1/{few.all_core_ghz:g}: the "
                       f"asymptotic advantage is {clock_edge}. Third crossover ${third:,.2f}."
                   ),
                   expert=f"L=5000: {few.model} +{gap7}; clock edge {clock_edge}; crossover ${third:,.2f}.",
               ),
               ["cpu"]),
        _state(8, "sixteen-cores-win", 15000, a,
               f"$15,000 a core: the 16-core {w8.model} wins by {gap8}, and no winner fits the default heat sink",
               L(
                   novice=(
                       f"Only above ${third:,.0f} a core a year does the 16-core {w8.model} become the "
                       f"cheapest, and at $15,000 it wins by just {gap8}. On clock speed alone it is "
                       f"hardly worth choosing. What it really sells is memory inside the chip: "
                       f"{few.l3_mb} MB of cache for 16 cores, {few.l3_mb // few.cores} MB each, where "
                       f"the {w4.model} has {w4.l3_mb // w4.cores} MB each. This twin does not model "
                       f"cache. One more thing held at every step: each winner used more than "
                       f"{DEFAULT_HEATSINK_LIMIT_W} watts, so none fits Dell's default heat sink."
                   ),
                   plain=(
                       f"The last crossover is at ${third:,.2f} a core. At $15,000 the {w8.model} costs "
                       f"{c(w8, 15000)} per core-GHz and the {w4.model} {c(w4, 15000)}: {gap8} apart. "
                       f"The {w8.model}'s case is its cache, {few.l3_mb // few.cores} MB of L3 per core "
                       f"against {w4.l3_mb // w4.cores}, which this model leaves out. Every winner on "
                       f"the axis draws {w8.tdp_w} W or more, over the default heat sink's "
                       f"{DEFAULT_HEATSINK_LIMIT_W} W."
                   ),
                   standard=(
                       f"Licence $15,000, past the third crossover (${third:,.2f}). {w8.model} "
                       f"{c(w8, 15000)} per core-GHz, {w4.model} {c(w4, 15000)}: a {gap8} win. On "
                       f"clocks alone the 16-core part is nearly a tie at any licence; its "
                       f"{few.l3_mb} MB of L3 ({few.l3_mb // few.cores} MB per core against "
                       f"{w4.l3_mb // w4.cores}) is outside this model. No winner at any step fits the "
                       f"default heat sink: they draw {w8.tdp_w} to {w4.tdp_w} W against "
                       f"{DEFAULT_HEATSINK_LIMIT_W} W."
                   ),
                   technical=(
                       f"L = 15,000 > ${third:,.2f}: {w8.model} {c(w8, 15000)} vs {w4.model} "
                       f"{c(w4, 15000)} per core-GHz-year (+{gap8}). L3 per core "
                       f"{few.l3_mb // few.cores} MB vs {w4.l3_mb // w4.cores} MB, not modelled. All "
                       f"envelope parts exceed the {DEFAULT_HEATSINK_LIMIT_W} W default heat sink."
                   ),
                   expert=(
                       f"L=15000 > ${third:,.2f}: {w8.model} by {gap8}; cache unmodelled; all winners "
                       f"> {DEFAULT_HEATSINK_LIMIT_W} W."
                   ),
               ),
               ["cpu", "heatsink", "fans"], cost=2),
    ]
    return steps


def _estimate(a: Assumptions) -> list[LicenceState]:
    """The catalog item's estimate along its own axis: cube-root clocks, $20,000 hardware."""
    many, few = CPU_BY_ID[MOST_CORES], CPU_BY_ID[FEWEST_FAST_CORES]
    steps = []
    for i, (licence, phase) in enumerate(zip(ESTIMATE_AXIS, ESTIMATE_PHASES)):
        w = best(licence, a)
        cw = cost_per_work(w, licence, a)
        cm, cf = cost_per_work(many, licence, a), cost_per_work(few, licence, a)
        price = "No licence" if licence == 0 else f"${licence:,.0f} a core"
        steps.append(_state(
            i, phase, licence, a,
            f"{price} (estimate): the {w.cores}-core {w.model} wins",
            L(
                novice=(
                    f"This version does not use AMD's clock speeds. It guesses each core's speed from "
                    f"how many watts the core gets, and it prices every server at "
                    f"${a.flat_hardware_usd:,.0f}. On those guesses, at "
                    f"{'no licence' if licence == 0 else f'${licence:,.0f} a core a year'} the cheapest "
                    f"chip per unit of work is the {w.cores}-core {w.model}, at {_usd(cw)} a unit. The "
                    f"{many.cores}-core {many.model} costs {_usd(cm)} and the 16-core {few.model} "
                    f"{_usd(cf)}. These are estimates, not Dell's or AMD's figures."
                ),
                plain=(
                    f"Estimate: per-core speed from the cube root of each core's power share, hardware "
                    f"${a.flat_hardware_usd:,.0f} for every build. At ${licence:,.0f} a core the "
                    f"{w.cores}-core {w.model} is cheapest at {_usd(cw)} a unit of work; the "
                    f"{many.model} costs {_usd(cm)} and the {few.model} {_usd(cf)}."
                ),
                standard=(
                    f"Estimate (cube-root rule, ${a.flat_hardware_usd:,.0f} hardware, {a.uncore_w:g} W "
                    f"uncore). Licence ${licence:,.0f}: {w.model} wins at {_usd(cw)} per unit of work; "
                    f"{many.model} {_usd(cm)}, {few.model} {_usd(cf)}. {w.tdp_w / w.cores:g} W per core."
                ),
                technical=(
                    f"Estimate, L = {licence:,.0f}: {w.model} {_usd(cw)} (rate "
                    f"{per_core_rate(w, a):.3f}, {w.tdp_w / w.cores:g} W per core); {many.model} "
                    f"{_usd(cm)}; {few.model} {_usd(cf)}."
                ),
                expert=f"Est. L={licence:,.0f}: {w.model} {_usd(cw)}; {many.model} {_usd(cm)}; {few.model} {_usd(cf)}.",
            ),
            ["cpu"] if fits_default_heatsink(w) else ["cpu", "heatsink"],
            cost=2 if i == 5 else 1,
        ))
    return steps


def simulate(scenario: str = STORY_ID) -> list[LicenceState]:
    """The trace for one scenario id, as pure data. An unknown id is a KeyError."""
    a, _, _ = TRACES[scenario]
    return _estimate(a) if scenario == ESTIMATE_ID else _story(a)


__all__ = [
    "CPU_BY_ID", "FEWEST_FAST_CORES", "MOST_CORES", "answer", "basis", "best", "cost_per_work", "cost_year",
    "crossovers", "energy_year", "envelope", "hardware", "licence_share_pct", "line", "lines", "listed_price",
    "menu_rows", "part_cost", "per_core_rate", "ranked", "simulate", "table", "work",
]
