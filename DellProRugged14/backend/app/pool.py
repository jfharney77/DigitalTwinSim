"""The spare pool: who charges the packs that come out (TI-023).

One shift ends with more energy delivered than the two packs held, because
charged spares walked in. This module asks where they were charged. It takes
the shift's stretches and handover rule from :mod:`app.engine`, runs several
laptops through several shifts a day, and follows every pack: seated in a
laptop, waiting for a charger bay, charging, or full on the shelf.

Pure, like the engine: no IO, no timers, no randomness. Time is computed, one
event at a time (a stretch ends, a pack reaches the handover level, a bay
finishes), never read from a clock.

What is Dell's and what is not:

* 53.5 Wh a pack, and about two hours to express charge one (owner's manual).
* The shape of the charge curve (constant power, then a taper) is an estimate.
* The loads and durations are the twin's illustrative figures, so the number
  of laptops a bay can carry is illustrative too. Both loads are inputs.
* Charging is assumed to happen indoors, inside the 0 to 50 °C the manual
  allows. No wear model: cycles are a count.

All laptops start their shifts together, a worker swaps a low pack only when a
full one is on the shelf (until then the low pack stays in), and a laptop off
shift draws nothing.
"""

from __future__ import annotations

import math
from collections import deque

from .engine import (
    _CAB,
    _SUN,
    _steps,
    BAYS,
    HANDOVER_WH,
    PACK_WH_FULL,
    run_shift,
    select_source,
)
from .leveling import L
from .models import (
    PoolFrame,
    PoolPack,
    PoolRequest,
    PoolResponse,
    PoolTracePull,
)

#: The pages behind the charging figures, read 2026-12-12. The charger's guide
#: answered 403; what is said about it comes from search excerpts.
MANUAL_14_BATTERY = "https://www.dell.com/support/manuals/en-us/dell-pro-rb14250-rugged-laptop/dell-pro-rugged_14_rb14250_om/battery?guid=guid-16cfcd18-523f-4562-9734-bd22ab9498ba&lang=en-us"
MANUALS_14 = "https://www.dell.com/support/product-details/en-us/product/dell-pro-rb14250-rugged-laptop/resources/manuals"
CHARGER_GUIDE = "https://dl.dell.com/content/manual83564028-dell-mobile-battery-charger-for-dell-pro-rugged-13-14-user-s-guide.pdf?language=en-us"

#: Owner's manual, "Express charging time (approximate): two hours".
DEFAULT_CHARGE_H = 2.0
#: Estimates: constant power to 80%, then power falling in a straight line
#: with charge to a fifth of it at 100%.
TAPER_SOC = 0.8
TAPER_END_FRACTION = 0.2

DAYS = 7
#: Search limits for the smallest number of bays and packs.
MAX_BAYS_SEARCHED = 24
MAX_EXTRA_PACKS_SEARCHED = 120

_EPS = 1e-6

_SPAN = TAPER_SOC
_TAIL = (1 - TAPER_SOC) / (1 - TAPER_END_FRACTION)
#: Full charge in units of "constant-power time for a whole pack".
_CURVE = _SPAN + _TAIL * math.log(1 / TAPER_END_FRACTION)


# --- The charge curve ----------------------------------------------------------

def seconds_to_soc(soc: float, charge_h: float) -> float:
    """Seconds from empty to ``soc`` (0..1). ``charge_h`` is empty to full."""
    unit = charge_h * 3600.0 / _CURVE
    soc = min(max(soc, 0.0), 1.0)
    if soc <= TAPER_SOC:
        return soc * unit
    left = 1 - (1 - TAPER_END_FRACTION) * (soc - TAPER_SOC) / (1 - TAPER_SOC)
    return (TAPER_SOC - _TAIL * math.log(left)) * unit


def soc_after(seconds: float, charge_h: float) -> float:
    """The inverse of :func:`seconds_to_soc`, capped at 1."""
    unit = charge_h * 3600.0 / _CURVE
    x = max(seconds, 0.0) / unit
    if x <= TAPER_SOC:
        return x
    gained = (1 - TAPER_SOC) / (1 - TAPER_END_FRACTION) * (1 - math.exp(-(x - TAPER_SOC) / _TAIL))
    return min(TAPER_SOC + gained, 1.0)


# --- The shift schedule --------------------------------------------------------

