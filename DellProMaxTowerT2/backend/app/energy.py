"""What spare supply headroom costs over a year (TI-017). Pure.

The arithmetic is ``engine.annual_kwh`` and ``engine.upgrade_room``; this
module assembles the response and holds its prose. Nothing here touches the
power trace.
"""

from __future__ import annotations

from .engine import (
    CPUS,
    GPUS,
    PSUS,
    annual_kwh,
    efficiency,
    efficiency_high,
    fit,
    peak_dc,
    simulate,
    upgrade_room,
    wall_watts,
)
from .leveling import L
from .models import CurvePoint, EnergyCard, EnergyOption, EnergyResponse, EnergyRow, IdleGap

# A build that leaves one supply out and fits the next three, so the panel
# opens on a comparison.
DEFAULT_CPU = "ultra9-285"
DEFAULT_GPU = "rtx-pro-4000"

# The DC load of the trace's idle step, used for every build. Illustrative.
IDLE_DC_W = next(s.dc_watts for s in simulate() if s.phase == "idle")

_CURVE_FRACTIONS = (0.03, 0.05, 0.075, 0.10, 0.15, 0.20, 0.35, 0.50, 0.75, 1.00)


def _curve(rating_w: int) -> list[CurvePoint]:
    return [
        CurvePoint(
            dc_watts=round(x * rating_w, 1),
            efficiency_percent=round(efficiency(x) * 100, 2),
            efficiency_high_percent=round(efficiency_high(x) * 100, 2),
            certified=x >= 0.20,
        )
        for x in _CURVE_FRACTIONS
    ]


def _round(value: float | None, places: int = 2) -> float | None:
    return None if value is None else round(value, places)


def _minus(a: float | None, b: float | None) -> float | None:
    return None if a is None or b is None else round(a - b, 2)


def energy_response(
    cpu_id: str, gpu_id: str, idle_hours: float, load_hours: float, days: int
) -> EnergyResponse:
    load_dc = peak_dc(CPUS[cpu_id].turbo_w, GPUS[gpu_id].board_w)
    psus = sorted(PSUS.values(), key=lambda p: p.rating_w)
    reference = next((p.id for p in psus if fit(p.id, cpu_id, gpu_id).fits), None)

    def figures(psu_id: str) -> tuple[float | None, float | None, float | None]:
        if not fit(psu_id, cpu_id, gpu_id).fits:
            return None, None, None
        return (
            wall_watts(psu_id, IDLE_DC_W),
            wall_watts(psu_id, load_dc),
            annual_kwh(psu_id, IDLE_DC_W, load_dc, idle_hours, load_hours, days),
        )

    base = figures(reference) if reference else (None, None, None)
    rows = []
    for psu in psus:
        row_fit = fit(psu.id, cpu_id, gpu_id)
        idle, load, kwh = figures(psu.id)
        room = upgrade_room(psu.id, cpu_id)
        rows.append(EnergyRow(
            psu_id=psu.id, psu_name=psu.name, psu_rating_watts=psu.rating_w,
            fits=row_fit.fits, over_budget_watts=row_fit.over_budget_watts,
            reference=psu.id == reference,
            idle_load_percent=round(100 * IDLE_DC_W / psu.rating_w, 1),
            idle_wall_watts=_round(idle), load_wall_watts=_round(load),
            annual_kwh=_round(kwh),
            idle_diff_watts=_minus(idle, base[0]),
            load_diff_watts=_minus(load, base[1]),
            annual_diff_kwh=_minus(kwh, base[2]),
            largest_card=None if room is None else EnergyCard(
                id=room.id, name=room.name, board_watts=room.board_w),
            curve=_curve(psu.rating_w),
        ))

    gap = None
    large = psus[-1].id
    if reference and reference != large and fit(large, cpu_id, gpu_id).fits:
        watts = wall_watts(large, IDLE_DC_W) - wall_watts(reference, IDLE_DC_W)
        other = (wall_watts(large, IDLE_DC_W, high=True)
                 - wall_watts(reference, IDLE_DC_W, high=True))
        gap = IdleGap(
            small_psu_id=reference, large_psu_id=large,
            watts=round(watts, 1),
            low_watts=round(min(watts, other), 1),
            high_watts=round(max(watts, other), 1),
            idle_hours_kwh=round(watts * idle_hours * days / 1000, 1),
            all_year_kwh=round(watts * 8760 / 1000, 1),
        )

    return EnergyResponse(
        cpu_id=cpu_id, gpu_id=gpu_id,
        idle_dc_watts=IDLE_DC_W, load_dc_watts=load_dc,
        idle_hours=idle_hours, load_hours=load_hours, days=days,
        cpus=[EnergyOption(id=c.id, name=c.name, watts=c.turbo_w) for c in CPUS.values()],
        gpus=[EnergyOption(id=g.id, name=g.name, watts=g.board_w) for g in GPUS.values()],
        rows=rows,
        idle_gap=gap,
        title=L(
            standard="What spare headroom costs",
            novice="What a bigger power supply costs you",
            expert="Cost of headroom",
        ),
        intro=L(
            standard="A bigger supply leaves room for a bigger card later. The price in electricity is paid "
            "mostly at idle, where a large supply sits far down its curve. Expect a few watts to about a "
            "dozen, and very little either way under load.",
            novice="Buying a bigger power supply than you need today leaves room for a stronger graphics card "
            "later. It also wastes a little more electricity, mostly while the computer is switched on and "
            "doing nothing, because a large supply is clumsy at tiny loads. The amount is small: somewhere "
            "from a few watts to about a dozen, about as much as a small LED bulb. While the computer works "
            "hard the two supplies are nearly the same.",
            expert="Headroom is paid for at idle, a few watts to about a dozen; under load the difference is "
            "small and can change sign.",
        ),
        notes=L(
            standard="80 PLUS Platinum certifies nothing below 20% load, so that part of each curve is dashed. "
            "The dashed line is this twin's estimate. The shading above it follows one published test "
            "report for a Dell 500 W Platinum unit, which may not be a unit this tower ships. The idle load "
            "and the hours are illustrative. The largest card is a power sum only: connectors, card length "
            "and cooling are not checked, and Dell does not say whether a supply can be changed later.",
            novice="Part of each line is dashed. There the official efficiency programme makes no promise, so "
            "the figure is an estimate. The shading shows how much better it could be, going by the published "
            "test of one Dell 500 W supply, which may not be the one in this computer. The idle power and the "
            "hours in a day are made-up typical values you can change. 'Largest card later' only adds up "
            "watts: it does not check that the plugs exist or that the card fits in the case, and Dell does "
            "not say whether the supply can be swapped.",
            expert="Below 20% load: estimate (dashed) to one H500ES240-00 test report (shaded). Idle DC and "
            "duty cycle illustrative. Largest card is a power sum; connectors, length, cooling and PSU "
            "retrofit unchecked.",
        ),
    )
