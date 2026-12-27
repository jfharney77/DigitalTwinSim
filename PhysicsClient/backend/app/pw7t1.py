"""Dell Pro Precision 7 T1 (PW7T1260) in PhysicsClient (DCI-297): the
figures, the supply ledger and the Bronze-against-Platinum arithmetic.

Pure (AST-checked like the engine). The catalog item asks for this machine as
a second machine inside the DellProMaxTowerT2 twin; this build was not allowed
to edit that twin, so the row lives here, on the simulator's tower, and the
ledger below is the T2 twin's rule (DC = CPU + GPU + rest) written out again.

What was read on 2026-12-19: dell.com's US product page (size, weight, slots,
prices, the 65 W Core Ultra 5 245) and NVIDIA's pages (card power). The page
lists no power supply. The two supplies, the processor list and the card list
are quoted from the catalog item's reading of a reseller's copy of Dell's data
sheet; Intel's 182 W turbo figure is quoted from its reading of intel.com,
whose address redirected to a different processor today.

Since 2026-12-26 the machine also lives where the catalog item wanted it:
``DellProMaxTowerT2`` serves it on ``GET /api/t1`` (``app/t1.py`` there), with
the turbo clamp the owner asked for as an opt-in (``?enforce=true``). This row
is kept, unchanged, so every PhysicsClient answer stays byte-identical; this
simulator's engine still does not clamp the turbo.
"""

from __future__ import annotations

from twinkit import eightyplus as ep

from .sheets import Fact, Sheet

DELL_URL = "https://www.dell.com/en-us/shop/desktop-computers/spd/dellproprecision7t1pw7t1260"
NVIDIA_4000_URL = "https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4000/"
NVIDIA_TABLE_URL = "https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/"

_DELL = "dell.com US product page, Dell Pro Precision 7 T1 (PW7T1260), read 2026-12-19: " + DELL_URL
_SHEET = (
    "quoted, not re-read: the catalog item (DCI-297) read a reseller's copy of Dell's data "
    "sheet on 2026-12-14; dell.com's product page lists no power supply"
)
_INTEL = (
    "quoted, not re-read: the catalog item (DCI-297) read intel.com on 2026-12-14 (Core Ultra 9 "
    "285: base 65 W, maximum turbo 182 W); the address redirected to the 285K on 2026-12-19"
)
_NV4000 = "NVIDIA RTX PRO 4000 Blackwell page, read 2026-12-19, 'Max Power Consumption 145 W', single slot: " + NVIDIA_4000_URL
_NVTABLE = "NVIDIA RTX PRO desktop GPU comparison page, read 2026-12-19: " + NVIDIA_TABLE_URL

FACTS: dict[str, Fact] = {
    "volume": Fact("15L tower design", "", _DELL, False),
    "size_mm": Fact("324.30 x 154.00 x 293.00", "mm", _DELL, False),
    "weight_kg": Fact("4.61 to 7.56", "kg", _DELL, False),
    "price_usd": Fact(1991.00, "USD", _DELL + " — Core Ultra 5 245, integrated graphics, Add to Cart shown; build your own from $1,298.00", False),
    "price_rtx_a1000_usd": Fact(2774.00, "USD", _DELL + " — the listed RTX A1000 build", False),
    "cpu_base_w": Fact(65, "W", _DELL + " — 'Core Ultra 5 245 (... up to 5.1 GHz, 65W)'", False),
    "graphics_slot": Fact("1 full-height Gen4 PCIe x16", "", _DELL, False),
    "supply_small_w": Fact(260, "W", _SHEET + " — '260W Bronze internal power supply unit'", False),
    "supply_large_w": Fact(360, "W", _SHEET + " — '360W Platinum internal power supply unit'", False),
    "cpu_turbo_285_w": Fact(182, "W", _INTEL, False),
    "rtx_pro_4000_w": Fact(145, "W", _NV4000, False),
    "rtx_pro_2000_w": Fact(70, "W", _NVTABLE, False),
    "rtx_a1000_w": Fact(50, "W", _NVTABLE + " — the Ampere table merges columns, so this cell is not certain", False),
    "rest_of_system_w": Fact(90, "W", "estimate: the DellProMaxTowerT2 twin's figure for a 32-litre tower", True),
    "rest_of_system_low_w": Fact(50, "W", "estimate: the catalog item's lower figure for a 15-litre box with fewer bays", True),
}

NOT_PUBLISHED = [
    "The supply's watts and efficiency class on dell.com's product page; both are quoted from a reseller's copy of Dell's sheet.",
    "How Dell's firmware sets the processor's turbo limit on either supply. The ledger reports the watts that would have to be held back; it claims no clock.",
    "Whether Dell's configurator offers the RTX PRO 4000 on the 260 W supply. It was not opened.",
    "Maximum turbo power for the Core Ultra 5 235, 245 and 7 265; those presets run on the simulator's generic 1.6 x burst.",
    "The rest of the system's draw. The ledger is shown at 90 W and at 50 W.",
]

