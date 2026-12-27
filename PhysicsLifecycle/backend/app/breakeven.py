"""Keep or replace: the carbon break-even for swapping a working laptop
for a more efficient one (DCI-055). Derivation and limits: ``MODEL.md``.

Pure arithmetic on plain numbers. No imports from the app, no I/O, no
clock, no randomness; the engine assembles the inputs from the config and
the constants table and puts the answers in the summary.

Symbols, as in ``MODEL.md``:

* ``E``  embodied carbon of one new device, kgCO2e
* ``u``  use-phase carbon of the device in service, kgCO2e per year
* ``L``  years the new device is kept
* ``s``  fraction less energy the new device uses, 0 to 1
"""

from __future__ import annotations


def use_carbon_per_year(annual_kwh: float, grid_kg_kwh: float) -> float:
    """u = annual electricity x grid intensity, kgCO2e per year."""
    return annual_kwh * grid_kg_kwh


def breakeven_saving(
    embodied_kg: float,
    use_kg_per_year: float,
    life_years: float,
    displaced_kg: float = 0.0,
) -> float:
    """s* = (E - E_displaced) / (u * L).

    Replacing now costs E and saves s*u*L over the new device's L years,
    so it breaks even at s* = E / (u*L). A value of 1 or more means no
    replacement can pay back: even a device that drew nothing would save
    only u*L. ``displaced_kg`` is manufacture avoided elsewhere because the
    old device went on to a second owner; it cannot exceed E.
    """
    if use_kg_per_year <= 0 or life_years <= 0:
        raise ValueError("use carbon and life must be positive")
    if not 0.0 <= displaced_kg <= embodied_kg:
        raise ValueError("displaced carbon must lie between 0 and E")
    return (embodied_kg - displaced_kg) / (use_kg_per_year * life_years)


def refresh_schedule(interval_years: int, horizon_years: int) -> list[tuple[int, int]]:
    """The devices a replace-every-T policy buys over H years, as
    (year bought, years in service). The last one is cut at the horizon,
    so the service years always sum to H."""
    if interval_years < 1 or horizon_years < 1:
        raise ValueError("interval and horizon must be whole years, at least 1")
    out: list[tuple[int, int]] = []
    start = 0
    while start < horizon_years:
        out.append((start, min(interval_years, horizon_years - start)))
        start += interval_years
    return out


def refresh_carbon(
    embodied_kg: float,
    use_kg_per_year: float,
    gamma: float,
    interval_years: int,
    horizon_years: int,
) -> float:
    """C(T) = sum over purchases of E + u0 * (1 - gamma)^(year bought) *
    (years in service). A device bought in year y uses (1 - gamma)^y of
    what one bought today uses, for as long as it is kept."""
    if not 0.0 <= gamma < 1.0:
        raise ValueError("gamma must be in [0, 1)")
    return sum(
        embodied_kg + use_kg_per_year * (1.0 - gamma) ** bought * years
        for bought, years in refresh_schedule(interval_years, horizon_years)
    )


def refresh_curve(
    embodied_kg: float,
    use_kg_per_year: float,
    gamma: float,
    horizon_years: int,
) -> list[tuple[int, float, int]]:
    """C(T) for T = 1..H whole years, as (T, kgCO2e, devices bought)."""
    return [
        (
            t,
            refresh_carbon(embodied_kg, use_kg_per_year, gamma, t, horizon_years),
            len(refresh_schedule(t, horizon_years)),
        )
        for t in range(1, horizon_years + 1)
    ]


def best_refresh(
    embodied_kg: float,
    use_kg_per_year: float,
    gamma: float,
    horizon_years: int,
) -> tuple[int, list[tuple[int, float, int]]]:
    """The interval with the least carbon, and the whole curve. A tie goes
    to the longer interval, which buys fewer devices."""
    curve = refresh_curve(embodied_kg, use_kg_per_year, gamma, horizon_years)
    best = min(curve, key=lambda p: (round(p[1], 9), -p[0]))
    return best[0], curve