def shift_stretches(outdoor_w: float, cab_w: float, shifts_per_day: int) -> list[tuple[float, float]]:
    """One shift as (seconds, watts), from the trace's stretches.

    The traced shift is about eleven hours. Where ``shifts_per_day`` of those
    will not fit in a day, every stretch is shortened by the same factor, so
    the mix of sun and cab is unchanged.
    """
    out = []
    for s in _steps():
        load = s["load"]
        watts = (outdoor_w if load is _SUN else cab_w if load is _CAB
                 else load["compute"] + load["display"] + load["radio"])
        out.append((float(s["duration"]), float(watts)))
    total = sum(d for d, _ in out)
    scale = min(1.0, 86_400.0 / shifts_per_day / total)
    return [(d * scale, w) for d, w in out]


def default_watts() -> tuple[float, float]:
    """The trace's outdoor and in-vehicle loads."""
    return (sum(_SUN.values()), sum(_CAB.values()))


def trace_pulls() -> list[PoolTracePull]:
    """What the one-shift trace hands the pool: each pulled pack's charge."""
    states = run_shift()
    out = []
    for before, s in zip(states, states[1:]):
        for bay in BAYS:
            old = getattr(before, f"{bay}_bay_pack")
            if old is not None and getattr(s, f"{bay}_bay_pack") is None:
                wh = getattr(before, f"{bay}_bay_wh")
                out.append(PoolTracePull(
                    pack=old, at_seconds=s.elapsed_seconds, wh_left=wh,
                    soc_percent=round(100 * wh / PACK_WH_FULL, 1),
                ))
    return out


# --- The simulation ------------------------------------------------------------

