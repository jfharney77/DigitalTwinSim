"""Three buyers of an R7715, as data. Representative, not Dell customer
accounts; each licence price is illustrative, not a vendor's list price, and
every outcome is read from the engine."""

from __future__ import annotations

from .engine import CPU_BY_ID, best, cost_per_work, cost_year, hardware, licence_share_pct
from .leveling import L
from .menu import DEFAULT_HEATSINK_LIMIT_W, fits_default_heatsink
from .models import Assumptions, Stat, UseCase, UseCaseItem

A = Assumptions()

#: use case id -> the illustrative licence it pays, in dollars per core per year
LICENCES: dict[str, float] = {
    "open-source-farm": 0.0,
    "per-core-subscription": 100.0,
    "per-core-database": 2000.0,
}


def _outcomes(case_id: str) -> list[Stat]:
    licence = LICENCES[case_id]
    w = best(licence, A)
    return [
        Stat(label="Licence (illustrative)", value=f"${licence:,.0f} per core per year"),
        Stat(label="Cheapest per unit of work", value=f"{w.model}: {w.cores} cores, {w.tdp_w} W"),
        Stat(label="Cost per core-GHz a year (the twin's model)", value=f"${cost_per_work(w, licence, A):,.2f}"),
        Stat(label="Yearly cost", value=(
            f"${cost_year(w, licence, A):,.0f}: ${hardware(w, A) / A.years:,.0f} hardware, "
            f"${w.cores * licence:,.0f} licences ({licence_share_pct(w, licence, A):g}%)"
        )),
        Stat(label="Default heat sink", value=(
            "fits" if fits_default_heatsink(w) else f"does not fit: {w.tdp_w} W against {DEFAULT_HEATSINK_LIMIT_W} W"
        )),
    ]


def _cpu_item(case_id: str, why: str) -> UseCaseItem:
    return UseCaseItem(category_id="processor", option_id=best(LICENCES[case_id], A).id, qty=1, rationale=why)


_MANY = CPU_BY_ID["9845"]

USE_CASES: list[UseCase] = [
    UseCase(
        id="open-source-farm",
        title="A web and container farm on open-source software",
        summary=L(
            novice="Nothing is charged per core, so the chip with the most cores does the most work for the money.",
            plain="No per-core licence: the 160-core 9845 is the cheapest per unit of work.",
            standard=f"Licence $0: the {_MANY.model} ({_MANY.cores} cores) at ${cost_per_work(_MANY, 0, A):,.2f} per core-GHz a year.",
            technical=f"L = 0: {_MANY.model}, ${cost_per_work(_MANY, 0, A):,.2f} per core-GHz-year.",
            expert="L=0: 9845.",
        ),
        narrative=[
            L(
                novice="A company runs its own web services on free software. The only bill is the servers.",
                standard="A container platform on an open-source stack with no per-core fee.",
                expert="OSS container hosts.",
            ),
            L(
                novice="With nothing to pay per core, every extra core is nearly free work, so the biggest chip wins.",
                standard="With L = 0 only the hardware divides by the work, and the most cores per box wins.",
                expert="Intercept only.",
            ),
        ],
        config=[
            _cpu_item("open-source-farm", "The most cores in one socket."),
            UseCaseItem(category_id="cooling", option_id="liquid", qty=1, rationale="390 W is over the default heat sink's 240 W; liquid is the page's other option."),
            UseCaseItem(category_id="memory", option_id="dimm-64", qty=24, rationale="Memory is the buyer's choice; the cost model holds it constant."),
        ],
        outcomes=_outcomes("open-source-farm"),
        licence_per_core_year=LICENCES["open-source-farm"],
    ),
    UseCase(
        id="per-core-subscription",
        title="A platform sold as a per-core subscription",
        summary=L(
            novice="A modest yearly fee for each core is enough to move the best buy from 160 cores to 96.",
            plain="At an illustrative $100 a core a year the 96-core 9655P is cheapest, and the licence is most of its cost.",
            standard=f"Licence $100 (illustrative): {best(100, A).model}, licence {licence_share_pct(best(100, A), 100, A):g}% of the yearly cost.",
            technical=f"L = 100: {best(100, A).model}, share {licence_share_pct(best(100, A), 100, A):g}%.",
            expert="L=100: 9655P.",
        ),
        narrative=[
            L(
                novice="An IT team runs a software platform that is billed by the core each year.",
                standard="A virtualisation or platform subscription billed per core per year.",
                expert="Per-core subscription.",
            ),
            L(
                novice="The chip with the most cores now pays for the most licences, and each of its cores is slower. A chip with fewer, quicker cores gets more out of each licence.",
                standard="Each licence buys one core's clock, so parts with a higher all-core clock rise as the licence does.",
                expert="Slope = 1 / clock.",
            ),
        ],
        config=[
            _cpu_item("per-core-subscription", "Cheapest per unit of work at this licence."),
            UseCaseItem(category_id="cooling", option_id="liquid", qty=1, rationale="400 W is over the default heat sink's 240 W."),
            UseCaseItem(category_id="memory", option_id="dimm-64", qty=24, rationale="Held constant in the comparison."),
        ],
        outcomes=_outcomes("per-core-subscription"),
        licence_per_core_year=LICENCES["per-core-subscription"],
    ),
    UseCase(
        id="per-core-database",
        title="A database licensed per core",
        summary=L(
            novice="When each core costs thousands a year in licences, the licence is nearly the whole bill and a fast 64-core chip wins.",
            plain="At an illustrative $2,000 a core a year the 64-core 9575F wins and the licence is almost all of the cost.",
            standard=f"Licence $2,000 (illustrative): {best(2000, A).model}, licence {licence_share_pct(best(2000, A), 2000, A):g}% of the yearly cost.",
            technical=f"L = 2,000: {best(2000, A).model}, share {licence_share_pct(best(2000, A), 2000, A):g}%.",
            expert="L=2000: 9575F.",
        ),
        narrative=[
            L(
                novice="A business runs a commercial database whose maker charges for every core the server has.",
                standard="A commercial database licensed per core.",
                expert="Per-core DB.",
            ),
            L(
                novice="The server's price almost stops mattering. What matters is how much each licensed core can do.",
                standard="The hardware is a few percent of the yearly cost; the ranking is close to a ranking by clock.",
                expert="Licence dominates.",
            ),
            L(
                novice="Real licences also have minimums and discounts, and real databases care about cache and memory, which this twin leaves out.",
                standard="Licence minimums, core factors, cache and memory bandwidth are outside the model; benchmark before buying.",
                expert="Not modelled: minimums, core factors, cache.",
            ),
        ],
        config=[
            _cpu_item("per-core-database", "Cheapest per unit of work at this licence."),
            UseCaseItem(category_id="cooling", option_id="liquid", qty=1, rationale="400 W is over the default heat sink's 240 W."),
            UseCaseItem(category_id="memory", option_id="dimm-128", qty=24, rationale="Databases want memory; held constant in the comparison."),
        ],
        outcomes=_outcomes("per-core-database"),
        licence_per_core_year=LICENCES["per-core-database"],
    ),
]
