"""Ranking the circular-design levers by one metric (DCI-200). Pure.

Virgin material per device-year of service::

    v = M * (1 - s) / (D * L1 + D_r * L2)

``M`` cohort mass, ``s`` recycled share of the input, ``D`` devices, ``L1``
first-life years, ``D_r`` refurbished devices, ``L2`` their second-life years.

The next cohort's recycled share is a mass balance, not a typed number. If it
takes this cohort's reclaimed mass ``R`` at a usable feedstock yield ``y`` and
buys the rest at this cohort's share ``s1``::

    s2 = (R*y + s1 * (M - R*y)) / M

Service life does not appear in ``s2``. ``y`` and ``L2`` are estimates: no
Dell or industry figure for either was found (searched 2026-12-12). A
refurbished laptop is assumed to replace a new one; if its buyer would not
have bought new, reuse earns less than the table says. Per-device mass is the
cohort average.
"""

from __future__ import annotations

from .leveling import L
from .models import LeverRow, Levers

#: Estimate, not a measured figure: the share of the reclaimed mass that
#: returns as usable feedstock. It is the value that puts the next cohort at
#: the twin's 46 % (the exact solution is 0.5427).
FEEDSTOCK_YIELD = 0.543

#: Estimate: years a refurbished laptop serves its second owner.
SECOND_LIFE_YEARS = 3.0


def virgin_per_device_year(
    mass_kg: float,
    recycled_share: float,
    devices: int,
    first_life_years: float,
    refurbished_devices: float = 0.0,
    second_life_years: float = 0.0,
) -> float:
    """Virgin kilograms per device-year of service."""
    years = devices * first_life_years + refurbished_devices * second_life_years
    return mass_kg * (1.0 - recycled_share) / years


def second_pass_share(
    reclaimed_kg: float, yield_: float, first_share: float, mass_kg: float
) -> float:
    """The next cohort's recycled share, as a fraction."""
    usable = reclaimed_kg * yield_
    return (usable + first_share * (mass_kg - usable)) / mass_kg


def yield_needed(
    reclaimed_kg: float, target_share: float, first_share: float, mass_kg: float
) -> float:
    """The feedstock yield at which the next cohort reaches ``target_share``."""
    return (target_share - first_share) * mass_kg / ((1.0 - first_share) * reclaimed_kg)


def carry_over(reclaimed_kg: float, yield_: float, mass_kg: float) -> tuple[float, float]:
    """Share of the next cohort, and of the one after, that is this cohort's
    matter, if every cohort reclaims the same fraction at the same yield."""
    one = reclaimed_kg * yield_ / mass_kg
    return one, one * one


def levers_table(
    *,
    mass_kg: float,
    devices: int,
    refurbished_devices: float,
    first_share: float,
    next_share: float,
    unrepaired_years: float,
    repaired_years: float,
    second_life_years: float,
) -> list[LeverRow]:
    """Baseline, each lever alone, repair with reuse, and all three, sorted
    from the smallest cut to the largest (the baseline first)."""
    cases = (
        ("baseline", "No repair, no reuse", False, False, False),
        ("repair", "Repair alone", True, False, False),
        ("reuse", "Reuse alone", False, True, False),
        ("recycle", "Recycled share alone", False, False, True),
        ("repair-reuse", "Repair and reuse", True, True, False),
        ("all", "All three", True, True, True),
    )
    base = virgin_per_device_year(mass_kg, first_share, devices, unrepaired_years)
    rows = []
    for case_id, label, repair, reuse, recycle in cases:
        share = next_share if recycle else first_share
        years = repaired_years if repair else unrepaired_years
        v = virgin_per_device_year(
            mass_kg,
            share,
            devices,
            years,
            refurbished_devices if reuse else 0,
            second_life_years if reuse else 0,
        )
        rows.append(
            LeverRow(
                id=case_id,
                label=label,
                recycled_percent=round(100 * share, 1),
                first_life_years=years,
                second_life_years=second_life_years if reuse else None,
                virgin_kg=round(v, 4),
                change_percent=round(100 * (v / base - 1), 1) + 0.0,
                single=sum((repair, reuse, recycle)) == 1,
            )
        )
    return [rows[0]] + sorted(rows[1:], key=lambda r: -r.change_percent)


NOTE_METRIC = L(
    standard=(
        "Each row asks how much newly mined or newly made material the cohort "
        "costs for every year one laptop is in use. A lever can cut that by "
        "using less new material per cohort or by getting more years out of it."
    ),
    novice=(
        "Virgin material means stuff that has never been used before. Each row "
        "shows how much of it is needed for one year of one laptop being used. "
        "There are two ways to bring that number down: put less new material "
        "into the laptops, or keep the same laptops in use for more years."
    ),
    expert="Virgin kg per device-year of service, M(1-s)/(D*L1 + Dr*L2).",
)

NOTE_SHARE = L(
    standard=(
        "The next cohort's recycled share comes from the mass ledger: this "
        "cohort's reclaimed kilograms, times the share of them that comes back "
        "usable, plus the recycled content bought on the market. Years of "
        "service do not enter it. The usable share is an estimate, chosen "
        "because it gives the twin's 46%. So is the length of a second life."
    ),
    novice=(
        "How much used material the next batch of laptops can have is worked "
        "out from what comes back from this batch. Some of the shredded "
        "material is too poor to use again, so only part of it counts. Nobody "
        "has published how large that part is, so the twin uses a guess that "
        "lands on its own figure of 46%. How long a repaired laptop lasts with "
        "a second owner is a guess too. Keeping laptops longer does not change "
        "this percentage."
    ),
    expert=(
        "s2 = (Ry + s1(M - Ry))/M; independent of service life. y and second-"
        "life years are estimates; y is back-solved to the trace's 46%."
    ),
)


def build(
    *,
    mass_kg: float,
    devices: int,
    reused_kg: float,
    reclaimed_kg: float,
    first_share: float,
    unrepaired_years: float,
    repaired_years: float,
    second_life_years: float,
    feedstock_yield: float,
) -> Levers:
    refurbished = reused_kg / (mass_kg / devices)
    next_share = second_pass_share(reclaimed_kg, feedstock_yield, first_share, mass_kg)
    one, two = carry_over(reclaimed_kg, feedstock_yield, mass_kg)
    rows = levers_table(
        mass_kg=mass_kg,
        devices=devices,
        refurbished_devices=refurbished,
        first_share=first_share,
        next_share=next_share,
        unrepaired_years=unrepaired_years,
        repaired_years=repaired_years,
        second_life_years=second_life_years,
    )
    singles = sorted((r for r in rows if r.single), key=lambda r: r.change_percent)
    return Levers(
        repaired_years=repaired_years,
        second_life_years=second_life_years,
        feedstock_yield=feedstock_yield,
        refurbished_devices=round(refurbished),
        next_recycled_percent=round(100 * next_share, 1),
        carry_over_next_percent=round(100 * one, 1),
        carry_over_after_percent=round(100 * two, 1),
        rows=rows,
        ranking=[r.id for r in singles],
        notes=[NOTE_METRIC, NOTE_SHARE],
    )