class _Run:
    def __init__(self, r: PoolRequest, *, record: bool) -> None:
        self.r = r
        self.record = record
        n = r.packs
        self.wh = [PACK_WH_FULL] * n
        self.laptops = [{"left": 2 * i, "right": 2 * i + 1} for i in range(r.laptops)]
        self.source = ["left"] * r.laptops
        self.shelf: deque[int] = deque(range(2 * r.laptops, n))
        self.queue: deque[int] = deque()
        #: per bay: None or (pack, soc at start, start time, done time)
        self.bays: list[tuple[int, float, float, float] | None] = [None] * r.bays
        self.first_no_full: float | None = None
        self.first_dark: float | None = None
        self.swaps = 0
        self.sessions = 0
        self.charged = 0.0
        self.drawn = 0.0
        self.unserved = 0.0
        self.peak_out = 0
        self.frames: list[PoolFrame] = []

    def bay_wh(self, slot: tuple[int, float, float, float], t: float) -> float:
        _, soc0, start, done = slot
        if t >= done - _EPS:
            return PACK_WH_FULL
        h = self.r.charge_h
        return soc_after(seconds_to_soc(soc0, h) + (t - start), h) * PACK_WH_FULL

    def serve_bays(self, t: float) -> None:
        for i, slot in enumerate(self.bays):
            if slot is not None and t >= slot[3] - _EPS:
                pack = slot[0]
                self.charged += PACK_WH_FULL - self.wh[pack]
                self.wh[pack] = PACK_WH_FULL
                self.shelf.append(pack)
                self.bays[i] = None
        for i, slot in enumerate(self.bays):
            if slot is None and self.queue:
                pack = self.queue.popleft()
                soc = self.wh[pack] / PACK_WH_FULL
                need = seconds_to_soc(1.0, self.r.charge_h) - seconds_to_soc(soc, self.r.charge_h)
                self.bays[i] = (pack, soc, t, t + need)
                self.sessions += 1

    def select(self, i: int) -> None:
        charge = {b: self.wh[self.laptops[i][b]] for b in BAYS}
        self.source[i] = select_source(self.source[i], charge)

    def swap(self, i: int, t: float) -> None:
        """The worker at laptop ``i``: change every low pack that is not feeding."""
        for _ in BAYS:
            self.select(i)
            low = [b for b in BAYS
                   if self.wh[self.laptops[i][b]] <= HANDOVER_WH + _EPS and b != self.source[i]]
            if not low:
                return
            if not self.shelf:
                if self.first_no_full is None:
                    self.first_no_full = t
                return
            bay = min(low, key=lambda b: self.wh[self.laptops[i][b]])
            self.queue.append(self.laptops[i][bay])
            self.laptops[i][bay] = self.shelf.popleft()
            self.swaps += 1

    def frame(self, hour: int, t: float, on_shift: bool) -> None:
        packs: list[PoolPack | None] = [None] * self.r.packs

        def put(p: int, where: str, holder: int | None, wh: float) -> None:
            packs[p] = PoolPack(id=p + 1, where=where, holder=holder,
                                percent=int(100 * wh / PACK_WH_FULL + 1e-6))

        dark = []
        for i, lap in enumerate(self.laptops):
            for b in BAYS:
                put(lap[b], "laptop", i + 1, self.wh[lap[b]])
            if on_shift and all(self.wh[lap[b]] <= _EPS for b in BAYS):
                dark.append(i + 1)
        for p in self.shelf:
            put(p, "shelf", None, self.wh[p])
        for p in self.queue:
            put(p, "queue", None, self.wh[p])
        for k, slot in enumerate(self.bays):
            if slot is not None:
                put(slot[0], "bay", k + 1, self.bay_wh(slot, t))
        self.frames.append(PoolFrame(hour=hour, on_shift=on_shift, packs=packs,
                                     dark_laptops=dark))

    def run(self, days: int = DAYS) -> None:
        r = self.r
        stretches = shift_stretches(r.outdoor_w, r.cab_w, r.shifts)
        segments: list[tuple[float, float, float]] = []   # start, end, watts
        for day in range(days):
            for k in range(r.shifts):
                t = day * 86_400.0 + k * 86_400.0 / r.shifts
                for duration, watts in stretches:
                    segments.append((t, t + duration, watts))
                    t += duration
        end = days * 86_400.0
        t, seg, hour = 0.0, 0, 0
        while True:
            while seg < len(segments) and segments[seg][1] <= t + _EPS:
                seg += 1
            on = seg < len(segments) and segments[seg][0] <= t + _EPS
            watts = segments[seg][2] if on else 0.0
            self.serve_bays(t)
            if on:
                for i in range(r.laptops):
                    self.swap(i, t)
                self.serve_bays(t)
            self.peak_out = max(self.peak_out, len(self.queue)
                                + sum(1 for s in self.bays if s is not None))
            if self.record and t >= hour * 3600.0 - _EPS:
                self.frame(hour, t, on)
                hour += 1
            if t >= end - _EPS:
                break

            # The next thing that happens.
            nxt = end
            if seg < len(segments):
                nxt = min(nxt, segments[seg][1] if on else segments[seg][0])
            if self.record:
                nxt = min(nxt, hour * 3600.0)
            for slot in self.bays:
                if slot is not None:
                    nxt = min(nxt, slot[3])
            if on:
                for i, lap in enumerate(self.laptops):
                    if self.source[i] != "none":
                        have = self.wh[lap[self.source[i]]]
                        room = have - HANDOVER_WH if have > HANDOVER_WH + _EPS else have
                        if room > _EPS:
                            nxt = min(nxt, t + room / watts * 3600.0)
            dt = max(nxt - t, _EPS)

            if on:
                for i, lap in enumerate(self.laptops):
                    need = watts * dt / 3600.0
                    for _ in BAYS:
                        self.select(i)
                        if self.source[i] == "none" or need <= 1e-9:
                            break
                        p = lap[self.source[i]]
                        take = min(need, self.wh[p])
                        self.wh[p] -= take
                        if self.wh[p] < 1e-9:
                            take += self.wh[p]
                            self.wh[p] = 0.0
                        need -= take
                        self.drawn += take
                    if need > 1e-6:
                        self.unserved += need
                        if self.first_dark is None:
                            self.first_dark = t
            t += dt

    def stored(self) -> float:
        end = DAYS * 86_400.0
        total = sum(self.wh)
        for slot in self.bays:
            if slot is not None:
                total += self.bay_wh(slot, end) - self.wh[slot[0]]
        return total

    def charged_total(self) -> float:
        end = DAYS * 86_400.0
        return self.charged + sum(self.bay_wh(s, end) - self.wh[s[0]]
                                  for s in self.bays if s is not None)


def first_shortage(r: PoolRequest) -> float | None:
    """Seconds until a swap first finds no full pack, within the week."""
    run = _Run(r, record=False)
    run.run()
    return run.first_no_full


