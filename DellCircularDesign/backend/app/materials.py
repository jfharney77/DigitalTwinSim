"""The cohort's 10,000 kg split by material (TI-047). Pure.

The trace accounts in total kilograms. This table splits the same mass by
material, so that each one closes on its own:
``reused + reclaimed + lost == input``, in whole grams, and the three columns
still add up to the trace's 6,200 / 3,350 / 450 kg.

Reused units are refurbished whole, so every material keeps the cohort's reused
share. Only the rest (the reclaimed stream) has a yield applied to it.

What is sourced and what is not. Buchert et al., "Recycling critical raw
materials from waste electronic equipment", Oeko-Institut, 24 February 2012
(opened 2026-12-12) gives 65 g of cobalt per notebook battery pack and 100 mg
of gold per notebook, and for Germany's practice then: 80 % of batteries
removed and 96 % of their cobalt recovered in final treatment; about 70 % of
gold lost in pre-treatment even with the motherboard taken out by hand, and
5 % of the rest in final treatment. Those are 2010-era notebooks; many newer
cells carry less cobalt. Every other mass and yield here is an estimate.
The ``other`` row is the balance: its mass is what is left of the cohort, and
its yield is whatever makes the reclaimed column match the trace's 3,350 kg.
"""

from __future__ import annotations

from .engine import COHORT_DEVICES, COHORT_MASS_KG, LOST_KG, RECLAIMED_KG, REUSED_KG
from .leveling import L
from .models import MaterialLedger, MaterialRow

SOURCE_URL = "https://www.oeko.de/oekodoc/1375/2012-010-en.pdf"
SOURCE_LABEL = (
    "Oeko-Institut (2012): Recycling critical raw materials from waste "
    "electronic equipment"
)
ESTIMATE = "estimate"

#: The grouping the second headline rate is taken over. It is this panel's
#: choice (gold is a precious metal, not on every critical-materials list).
CRITICAL = ("cobalt", "lithium", "gold")

