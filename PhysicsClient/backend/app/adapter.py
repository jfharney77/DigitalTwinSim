"""A named power brick (DCI-282): its load-dependent loss, what it draws at
the wall, and how warm its own surface runs.

Pure (AST-checked like the engine). The simulator's other laptops convert at
one flat ``charger_efficiency``; a config that names an adapter here uses the
curve below and the trace carries the brick's loss, wall draw and surface
temperature.

**Nothing here is a Dell measurement.** Dell publishes no efficiency curve
for the adapter, and its product page could not be read on 2026-12-19 (the
US, UK and Irish addresses all redirected to the accessories category), so
even the name, size and weight are quoted from the catalog item's reading of
a reseller-hosted Dell sheet on 2026-12-13 and were not re-read. The loss
coefficients, the film coefficient, the specific heat and the no-load draw
are estimates. The temperature is a model of an energy balance, not a safety
figure: a real adapter's over-temperature protection acts on its own
threshold, which is not published.
"""

from __future__ import annotations

from typing import NamedTuple

QUOTED = (
    "quoted, not re-read: the catalog item (DCI-282) read a reseller-hosted Dell sheet "
    "on 2026-12-13; Dell's product page redirected to the accessories category on 2026-12-19"
)


class AdapterSpec(NamedTuple):
    id: str
    name: str
    part: str
    rated_w: float
    # Body, cm: the two base dimensions first, then the height.
    length_cm: float
    width_cm: float
    height_cm: float
    mass_kg: float
    rated_ambient_max_c: float
    # loss(P) = fixed + linear x P + square x P^2, W: fixed (controller and
    # magnetising), switching and conduction losses. Estimates.
    loss_fixed_w: float
    loss_linear: float
    loss_square_per_w: float
    # Wall draw with no laptop attached, W. Estimate.
    no_load_w: float
    # Specific heat of the body (potting, plastic, copper), J/(kg K). Estimate.
    specific_heat_j_kgk: float
    facts_source: str
    curve_source: str


class Placement(NamedTuple):
    label: str
    # Combined natural-convection and radiation film coefficient, W/(m^2 K).
    h_w_m2k: float
    base_covered: bool
    long_side_covered: bool
    source: str


ADAPTERS: dict[str, AdapterSpec] = {
    "dell-gan-100w": AdapterSpec(
        id="dell-gan-100w",
        name="Dell 100W USB-C GaN Ultra Slim Adapter",
        part="492-BDNJ",
        rated_w=100.0,
        length_cm=10.2, width_cm=5.5, height_cm=2.2,
        mass_kg=0.330,
        rated_ambient_max_c=40.0,
        loss_fixed_w=0.4, loss_linear=0.0402, loss_square_per_w=4.28e-4,
        no_load_w=0.1,
        specific_heat_j_kgk=900.0,
        facts_source=QUOTED,
        curve_source=(
            "estimate: fitted to an assumed 93.5 % at 50 W and 92.0 % at 100 W with 0.4 W "
            "fixed loss; Dell publishes no efficiency curve"
        ),
    ),
}

PLACEMENTS: dict[str, Placement] = {
    "free": Placement(
        "all six faces in air", 13.0, False, False,
        "estimate: natural convection about 6.5 plus radiation about 6.5 W/(m^2 K) at emissivity 0.9",
    ),
    "desk": Placement(
        "lying on a desk", 13.0, True, False,
        "estimate: the same film coefficient, with the desk insulating the base",
    ),
    "cushion": Placement(
        "sunk into a sofa cushion", 8.0, True, True,
        "estimate: a lower film coefficient, with the base and one long side covered",
    ),
}

DEFAULT_PLACEMENT = "desk"


def loss_w(spec: AdapterSpec, out_w: float) -> float:
    """Heat the brick sheds while delivering ``out_w``. With nothing drawn it
    is the no-load figure."""
    if out_w <= 0:
        return spec.no_load_w
    return spec.loss_fixed_w + spec.loss_linear * out_w + spec.loss_square_per_w * out_w * out_w


def wall_w(spec: AdapterSpec, out_w: float) -> float:
    return max(0.0, out_w) + loss_w(spec, out_w)


def efficiency(spec: AdapterSpec, out_w: float) -> float:
    return out_w / wall_w(spec, out_w) if out_w > 0 else 0.0


def average_efficiency(spec: AdapterSpec) -> float:
    """The mean of 25, 50, 75 and 100 % of rated output: the figure external
    power supply rules are written in."""
    return sum(efficiency(spec, spec.rated_w * f) for f in (0.25, 0.5, 0.75, 1.0)) / 4.0


def free_area_m2(spec: AdapterSpec, placement: str) -> float:
    """Surface left to shed heat, m^2."""
    p = PLACEMENTS[placement]
    base = spec.length_cm * spec.width_cm
    long_side = spec.length_cm * spec.height_cm
    short_side = spec.width_cm * spec.height_cm
    area = 2.0 * (base + long_side + short_side)
    if p.base_covered:
        area -= base
    if p.long_side_covered:
        area -= long_side
    return area / 10_000.0


def volume_cm3(spec: AdapterSpec) -> float:
    return spec.length_cm * spec.width_cm * spec.height_cm


def conductance_w_k(spec: AdapterSpec, placement: str) -> float:
    return PLACEMENTS[placement].h_w_m2k * free_area_m2(spec, placement)


def surface_rise_k(spec: AdapterSpec, out_w: float, placement: str) -> float:
    """Steady rise of the surface above the room: loss / (h x A)."""
    return loss_w(spec, out_w) / conductance_w_k(spec, placement)


def tau_s(spec: AdapterSpec, placement: str) -> float:
    """First-order time constant, m c / (h A)."""
    return spec.mass_kg * spec.specific_heat_j_kgk / conductance_w_k(spec, placement)


def step_temp(spec: AdapterSpec, t_prev_c: float, ambient_c: float, out_w: float,
              placement: str, dt_s: float) -> float:
    """One explicit step of the brick's lumped temperature."""
    target = ambient_c + surface_rise_k(spec, out_w, placement)
    return t_prev_c + (target - t_prev_c) * dt_s / tau_s(spec, placement)


def loss_table(spec: AdapterSpec, outputs=(10.0, 25.0, 45.0, 50.0, 75.0, 100.0)) -> list[dict[str, float]]:
    return [
        {
            "outW": p, "lossW": round(loss_w(spec, p), 2),
            "wallW": round(wall_w(spec, p), 1),
            "efficiencyPct": round(100.0 * efficiency(spec, p), 1),
        }
        for p in outputs
    ]


def rise_table(spec: AdapterSpec, outputs=(45.0, 100.0)) -> list[dict[str, object]]:
    rows = []
    for key, p in PLACEMENTS.items():
        rows.append({
            "placement": key, "label": p.label, "hWM2K": p.h_w_m2k,
            "areaCm2": round(free_area_m2(spec, key) * 10_000.0, 1),
            "tauMin": round(tau_s(spec, key) / 60.0, 1),
            "rises": [
                {"outW": w, "riseK": round(surface_rise_k(spec, w, key), 1)} for w in outputs
            ],
        })
    return rows