def _smallest(lo: int, hi: int, ok) -> int | None:
    """The smallest n in [lo, hi] with ok(n), given ok never goes back to False."""
    if lo > hi or not ok(hi):
        return None
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


# --- Words ----------------------------------------------------------------------

INTRO_TITLE = "Who charges the spares"

INTRO = L(
    novice=(
        "Changing a battery while the laptop runs only works if somebody has "
        "a full battery to put in. The empty ones have to be filled again, and "
        "filling takes about two hours each. This page follows every battery "
        "pack for a week: in a laptop, waiting for a charger, in the charger, "
        "or full on the shelf. Change the number of laptops, chargers and "
        "packs, then move the hour slider to watch the shelf."
    ),
    plain=(
        "A hot swap needs a charged pack, and the packs that come out have to "
        "be charged somewhere. This page runs a week of shifts and follows "
        "every pack between the laptops, the charger and the shelf. Buying "
        "more packs delays running out; only more charging prevents it."
    ),
    standard=(
        "Hot swap keeps one shift alive. Round-the-clock work is limited by "
        "how fast the chargers refill the packs that come out. The planner "
        "runs the trace's shift on several laptops for seven days and follows "
        "every pack. A charger bay here is one pack charging at a time. A "
        "larger stock of packs postpones the first empty shelf; if the bays "
        "deliver less a day than the laptops use, no stock is large enough "
        "for ever."
    ),
    technical=(
        "Event-driven pool model over seven days: the trace's load stretches "
        "and handover rule, FIFO charge queue, CC then linear-taper charge "
        "curve. Steady state needs bay throughput (Wh a day) at least equal "
        "to fleet draw; pack stock only sets the time to deplete."
    ),
    expert=(
        "Seven-day pack-pool simulation; bay Wh/day against fleet Wh/day is "
        "the constraint, stock is a buffer."
    ),
)

VERDICTS = {
    "steady": L(
        novice=(
            "All week, every worker who needed a full battery found one, and "
            "the chargers can keep up for as long as the work goes on."
        ),
        standard=(
            "No swap found an empty shelf, and the bays deliver at least as "
            "much energy a day as the laptops use."
        ),
        expert="No shortage; bay throughput covers demand.",
    ),
    "on_stock": L(
        novice=(
            "Nobody ran out this week, but only because there was a big pile "
            "of full batteries to start with. The chargers fill fewer than the "
            "laptops empty, so the pile is shrinking and will run out."
        ),
        standard=(
            "No swap found an empty shelf this week, but the bays deliver less "
            "a day than the laptops use. The week is being run on the stock "
            "of full packs, which is shrinking."
        ),
        expert="Week survives on stock; throughput below demand.",
    ),
    "short": L(
        novice=(
            "At some point a worker came to change a battery and there was no "
            "full one on the shelf. The low battery stays in until a charger "
            "finishes one. If that takes too long, the laptop goes dark."
        ),
        standard=(
            "A swap found no full pack on the shelf. The low pack stays in "
            "until a bay finishes one, and a laptop whose two packs both "
            "empty first goes dark."
        ),
        expert="Shelf empties; low packs stay seated pending a bay.",
    ),
}

