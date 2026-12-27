"""Pure engine for the Dell Chromebook 14: one school day, then the cart.

``simulate(scenario)`` returns the day in 15-minute steps. The pack
discharges through the day's segments; then every laptop goes into a 30-slot
cart on one wall circuit and charges from its end-of-day level, all at once
or one bank after another. No FastAPI, no IO, no timers, no randomness; the
frontend owns the playback clock.

Two ledgers hold on every step. Through the day, watt-hours drawn plus
watt-hours left is what the pack holds at its health. In the cart, the watts
at the wall times the adapter efficiency times the charge efficiency are the
watts entering the packs.

Charging is integrated a minute at a time (``power.pack_w``) and reported as
the step's average, with the highest minute kept beside it, because Boost
lasts less than one step.
"""

from __future__ import annotations

from .models import Cart, ClassroomState, DaySegment, DaySummary, Scenario
from .narration import (
    CHARGE_LABELS, DESCRIPTIONS, FULL_LABEL, SCENARIO_NAMES, SCENARIO_SUMMARIES,
)
from .power import (
    ADAPTER_EFFICIENCY, BREAKER_A, CART_UNITS,
    CONTINUOUS_FRACTION, LONG_DAY, SCHOOL_DAY, VOLTS, WALL_TO_PACK, limit_w,
    pack_w, usable_wh,
)

SCHOOL_DAY_ID = "school-day"
YEAR_THREE = "year-three"
BOOST_ALL = "boost-whole-cart"
BOOST_BANKS = "boost-in-banks"

STEP_MINUTES = 15
STEP_H = STEP_MINUTES / 60.0
#: A pack this close to full is full (watt-hours).
FULL_EPS = 1e-6
#: No charge in this model takes longer; a guard, not a result.
MAX_CHARGE_STEPS = 200


def _segments(day) -> list[DaySegment]:
    return [DaySegment(id=i, label=label, hours=h, watts=w) for i, label, h, w in day]


def _cart(mode: str, bank_size: int | None = None) -> Cart:
    return Cart(
        units=CART_UNITS, volts=VOLTS, breaker_a=BREAKER_A,
        continuous_fraction=CONTINUOUS_FRACTION, mode=mode, bank_size=bank_size,
    )


def _scenario(id: str, health: float, cart: Cart, day) -> Scenario:
    return Scenario(
        id=id, name=SCENARIO_NAMES[id], summary=SCENARIO_SUMMARIES[id],
        health_pct=health, cart=cart, day=_segments(day),
    )


SCENARIOS: list[Scenario] = [
    _scenario(SCHOOL_DAY_ID, 100, _cart("express"), SCHOOL_DAY),
    _scenario(YEAR_THREE, 80, _cart("express"), SCHOOL_DAY),
    _scenario(BOOST_ALL, 100, _cart("boost"), LONG_DAY),
    _scenario(BOOST_BANKS, 100, _cart("boost", 15), LONG_DAY),
]
SCENARIO_IDS = tuple(s.id for s in SCENARIOS)
_BY_ID = {s.id: s for s in SCENARIOS}

_DAY_ACTIVE = {
    "browse": ["soc", "memory", "storage", "wifi", "panel", "battery"],
    "call": ["soc", "memory", "wifi", "panel", "battery"],
    "read": ["soc", "panel", "battery"],
    "sleep": ["memory", "battery"],
}
_CHARGE_PATH = ["outlet", "cart-strip", "adapter", "usbc", "charger", "battery"]
_BANK_REGIONS = ("bank-a", "bank-b")


def scenario(id: str = SCHOOL_DAY_ID) -> Scenario:
    """Raises ``KeyError`` for an unknown id."""
    return _BY_ID[id]


def _bank_regions(bank: int, banks: int) -> list[str]:
    """The map draws two banks; a cart charging all at once lights both."""
    if banks == 1:
        return list(_BANK_REGIONS)
    return [_BANK_REGIONS[min(bank, len(_BANK_REGIONS)) - 1]]