NOTES = [
    "The catalog item asks for this machine inside the DellProMaxTowerT2 twin. That twin was not edited; this row is the same ledger on this simulator's tower.",
    "The simulator's own tower puts the rest of the system near 31 W plus fans, lower than either ledger column, and lets a GPU run 15 % over its limit in a burst. In the burst the trace therefore reads about 380 W of DC load on the 360 W supply, 20 W over the rating and under the model's 110 % trip.",
    "The efficiency figures are the 80 PLUS programme's minimums for 115 V internal supplies at 20, 50 and 100 % load, with straight lines between them. They are not measurements of Dell's supplies, and nothing is certified below 20 %.",
    "The RTX PRO 2000 and 4000 Blackwell were marked 'coming soon' in the sheet the catalog item read.",
    "The map drawn for these presets is the simulator's Alienware tower, the only tower interior it has.",
]

SUPPLIES = (("360 W Platinum", 360.0, "platinum"), ("260 W Bronze", 260.0, "bronze"))
CARDS = (("none", 0.0), ("RTX PRO 4000 Blackwell", 145.0))
RESTS_W = (90.0, 50.0)


def F(name: str) -> float:
    return float(FACTS[name].value)


def cpu_allowance_w(rating_w: float, gpu_w: float, rest_w: float) -> float:
    """What the supply's rating leaves the processor once the card and the
    rest of the machine are paid for."""
    return rating_w - gpu_w - rest_w


def turbo_held_w(allowance_w: float, turbo_w: float | None = None) -> float:
    """Watts of the processor's turbo the allowance does not cover."""
    turbo = F("cpu_turbo_285_w") if turbo_w is None else turbo_w
    return max(0.0, turbo - allowance_w)


def refused(allowance_w: float, base_w: float | None = None) -> bool:
    """A build whose allowance is under the processor's base power."""
    return allowance_w < (F("cpu_base_w") if base_w is None else base_w)


def allowance_table() -> list[dict[str, object]]:
    rows = []
    for supply, rating, _ in SUPPLIES:
        for card, gpu_w in CARDS:
            row: dict[str, object] = {"supply": supply, "ratingW": rating, "card": card, "gpuW": gpu_w}
            for rest in RESTS_W:
                a = cpu_allowance_w(rating, gpu_w, rest)
                row[f"rest{int(rest)}"] = {
                    "allowanceW": a, "turboHeldW": turbo_held_w(a), "refused": refused(a),
                }
            rows.append(row)
    return rows


def supply_efficiency(grade: str, load_fraction: float) -> float | None:
    """The 80 PLUS minimum at this load, 115 V internal; None below 20 %,
    where the programme certifies nothing."""
    pts = sorted(ep.certified(grade, "115v-internal").items())
    if load_fraction < pts[0][0]:
        return None
    return ep.interpolate(pts, load_fraction)


def wall_w(grade: str, rating_w: float, dc_w: float) -> float | None:
    eff = supply_efficiency(grade, dc_w / rating_w)
    return None if eff is None else dc_w / eff


def bronze_against_platinum(dc_w: float = 150.0, hours_per_year: float = 2000.0) -> dict[str, float]:
    plat = wall_w("platinum", 360.0, dc_w)
    bronze = wall_w("bronze", 260.0, dc_w)
    return {
        "dcW": dc_w,
        "platinumLoadPct": round(100.0 * dc_w / 360.0, 1),
        "platinumEfficiencyPct": round(100.0 * dc_w / plat, 1),
        "platinumWallW": round(plat, 1),
        "bronzeLoadPct": round(100.0 * dc_w / 260.0, 1),
        "bronzeEfficiencyPct": round(100.0 * dc_w / bronze, 1),
        "bronzeWallW": round(bronze, 1),
        "differenceW": round(bronze - plat, 1),
        "hoursPerYear": hours_per_year,
        "kwhPerYear": round((bronze - plat) * hours_per_year / 1000.0, 1),
    }


SHEET = Sheet(
    id="pro-precision-7-t1",
    name="Dell Pro Precision 7 T1",
    model="PW7T1260",
    lesson="A 15-litre tower on a 260 or 360 W supply: once a 145 W card and the rest of the machine are paid for, the supply decides how much of the processor's 182 W turbo is left.",
    preset_ids=("t1-ai-max", "t1-cad", "t1-office"),
    scenario_id="small-supply-holds-the-turbo",
    facts=FACTS,
    not_published=NOT_PUBLISHED,
    notes=NOTES,
    tables={
        "allowance": allowance_table(),
        "allowanceRestsW": list(RESTS_W),
        "cpuTurboW": F("cpu_turbo_285_w"),
        "cpuBaseW": F("cpu_base_w"),
        "supplyCompare": bronze_against_platinum(),
    },
)