ASSUMPTIONS = [
    L(
        standard=(
            "About two hours to express charge a 53.5 Wh pack is Dell's "
            "figure, from the Rugged 14 owner's manual."
        ),
        novice=(
            "Dell's owner's manual says a battery pack takes about two hours "
            "to fill with its fast charging."
        ),
        expert="~2 h ExpressCharge, 53.5 Wh (Dell manual).",
    ),
    L(
        standard=(
            "Dell sells a two-slot Mobile Battery Charger for this laptop. "
            "Search results quoting its user's guide say the two slots charge "
            "one after the other; the guide itself could not be opened. Count "
            "one such charger as one bay."
        ),
        novice=(
            "Dell sells a charger with room for two batteries. It appears to "
            "fill them one after the other, going by search results; Dell's "
            "guide could not be opened to check. So count it as one bay."
        ),
        expert="Dell 2-slot charger: sequential per search excerpt (guide not opened); count as 1 bay.",
    ),
    L(
        standard=(
            "The charge curve is an estimate: constant power to 80%, then "
            "tapering to a fifth of it at full."
        ),
        novice=(
            "A battery fills quickly at first and slowly near the top. The "
            "exact shape used here is our estimate."
        ),
        expert="CC to 80%, linear taper to 0.2 P (estimate).",
    ),
    L(
        standard=(
            "The watts and the shift are the twin's illustrative figures, so "
            "the laptops one bay can carry are illustrative too. Set your own "
            "watts."
        ),
        novice=(
            "How much power the laptop uses here is made up to be realistic, "
            "not measured. You can change it."
        ),
        expert="Loads illustrative; editable.",
    ),
    L(
        standard=(
            "Three of the traced eleven-hour shifts do not fit in a day, so "
            "with three shifts each is shortened to eight hours with the same "
            "mix of sun and cab."
        ),
        novice=(
            "Three working days of eleven hours cannot fit into one day, so "
            "with three shifts each one is eight hours long."
        ),
        expert="3 shifts: stretches scaled to 8 h.",
    ),
    L(
        standard=(
            "Charging is assumed to happen indoors: the manual allows it from "
            "0 to 50 °C only. Cycles are a count; nothing here models wear."
        ),
        novice=(
            "The charger is assumed to be indoors, because a pack will not "
            "charge below freezing or in great heat. Wear is not modelled."
        ),
        expert="Indoor charging (0 to 50 °C); no aging model.",
    ),
]


# --- The answer -----------------------------------------------------------------

def pool(r: PoolRequest) -> PoolResponse:
    """A week of the pool, with the bounds and the smallest workable numbers."""
    run = _Run(r, record=True)
    run.run()

    shift = shift_stretches(r.outdoor_w, r.cab_w, r.shifts)
    shift_wh = sum(d * w for d, w in shift) / 3600.0
    daily_wh = shift_wh * r.shifts * r.laptops
    # What one bay delivers on packs that come back at the handover level.
    usable = PACK_WH_FULL - HANDOVER_WH
    hours = (seconds_to_soc(1.0, r.charge_h)
             - seconds_to_soc(HANDOVER_WH / PACK_WH_FULL, r.charge_h)) / 3600.0
    bay_wh = usable / hours * 24.0
    bound = daily_wh / bay_wh
    bays_needed = max(1, math.ceil(bound - 1e-9))

    def holds(**change) -> bool:
        return first_shortage(r.model_copy(update=change)) is None

    min_bays = _smallest(bays_needed, MAX_BAYS_SEARCHED, lambda b: holds(bays=b))
    min_packs = None
    if r.bays >= bound:
        min_packs = _smallest(2 * r.laptops, 2 * r.laptops + MAX_EXTRA_PACKS_SEARCHED,
                              lambda p: holds(packs=p))

    outcome = ("short" if run.first_no_full is not None
               else "on_stock" if r.bays < bound else "steady")
    stored_start = PACK_WH_FULL * r.packs
    charged = run.charged_total()
    return PoolResponse(
        inputs=r,
        intro_title=INTRO_TITLE,
        intro=INTRO,
        outcome=outcome,
        verdict=VERDICTS[outcome],
        assumptions=list(ASSUMPTIONS),
        days=DAYS,
        shift_hours=round(sum(d for d, _ in shift) / 3600.0, 3),
        shift_wh=round(shift_wh, 2),
        daily_wh=round(daily_wh, 2),
        full_packs_per_day=round(daily_wh / PACK_WH_FULL, 2),
        bay_wh_per_day=round(bay_wh, 2),
        laptops_per_bay=round(bay_wh / (shift_wh * r.shifts), 2),
        bay_bound=round(bound, 2),
        bays_needed_at_least=bays_needed,
        min_bays=min_bays,
        min_packs=min_packs,
        first_no_full_seconds=None if run.first_no_full is None else round(run.first_no_full),
        first_dark_seconds=None if run.first_dark is None else round(run.first_dark),
        swaps=run.swaps,
        charge_sessions=run.sessions,
        peak_packs_charging_or_waiting=run.peak_out,
        cycles_per_pack_per_year=round(charged / PACK_WH_FULL / r.packs / DAYS * 365, 1),
        stored_start_wh=round(stored_start, 3),
        stored_end_wh=round(run.stored(), 3),
        charged_wh=round(charged, 3),
        drawn_wh=round(run.drawn, 3),
        unserved_wh=round(run.unserved, 3),
        trace_pulls=trace_pulls(),
        frames=run.frames,
    )