def _bank_sizes(cart: Cart) -> list[int]:
    size = cart.units if cart.bank_size is None else min(cart.bank_size, cart.units)
    sizes = [size] * (cart.units // size)
    if cart.units % size:
        sizes.append(cart.units % size)
    return sizes


def _charge_step(mode: str, wh: float, usable: float) -> tuple[float, float, float, bool]:
    """Fifteen minutes of charge on one pack, a minute at a time: (the pack's
    watt-hours afterwards, average watts in, highest minute's watts in,
    whether Boost power ran)."""
    start = wh
    peak = 0.0
    boosted = False
    for _ in range(STEP_MINUTES):
        if usable - wh <= FULL_EPS:
            break
        soc = wh / usable
        watts = pack_w(mode, soc)
        boosted = boosted or (mode == "boost" and watts > pack_w("express", soc))
        add = min(watts / 60.0, usable - wh)
        peak = max(peak, add * 60.0)
        wh += add
    return wh, (wh - start) / STEP_H, peak, boosted


def simulate(scenario_id: str = SCHOOL_DAY_ID) -> list[ClassroomState]:
    """The day and the charge for one scenario, with both ledgers run."""
    sc = scenario(scenario_id)
    cart = sc.cart
    usable = usable_wh(sc.health_pct)
    limit = limit_w(cart.volts, cart.breaker_a, cart.continuous_fraction)
    breaker = cart.volts * cart.breaker_a
    sizes = _bank_sizes(cart)
    states: list[ClassroomState] = []

    def emit(**kw) -> None:
        i = len(states)
        base = dict(
            step=i, t_h=round(i * STEP_H, 2), usable_wh=round(usable, 4),
            banks=len(sizes), cart_limit_w=round(limit, 4), breaker_w=round(breaker, 4),
            elapsed_seconds=i * STEP_MINUTES * 60, duration_seconds=STEP_MINUTES * 60,
            bank=0, units_charging=0, units_full=0, unit_pack_w=0.0, pack_in_w=0.0,
            cart_wall_w=0.0, cart_peak_w=0.0, cart_peak_amps=0.0, adapter_loss_w=0.0,
            charge_loss_w=0.0, over_limit=False, over_breaker=False, boosting=False,
            system_watts=0.0,
        )
        base.update(kw)
        states.append(ClassroomState(**base))

    # The day, unplugged. A pack that empties stays at zero.
    wh = usable
    drawn = 0.0
    for seg in sc.day:
        for _ in range(round(seg.hours / STEP_H)):
            used = min(seg.watts * STEP_H, wh)
            wh -= used
            drawn += used
            emit(
                phase=seg.id, segment=seg.label, label=seg.label,
                description=DESCRIPTIONS[seg.id], active_regions=_DAY_ACTIVE[seg.id],
                plugged=False, system_watts=round(used / STEP_H, 4),
                drawn_wh=round(drawn, 4), pack_wh=round(wh, 4),
                pack_pct=round(100.0 * wh / usable, 2),
            )

    # The cart. Every laptop arrives at the same level; a bank starts when the
    # one before it is full, and a waiting laptop holds its level.
    arrival = wh
    full_units = 0
    for bank, size in enumerate(sizes, start=1):
        level = arrival
        for _ in range(MAX_CHARGE_STEPS):
            if usable - level <= FULL_EPS:
                break
            level, avg, peak, boosted = _charge_step(cart.mode, level, usable)
            # Rounded first, so the three bands add to the wall watts exactly
            # as served: the charge loss is what is left over.
            pack_in = round(avg * size, 4)
            wall = round(avg * size / WALL_TO_PACK, 4)
            adapter_loss = round(wall * (1.0 - ADAPTER_EFFICIENCY), 4)
            charge_loss = round(wall - adapter_loss - pack_in, 4)
            peak_wall = peak * size / WALL_TO_PACK
            emit(
                phase="charge", segment="In the cart", label=CHARGE_LABELS[scenario_id],
                description=DESCRIPTIONS[scenario_id],
                active_regions=_CHARGE_PATH + _bank_regions(bank, len(sizes)),
                plugged=True, drawn_wh=round(drawn, 4), pack_wh=round(level, 4),
                pack_pct=round(100.0 * level / usable, 2),
                bank=bank, units_charging=size, units_full=full_units,
                unit_pack_w=round(avg, 4), pack_in_w=pack_in,
                cart_wall_w=wall, cart_peak_w=round(peak_wall, 4),
                cart_peak_amps=round(peak_wall / cart.volts, 3),
                adapter_loss_w=adapter_loss, charge_loss_w=charge_loss,
                over_limit=peak_wall > limit + 1e-9, over_breaker=peak_wall > breaker + 1e-9,
                boosting=boosted,
            )
        full_units += size

    emit(
        phase="full", segment="In the cart", label=FULL_LABEL, description=DESCRIPTIONS["full"],
        active_regions=["outlet", "cart-strip", *_BANK_REGIONS, "battery"],
        plugged=True, drawn_wh=round(drawn, 4), pack_wh=round(usable, 4), pack_pct=100.0,
        bank=len(sizes), units_full=full_units,
    )
    return states


def summary(scenario_id: str = SCHOOL_DAY_ID) -> DaySummary:
    """The trace's totals, read back from the trace and nothing else."""
    trace = simulate(scenario_id)
    day = [s for s in trace if not s.plugged]
    charge = [s for s in trace if s.phase == "charge"]
    peak = max(s.cart_peak_w for s in charge)
    return DaySummary(
        day_wh=day[-1].drawn_wh,
        left_wh=day[-1].pack_wh,
        left_pct=day[-1].pack_pct,
        cart_peak_w=peak,
        cart_peak_amps=max(s.cart_peak_amps for s in charge),
        cart_limit_w=trace[0].cart_limit_w,
        breaker_w=trace[0].breaker_w,
        minutes_over_limit=STEP_MINUTES * sum(1 for s in charge if s.over_limit),
        minutes_to_full=STEP_MINUTES * len(charge),
        wall_wh=round(sum(s.cart_wall_w for s in charge) * STEP_H, 3),
        stored_wh=round(sum(s.pack_in_w for s in charge) * STEP_H, 3),
    )
