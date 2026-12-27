"""The mechanics of a counterbalanced monitor arm, as closed forms.

Pure: no FastAPI, no IO, no clock, no randomness. Everything the trace and
the drawing show about weight, balance, drift and the load on the desk clamp
is computed here.

Whose numbers these are. Three kinds, and every figure in :data:`SPEC` says
which it is:

* ``read``: on Dell's US product page for the Dell Pro Dual Monitor Arm
  MDA20, fetched on 2026-12-17 (``PRODUCT_PAGE``).
* ``quoted``: attributed to Dell knowledge article 000153027 by the catalog
  item this twin was built from (DCI-402, which read the article on
  2026-12-17). The article refused this build's request with HTTP 403, so
  these four figures were not re-read here and are marked wherever shown.
* ``estimate``: the twin's own. Dell publishes no arm segment length, joint
  friction, moving mass or clamp plate size on a page this build could read.

The mechanism. A height-adjustable arm of this kind does not hold a monitor
up by friction. A spring supplies a torque about the arm's shoulder that
cancels the monitor's weight torque, and a tension screw sets which weight it
cancels. The model here is the ideal counterbalance (a zero-free-length
spring on a parallelogram), for which the spring torque is ``k a b cos(theta)``
and the weight torque ``m g L cos(theta)``: both follow the same cosine, so
one setting balances one mass at every height, and the balanced mass
``m* = k a b / (g L)`` is linear in the anchor offset ``b``. That is the
standard mechanism for this kind of arm. It is **not Dell's stated design**:
no Dell page read for this twin says what is inside the MDA20's arm.

Sign convention: a positive net torque lifts the monitor.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from twinkit.mount import MountSpec, fits_vesa

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/armsstandsmounts/apd/dell-pro-dual-monitor-arm-mda20/gp1mk/-"
KB_ARTICLE = "https://www.dell.com/support/kbdoc/en-us/000153027/the-features-of-the-dell-pro-dual-monitor-arm-mda20"
READ_ON = "2026-12-17"

_PAGE = f"Dell US product page, MDA20, read {READ_ON}"
_KB = (
    "Dell knowledge article 000153027, as quoted in catalog item DCI-402 "
    f"(read there {READ_ON}); the article refused this build's request "
    "(HTTP 403) and was not re-read"
)
_OURS = "The twin's estimate. Dell publishes no figure on a page this build could read."

#: Standard gravity, m/s^2, to the three figures the sums are quoted at.
G = 9.81

#: Exact, by definition of the pound.
KG_PER_LB = 0.45359237


@dataclass(frozen=True)
class Figure:
    """One number, its unit, whose it is and where it was read."""

    value: float
    unit: str
    status: str            # "read" | "quoted" | "estimate"
    source: str
    printed: str = ""      # the page's own words, for a Dell figure


def _read(value: float, unit: str, printed: str) -> Figure:
    return Figure(value, unit, "read", _PAGE, printed)


def _quoted(value: float, unit: str, printed: str) -> Figure:
    return Figure(value, unit, "quoted", _KB, printed)


def _estimate(value: float, unit: str, why: str) -> Figure:
    return Figure(value, unit, "estimate", _OURS, why)


@dataclass(frozen=True)
class ArmSpec:
    # --- Dell, read on the product page ---------------------------------
    load_min_kg: Figure
    load_max_kg: Figure
    #: The page gives the minimum in pounds twice, and the two differ.
    load_min_lb_description: Figure
    load_min_lb_table: Figure
    load_max_lb: Figure
    size_min_in: Figure
    #: The page gives the largest monitor twice, and the two differ.
    size_max_in_table: Figure
    size_max_in_description: Figure
    vesa_mm: tuple[int, int]
    tilt_down_deg: Figure
    tilt_up_deg: Figure
    pivot_deg: Figure
    pan_deg: Figure
    weight_lb: Figure
    cables: Figure
    price_usd: Figure
    # --- Dell, quoted from the knowledge article, not re-read ------------
    height_range_mm: Figure
    depth_range_mm: Figure
    clamp_desk_max_mm: Figure
    grommet_desk_max_mm: Figure
    # --- the twin's estimates --------------------------------------------
    upper_arm_m: Figure
    reach_m: Figure
    arm_mass_kg: Figure
    joint_friction_nm: Figure
    clamp_plate_m: Figure


SPEC = ArmSpec(
    load_min_kg=_read(2.2, "kg", "monitors weighing between 2.2 to 10.0kg. (4.8 to 22.0 lbs)"),
    load_max_kg=_read(10.0, "kg", "monitors weighing between 2.2 to 10.0kg. (4.8 to 22.0 lbs)"),
    load_min_lb_description=_read(4.8, "lb", "(4.8 to 22.0 lbs), in the page's Compatibility text"),
    load_min_lb_table=_read(4.90, "lb", "Minimum Load Capacity 4.90 lb, in the page's Tech Specs table"),
    load_max_lb=_read(22.0, "lb", "Maximum Load Capacity 22 lb"),
    size_min_in=_read(19.0, "in", "Minimum Screen Size Supported 19\""),
    size_max_in_table=_read(27.0, "in", "Maximum Screen Size Supported 27\", in the page's Tech Specs table"),
    size_max_in_description=_read(34.0, "in", "Monitors: 19 to 34 inch, in the page's Compatibility text"),
    vesa_mm=(100, 100),
    tilt_down_deg=_read(-35.0, "deg", "-35° to 80° Tilt"),
    tilt_up_deg=_read(80.0, "deg", "-35° to 80° Tilt"),
    pivot_deg=_read(90.0, "deg", "+/- 90° Pivot"),
    pan_deg=_read(180.0, "deg", "180° Pan"),
    weight_lb=_read(19.0, "lb", "Weight (Approximate) 19 lb"),
    cables=_read(10.0, "cables", "cable clips keep up to 10 wires in place"),
    price_usd=_read(369.99, "USD", "Dell Price $369.99, with Add to Cart"),
    height_range_mm=_quoted(266.0, "mm", "height range 266 mm (10.5 in.)"),
    depth_range_mm=_quoted(548.0, "mm", "depth range 548 mm (21.6 in.)"),
    clamp_desk_max_mm=_quoted(53.0, "mm", "C-clamp on desks up to 53 mm (2.1 in.) thick"),
    grommet_desk_max_mm=_quoted(50.8, "mm", "grommet on desks up to 50.8 mm (2 in.) thick"),
    upper_arm_m=_estimate(0.25, "m", "Length of the sprung upper arm, pivot to pivot."),
    reach_m=_estimate(0.55, "m", "Horizontal distance from the post to the monitor at full reach, rounded from the quoted 548 mm depth range."),
    arm_mass_kg=_estimate(2.0, "kg", "Moving mass of one arm, taken to act at half its reach."),
    joint_friction_nm=_estimate(1.0, "N·m", "Friction torque at the upper arm's shoulder."),
    clamp_plate_m=_estimate(0.10, "m", "Depth of the clamp's top plate on the desk."),
)

LOAD_MIN_KG = SPEC.load_min_kg.value
LOAD_MAX_KG = SPEC.load_max_kg.value


# --- balance ------------------------------------------------------------------

def range_ratio(spec: ArmSpec = SPEC) -> float:
    """Heaviest over lightest balanced mass: the travel of the anchor offset."""
    return spec.load_max_kg.value / spec.load_min_kg.value


def balanced_mass(setting: float, spec: ArmSpec = SPEC) -> float:
    """The mass the spring cancels at a tension setting between 0 and 1.

    Linear in the setting, because the balanced mass is linear in the anchor
    offset: 0 is the weakest setting (Dell's minimum load) and 1 the strongest
    (Dell's maximum).
    """
    if not 0.0 <= setting <= 1.0:
        raise ValueError(f"tension setting {setting} is outside 0 to 1")
    lo, hi = spec.load_min_kg.value, spec.load_max_kg.value
    return lo + setting * (hi - lo)


def setting_for(mass_kg: float, spec: ArmSpec = SPEC) -> float:
    """The setting that balances a mass; refuses one outside Dell's range."""
    lo, hi = spec.load_min_kg.value, spec.load_max_kg.value
    if not lo <= mass_kg <= hi:
        raise ValueError(f"{mass_kg} kg is outside the arm's {lo} to {hi} kg")
    return (mass_kg - lo) / (hi - lo)


def anchor_offset(setting: float, spec: ArmSpec = SPEC) -> float:
    """The spring anchor's offset, as a multiple of its shortest: 1 to 4.55."""
    return balanced_mass(setting, spec) / spec.load_min_kg.value


def weight_torque(mass_kg: float, theta_deg: float, spec: ArmSpec = SPEC) -> float:
    """m g L cos(theta), N·m, about the upper arm's shoulder."""
    return mass_kg * G * spec.upper_arm_m.value * math.cos(math.radians(theta_deg))


def spring_torque(setting: float, theta_deg: float, spec: ArmSpec = SPEC) -> float:
    """The ideal counterbalance's torque at a setting: m* g L cos(theta)."""
    return weight_torque(balanced_mass(setting, spec), theta_deg, spec)


def net_torque(mass_kg: float, setting: float, theta_deg: float, spec: ArmSpec = SPEC) -> float:
    """Spring minus weight, N·m. Positive lifts the monitor."""
    return spring_torque(setting, theta_deg, spec) - weight_torque(mass_kg, theta_deg, spec)


def drift(mass_kg: float, setting: float, theta_deg: float, spec: ArmSpec = SPEC) -> str:
    """"holds", "rises" or "sinks": friction against the mismatch."""
    net = net_torque(mass_kg, setting, theta_deg, spec)
    if abs(net) <= spec.joint_friction_nm.value + 1e-12:
        return "holds"
    return "rises" if net > 0 else "sinks"


def hold_band_kg(theta_deg: float, spec: ArmSpec = SPEC) -> float:
    """How far a monitor's mass may be from the setting and still stay put.

    ``tau_f / (g L cos(theta))``: tightest with the arm level, wider towards
    either end of travel.
    """
    return spec.joint_friction_nm.value / (
        G * spec.upper_arm_m.value * math.cos(math.radians(theta_deg))
    )


def swing_deg(spec: ArmSpec = SPEC) -> float:
    """The upper arm's swing either side of level that gives the height range."""
    half = spec.height_range_mm.value / 1000.0 / 2.0
    return math.degrees(math.asin(half / spec.upper_arm_m.value))


def sin_span(spec: ArmSpec = SPEC) -> float:
    """sin(top) - sin(bottom): the height range over the upper arm's length."""
    return spec.height_range_mm.value / 1000.0 / spec.upper_arm_m.value


def torque_curve(mass_kg: float, setting: float, points: int = 9,
                 spec: ArmSpec = SPEC) -> list[tuple[float, float, float]]:
    """(theta, weight torque, spring torque) across the swing, bottom to top."""
    top = swing_deg(spec)
    out = []
    for i in range(points):
        theta = -top + 2 * top * i / (points - 1)
        out.append((theta, weight_torque(mass_kg, theta, spec), spring_torque(setting, theta, spec)))
    return out


# --- the desk -----------------------------------------------------------------

def monitor_moment(m_left: float, m_right: float, reach_left: float, reach_right: float,
                   dir_left: int = 1, dir_right: int = 1) -> float:
    """The two monitors' moment about the post, N·m.

    A direction is +1 for an arm reaching forward over the desk and -1 for
    one swung to the back; opposite directions subtract.
    """
    return G * (dir_left * m_left * reach_left + dir_right * m_right * reach_right)


def arm_moment(reach_left: float, reach_right: float, dir_left: int = 1, dir_right: int = 1,
               spec: ArmSpec = SPEC) -> float:
    """The two arms' own moment about the post: each arm's mass at half its reach."""
    m = spec.arm_mass_kg.value
    return G * m * (dir_left * reach_left / 2.0 + dir_right * reach_right / 2.0)


def pole_moment(m_left: float, m_right: float, reach_left: float, reach_right: float,
                dir_left: int = 1, dir_right: int = 1, spec: ArmSpec = SPEC) -> float:
    """Monitors plus arms: the moment the clamp has to resist, N·m."""
    return (
        monitor_moment(m_left, m_right, reach_left, reach_right, dir_left, dir_right)
        + arm_moment(reach_left, reach_right, dir_left, dir_right, spec)
    )


def clamp_force(moment_nm: float, spec: ArmSpec = SPEC) -> float:
    """The couple across the clamp's top plate that resists a moment, N.

    A force on the desk's edge, on an estimated plate. It says nothing about
    whether a desk can carry it: that depends on the desk.
    """
    return abs(moment_nm) / spec.clamp_plate_m.value


def desk_fits(desk_mm: float, spec: ArmSpec = SPEC) -> bool:
    """Is the desk within the quoted C-clamp thickness?"""
    return 0 < desk_mm <= spec.clamp_desk_max_mm.value


# --- will it hold this monitor ------------------------------------------------

@dataclass(frozen=True)
class Check:
    id: str            # "size" | "vesa" | "weight"
    passes: Optional[bool]   # None: the monitor's page does not state it
    text: str


@dataclass(frozen=True)
class Fit:
    model: str
    #: "fits", "fits-by-one-limit", "unknown" or "out".
    verdict: str
    checks: tuple[Check, ...]
    #: True when Dell's two size limits give different answers for this monitor.
    size_limits_disagree: bool

    @property
    def reasons(self) -> list[str]:
        return [c.text for c in self.checks]


def fits(monitor: MountSpec, spec: ArmSpec = SPEC) -> Fit:
    """Size, VESA and weight, each checked against Dell's figures.

    Dell's page states the largest monitor twice, 27 in. in its table and
    34 in. in its text. Both are checked and both are reported; a monitor
    between them is ``fits-by-one-limit``, not ``fits``.
    """
    lo = spec.size_min_in.value
    table, text = spec.size_max_in_table.value, spec.size_max_in_description.value
    d = monitor.diagonal_in
    if d is None:
        size = Check("size", None, "Size: the monitor's page states no diagonal.")
        by_table = by_text = None
    else:
        by_table, by_text = lo <= d <= table, lo <= d <= text
        if by_table and by_text:
            size = Check("size", True, f"Size: {d:g} in. is within both of Dell's limits ({lo:g} to {table:g} in. in the table, {lo:g} to {text:g} in. in the text).")
        elif by_text:
            size = Check("size", None, f"Size: {d:g} in. is within Dell's {lo:g} to {text:g} in. text and outside its {lo:g} to {table:g} in. table. Dell's page gives both.")
        else:
            size = Check("size", False, f"Size: {d:g} in. is outside both of Dell's limits ({table:g} in. in the table, {text:g} in. in the text).")

    plate = spec.vesa_mm
    v = fits_vesa(monitor, plate)
    if v is None:
        vesa = Check("vesa", None, "VESA: the monitor's page read for this twin states no pattern.")
    elif v:
        vesa = Check("vesa", True, f"VESA: the monitor lists {plate[0]} x {plate[1]} mm, the arm's pattern.")
    else:
        vesa = Check("vesa", False, f"VESA: the monitor does not list {plate[0]} x {plate[1]} mm.")

    lo_kg, hi_kg = spec.load_min_kg.value, spec.load_max_kg.value
    m = monitor.panel_kg
    if m > hi_kg:
        weight = Check("weight", False, f"Weight: {m:g} kg without its stand is over the arm's {hi_kg:g} kg; the strongest setting lets it sink.")
    elif m < lo_kg:
        weight = Check("weight", False, f"Weight: {m:g} kg without its stand is under the arm's {lo_kg:g} kg; the weakest setting still lifts it.")
    else:
        weight = Check("weight", True, f"Weight: {m:g} kg without its stand is within {lo_kg:g} to {hi_kg:g} kg.")

    checks = (size, vesa, weight)
    if any(c.passes is False for c in checks):
        verdict = "out"
    elif all(c.passes for c in checks):
        verdict = "fits"
    elif by_table is False and by_text and vesa.passes and weight.passes:
        verdict = "fits-by-one-limit"
    else:
        verdict = "unknown"
    return Fit(monitor.model, verdict, checks, bool(by_table is False and by_text))