#: id, label, input grams per cohort (None = the balance), yield from the
#: reclaimed stream in thousandths (None = the balance), mass basis, yield basis.
TABLE: tuple[tuple[str, str, int | None, int | None, str, str], ...] = (
    ("aluminium", "Aluminium", 2_500_000, 950, ESTIMATE, ESTIMATE),
    ("steel", "Steel", 1_000_000, 980, ESTIMATE, ESTIMATE),
    ("copper", "Copper", 750_000, 900, ESTIMATE, ESTIMATE),
    ("plastics", "Plastics", 2_200_000, 850, ESTIMATE, ESTIMATE),
    ("glass", "Glass", 750_000, 850, ESTIMATE, ESTIMATE),
    ("cobalt", "Cobalt (battery cells)", 65 * COHORT_DEVICES, 768, SOURCE_URL, SOURCE_URL),
    ("lithium", "Lithium (battery cells)", 40_000, 500, ESTIMATE, ESTIMATE),
    ("gold", "Gold", COHORT_DEVICES // 10, 285, SOURCE_URL, SOURCE_URL),
    ("other", "Everything else (the balance)", None, None, ESTIMATE, ESTIMATE),
)

_COHORT_G = COHORT_MASS_KG * 1000
_REUSED_G = REUSED_KG * 1000
_RECLAIMED_G = RECLAIMED_KG * 1000


def _split(input_g: int) -> tuple[int, int]:
    """(reused, reclaimed-stream) grams of one material."""
    reused, remainder = divmod(input_g * REUSED_KG, COHORT_MASS_KG)
    assert remainder == 0, "a material's reused share is not a whole gram"
    return reused, input_g - reused


def _balance() -> tuple[int, int]:
    """Input grams of ``other`` and what it must give back for the columns to
    match the trace."""
    named_in = sum(g for _, _, g, _, _, _ in TABLE if g is not None)
    named_back = sum(
        _split(g)[1] * y // 1000 for _, _, g, y, _, _ in TABLE if g is not None
    )
    return _COHORT_G - named_in, _RECLAIMED_G - named_back


def rows(yields: dict[str, int] | None = None) -> list[MaterialRow]:
    """One row per material. ``yields`` overrides a named material's yield
    (thousandths) to ask what-if; the other rows do not move."""
    other_g, other_back = _balance()
    out = []
    for mat_id, label, input_g, permille, mass_basis, yield_basis in TABLE:
        input_g = other_g if input_g is None else input_g
        reused, stream = _split(input_g)
        if permille is None:
            reclaimed = other_back
        else:
            reclaimed = stream * (yields or {}).get(mat_id, permille) // 1000
        out.append(
            MaterialRow(
                id=mat_id,
                label=label,
                input_grams=input_g,
                reused_grams=reused,
                reclaimed_grams=reclaimed,
                lost_grams=stream - reclaimed,
                yield_percent=round(100 * reclaimed / stream, 1),
                recovery_percent=round(100 * (reused + reclaimed) / input_g, 1),
                critical=mat_id in CRITICAL,
                mass_basis=mass_basis,
                yield_basis=yield_basis,
            )
        )
    return out


def mass_rate(table: list[MaterialRow]) -> float:
    """Recovered share of the cohort by mass, in percent, unrounded."""
    return 100 * sum(r.reused_grams + r.reclaimed_grams for r in table) / _COHORT_G


# At import, as the engine checks its three destinations.
_DEFAULT = rows()
assert sum(r.input_grams for r in _DEFAULT) == _COHORT_G
assert sum(r.reused_grams for r in _DEFAULT) == _REUSED_G
assert sum(r.reclaimed_grams for r in _DEFAULT) == _RECLAIMED_G
assert sum(r.lost_grams for r in _DEFAULT) == LOST_KG * 1000
assert all(0 <= r.lost_grams and 0 <= r.reclaimed_grams for r in _DEFAULT)


NOTE_TWO_RATES = L(
    standard=(
        "The ledger's 95.5% is a rate by mass, so the heavy materials decide "
        "it. Read material by material, gold comes back at 72.8%. If none of "
        "the cobalt in the shredded laptops came back, the rate by mass would "
        "still read 94.6%."
    ),
    novice=(
        "The ledger says 95.5% of the weight comes back. Heavy things such as "
        "aluminium and plastic make up most of the weight, so they set that "
        "number. Look at one material at a time and the picture changes: only "
        "72.8% of the gold comes back. Cobalt, a metal inside the battery, is "
        "so small a share of the weight that losing all of it from the "
        "shredded laptops would only move the total to 94.6%."
    ),
    plain=(
        "95.5% is the share of the weight that comes back, and the heavy "
        "materials set it. One material at a time, gold comes back at only "
        "72.8%. Losing every bit of cobalt from the shredded laptops would "
        "still leave the total at 94.6%, because cobalt weighs so little."
    ),
    technical=(
        "95.5% is mass-weighted and dominated by bulk fractions; per element, "
        "gold recovers 72.8%. Zero cobalt yield in the reclaimed stream moves "
        "the mass rate only to 94.6%."
    ),
    expert=(
        "Mass rate 95.5% is bulk-dominated. Au 72.8%; at zero Co yield the "
        "mass rate is still 94.6%."
    ),
)

NOTE_REUSE = L(
    standard=(
        "No material falls below 62%, because 62% of the cohort is refurbished "
        "and keeps everything it was built with. Yields apply only to the "
        "other 38%."
    ),
    novice=(
        "No material can show less than 62% here. That is because 62% of the "
        "laptops are repaired and sold on as whole machines, so all of their "
        "materials stay inside them. Only the other 38% are broken down, and "
        "only there can a material be lost."
    ),
    plain=(
        "Every material stays at 62% or more, because 62% of the laptops are "
        "refurbished whole. Only the other 38% are broken down, and losses "
        "happen there."
    ),
    technical=(
        "62% of the mass is refurbished intact, which floors every material's "
        "rate; yields act on the remaining 38%."
    ),
    expert="Reuse floors every rate at 62%; yields act on the other 38%.",
)

NOTE_BASIS = L(
    standard=(
        "Only the cobalt and gold rows rest on a published study: notebooks "
        "and German recycling practice of about 2010, and many newer battery "
        "cells carry less cobalt. Every other mass and yield is an estimate, "
        "chosen so the columns add up to the ledger. Lithium's 50% is a guess "
        "with nothing behind it; at zero, lithium would be the lowest at 62%."
    ),
    novice=(
        "Be careful with this table. Only the cobalt and gold numbers come "
        "from a published study, and it looked at laptops and recycling from "
        "around 2010. Newer batteries often contain less cobalt. All the other "
        "numbers are sensible guesses, chosen so that the columns add up to "
        "the same totals as the ledger above. The figure for lithium, another "
        "battery metal, is a pure guess: if none came back, it would be the "
        "worst row, at 62%."
    ),
    plain=(
        "Only cobalt and gold come from a published study, of laptops and "
        "recycling from about 2010; newer batteries often use less cobalt. "
        "The other figures are estimates that add up to the ledger. Lithium's "
        "50% is a guess: at zero it would be the lowest row, at 62%."
    ),
    technical=(
        "Co and Au: Oeko-Institut 2012, circa-2010 notebooks and German "
        "practice. All other masses and yields are estimates closed to the "
        "ledger. Li yield (50%) is unsupported; at zero Li floors at 62%."
    ),
    expert=(
        "Co/Au: Oeko 2012 (c. 2010 stock). Rest estimated, closed to ledger. "
        "Li 50% unsupported; 62% at zero."
    ),
)


def build() -> MaterialLedger:
    table = rows()
    lowest = min((r for r in table if r.critical), key=lambda r: r.recovery_percent)
    return MaterialLedger(
        cohort_grams=_COHORT_G,
        reused_grams=_REUSED_G,
        reclaimed_grams=_RECLAIMED_G,
        lost_grams=LOST_KG * 1000,
        mass_rate_percent=round(mass_rate(table), 1),
        lowest_critical_id=lowest.id,
        lowest_critical_percent=lowest.recovery_percent,
        rows=table,
        notes=[NOTE_TWO_RATES, NOTE_REUSE, NOTE_BASIS],
        source_label=SOURCE_LABEL,
        source_url=SOURCE_URL,
    )
