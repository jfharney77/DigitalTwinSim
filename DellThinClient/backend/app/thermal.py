"""Where the fanless box's heat goes (DCI-213): three guesses at the box.

The physics is :mod:`twinkit.thermal.passive`. What belongs here is the thin
client: the outside dimensions (Dell's and Notebookcheck's), Intel's figures
for the N150, and everything else, which is an estimate and says so. Dell's
pages that were read name no shell material, vent or operating range, so
three boxes are shown side by side and none is claimed to be the product.
"""

from __future__ import annotations

from functools import lru_cache

from twinkit.thermal import passive as P

from .leveling import L
from .models import (
    Mount,
    ProfilePoint,
    ShellSpread,
    SweepPoint,
    ThermalInput,
    ThermalProfile,
    ThermalResponse,
)

WIDTH_M, DEPTH_M, HEIGHT_M = 0.182, 0.178, 0.036  # Dell / Notebookcheck
FACE_M2 = WIDTH_M * DEPTH_M
EMISSIVITY = 0.85
PAD_M = 0.040  # side of the square contact pad
R_INT_K_W = 3.0
G_HS_W_K = 0.35
CAPACITY_J_K = 210.0
VENT_M2 = 10e-4  # each opening
SPACING_FLAT_M, SPACING_STANDING_M = 0.030, 0.160
TOUCH_LIMIT_C = 48.0
JUNCTION_LIMIT_C = 105.0  # Intel
BASE_POWER_W = 6.0  # Intel
BURST_POWER_W = 15.0
BEHIND_MONITOR_K = 10.0
SPREAD_H = 10.0
SWEEP_W = tuple(float(p) for p in range(1, 16))

#: id, label, conductivity W/mK, thickness m, vented
PROFILES = (
    ("aluminium", "Aluminium top", 200.0, 0.0015, False),
    ("steel", "Steel shell", 50.0, 0.0008, False),
    ("plastic-vented", "Plastic shell, vented", 0.2, 0.0020, True),
)


def _shell(k: float, t: float) -> P.Shell:
    return P.Shell(k, t, P.disc_radius(PAD_M * PAD_M), P.disc_radius(FACE_M2))


def box(profile_id: str, mount: str) -> P.PassiveBox:
    """One of the three boxes as mounted: flat on a desk, or standing."""
    _, _, k, t, vented = next(p for p in PROFILES if p[0] == profile_id)
    standing = mount != "flat"
    face = (
        P.Face(FACE_M2, "vertical", WIDTH_M, EMISSIVITY)
        if standing
        else P.Face(FACE_M2, "up", FACE_M2 / (2 * (WIDTH_M + DEPTH_M)), EMISSIVITY)
    )
    vents = P.Vents(VENT_M2, SPACING_STANDING_M if standing else SPACING_FLAT_M) if vented else None
    return P.PassiveBox((face,), _shell(k, t), vents, R_INT_K_W, G_HS_W_K, CAPACITY_J_K)


def effective_room(room_c: float, mount: str) -> float:
    return room_c + (BEHIND_MONITOR_K if mount == "behind-monitor" else 0.0)


FINDING = L(
    standard=(
        "In every box, room and mounting here, the surface someone can touch reaches its limit "
        "at fewer watts than the chip reaches its own. Sustained power in a fanless box is set "
        "by the case, not the processor."
    ),
    novice=(
        "A box with no fan has to lose its heat through its own walls. In all the cases drawn "
        "here, the outside gets too warm to be comfortable to touch long before the chip inside "
        "is in any danger. So it is the box, not the chip, that decides how hard it can work "
        "for a long time."
    ),
    expert="Touch limit binds below T_j in every profile, room and mount modelled.",
)

UNKNOWN = L(
    standard=(
        "Dell's pages that were read give the size and weight and no shell material, internal "
        "heatsink, vent layout or contact pad. These are three guesses at the box, shown side "
        "by side. None of them is a measurement of the Pro Micro Thin Client, and nothing here "
        "says the product runs too warm."
    ),
    novice=(
        "Dell does not say on the pages we read what the case is made of or how the inside is "
        "built. So we show three possible boxes. They teach how heat behaves. They do not tell "
        "you how warm the real product gets."
    ),
    expert="Shell, pad, vents, R_int unpublished in what was read. Three hypotheticals, not the SKU.",
)

CONSERVATIVE = L(
    standard=(
        "Both errors lean warm. Only the face over the chip sheds heat in the solid boxes, and "
        "the vented box loses nothing through its walls, so its touch figure is the air leaving "
        "the top opening. A real box would do somewhat better."
    ),
    novice=(
        "The model is cautious. It lets heat out of only some of the box, so a real one would "
        "probably stay a little cooler than shown. For the plastic box, the temperature shown "
        "is the warm air coming out of the top slot."
    ),
    expert="Single-face solid solve; no wall loss when vented (hotspot = outlet air). Both conservative.",
)

