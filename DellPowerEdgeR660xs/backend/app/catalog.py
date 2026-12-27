"""The PowerEdge R660xs as a menu, asked one question: which class does each
choice allow, and what is that class worth at the site?

Every entry is generated from ``rules.py``, so a verdict quoted here is the
table's, not a second copy. Categories map to anatomy regions via
``region_ids``.
"""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption
from .rules import CONFIGS, TDPS, classes_allowed, extended_rating_worth_c, table_max_c


def _config(c) -> CatalogOption:
    best = {t: (classes_allowed(c.id, t) or ["none"])[-1] for t in TDPS}
    a3 = [t for t in TDPS if best[t] in ("A3", "A4")]
    a4 = [t for t in TDPS if best[t] == "A4"]
    return CatalogOption(
        id=f"config-{c.id}",
        name=c.label,
        summary=(f"A4 up to {max(a4)} W, A3 up to {max(a3)} W." if a4 else
                 f"A3 up to {max(a3)} W; no A4." if a3 else "A2 only."),
        details=(f"{c.table} maxima from 125 W to 225 W: "
                 + ", ".join(f"{t} W {table_max_c(c.id, t) if table_max_c(c.id, t) is not None else '*'}" for t in TDPS)
                 + " (°C, summarised)."),
    )


def _tdp(t: int) -> CatalogOption:
    worth = extended_rating_worth_c("8x25-sas3", t, 1600)
    return CatalogOption(
        id=f"tdp-{t}",
        name=f"{t} W base TDP",
        summary=f"In 8 x 2.5-inch SAS3: {(classes_allowed('8x25-sas3', t) or ['refused'])[-1]}.",
        details=f"In 8 x 2.5-inch SAS3 at 1,600 m the extended rating is worth {worth:.2f} °C over A2.",
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="storage",
        name="Storage configuration",
        blurb=L(
            novice=(
                "What sits at the front decides how warm a room the server may live in. With no drive "
                "backplane it may claim class A4, the 45 °C one; with any backplane, A3 at most; with rear "
                "drives, only the ordinary class A2."
            ),
            standard="Eleven configurations from Tables 1 and 2; only no-backplane builds reach A4.",
            expert="11 configs; A4 only without a backplane; rear drives A2 only.",
        ),
        limits="Tables 6 to 11 (summarised): no backplane A3 ≤ 185 W, A4 ≤ 135 W; any backplane A3 ≤ 150 W, no A4.",
        region_ids=["drives", "rear"],
        options=[_config(c) for c in CONFIGS],
    ),
    CatalogCategory(
        id="processor",
        name="Processor base TDP",
        blurb=L(
            novice=(
                "Dell rates the server by how much heat each processor is allowed to make, its base TDP. "
                "Processors of 150 watts or less keep the warm classes; above that a server with drives is held to A2."
            ),
            standard="Eight TDP rows from 125 W to 225 W; above 150 W a backplane build is A2 only.",
            expert="TDP rows 125-225 W; > 150 W with BP: A2.",
        ),
        limits="Tables 1 and 2: maximum ambient per TDP row; HPR Gold fans above 205 W.",
        region_ids=["cpu1", "cpu2"],
        options=[_tdp(t) for t in TDPS],
    ),
]