_INTEL_URL = "https://www.intel.com/content/www/us/en/products/sku/241636/intel-processor-n150-6m-cache-up-to-3-60-ghz/specifications.html"
_DELL_URL = "https://www.dell.com/en-us/shop/desktop-computers/spd/dellpromicroq9m1260tc"
_NBC_URL = "https://www.notebookcheck.net/Dell-releases-new-mini-PC-globally-with-1-GbE-Optical-Fiber.1271510.0.html"
_SHOP_URL = "https://shop.sumillion.com/client-devices/thin-clients/dell-q9m1260-dell-thinos-10-black-n150-r889w.html"

INPUTS = (
    ThermalInput(name="Box", value="182 x 178 x 36 mm", status="dell", url=_DELL_URL),
    ThermalInput(name="Passive cooling", value="no fan", status="notebookcheck", url=_NBC_URL),
    ThermalInput(name="N150 base power", value="6 W", status="intel", url=_INTEL_URL),
    ThermalInput(name="N150 junction limit", value="105 °C", status="intel", url=_INTEL_URL),
    ThermalInput(name="Operating range, from a retailer listing", value="10 to 35 °C", status="retailer", url=_SHOP_URL),
    ThermalInput(name="Touch limit (IEC 62368-1 was not read)", value="48 °C", status="estimate"),
    ThermalInput(name="Contact pad under the shell", value="40 x 40 mm", status="estimate"),
    ThermalInput(name="Die to shell", value="3 K/W", status="estimate"),
    ThermalInput(name="Painted surface emissivity", value="0.85", status="estimate"),
    ThermalInput(name="Vent openings", value="10 cm² each, 30 mm apart flat, 160 mm standing", status="estimate"),
    ThermalInput(name="Internal heatsink to inside air", value="0.35 W/K", status="estimate"),
    ThermalInput(name="Heat capacity", value="210 J/K", status="estimate"),
    ThermalInput(name="Behind a monitor", value="standing, in air 10 K warmer", status="estimate"),
    ThermalInput(name="Burst power", value="15 W (Intel lists no turbo power)", status="estimate"),
)


def _profile(profile_id: str, label: str, room_c: float, mount: str) -> ThermalProfile:
    b = box(profile_id, mount)
    room = effective_room(room_c, mount)
    sweep = []
    for power in SWEEP_W:
        s = P.steady(b, power, room)
        sweep.append(SweepPoint(power_w=power, hotspot_c=round(s.hotspot_c, 2), junction_c=round(s.junction_c, 2)))
    touch = P.max_power(b, room, TOUCH_LIMIT_C)
    junction = P.max_power(b, room, JUNCTION_LIMIT_C, "junction")
    burst = P.time_to_limit(b, BURST_POWER_W, room, TOUCH_LIMIT_C)
    return ThermalProfile(
        id=profile_id, label=label, vented=b.vents is not None, sweep=sweep,
        max_power_touch_w=round(touch, 2), max_power_junction_w=round(junction, 2),
        binding="touch" if touch <= junction else "junction",
        burst_to_touch_s=None if burst is None else round(burst),
    )


def _spread(profile_id: str, label: str, k: float, t: float) -> ShellSpread:
    shell = _shell(k, t)
    radii = [shell.outer_radius_m * i / 40 for i in range(41)]
    return ShellSpread(
        id=profile_id, label=label,
        length_mm=round(1000 / P.fin_m(SPREAD_H, shell), 1),
        efficiency_pct=round(100 * P.efficiency(SPREAD_H, shell), 1),
        rise_at_base_k=round(BASE_POWER_W / P.spreading_conductance(SPREAD_H, shell), 1),
        points=[ProfilePoint(r_mm=round(1000 * r, 2), ratio=round(P.fin_theta_ratio(SPREAD_H, shell, r), 4)) for r in radii],
    )


@lru_cache(maxsize=64)
def build(room_c: float, mount: Mount) -> ThermalResponse:
    return ThermalResponse(
        room_c=room_c,
        mount=mount,
        effective_room_c=effective_room(room_c, mount),
        touch_limit_c=TOUCH_LIMIT_C,
        junction_limit_c=JUNCTION_LIMIT_C,
        base_power_w=BASE_POWER_W,
        burst_power_w=BURST_POWER_W,
        profiles=[_profile(i, label, room_c, mount) for i, label, _, _, _ in PROFILES],
        spreading=[_spread(i, label, k, t) for i, label, k, t, _ in PROFILES],
        spreading_h=SPREAD_H,
        inputs=list(INPUTS),
        finding=FINDING,
        unknown=UNKNOWN,
        conservative=CONSERVATIVE,
    )
