"""What still reaches the room: the ledger at the rack's boundary (DCI-403).

The engine's ledger is drawn around the compute trays, and there it has one
exit: ``liquid_watts == it_watts`` and ``air_watts == 0``. This module draws
a second boundary, around the whole rack, and counts what crosses it into the
room. Three terms do, and none of them is a component on a tray:

* the power shelves' conversion loss (Lemma 1), which goes to the room only
  if the shelves are air-cooled, and nobody has published whether they are;
* the busbar's resistive loss (Lemma 3);
* heat lost by the rack's warm outer surfaces to still room air, by natural
  convection and radiation (Lemma 2).

The rack boundary closes like the tray boundary does::

    facility = it + shelf_loss + busbar_loss
    facility = liquid_out + room
    liquid_out = it - surface + shelf_loss_to_liquid
    room = surface + busbar_loss + shelf_loss_to_air

The derivation, the correlations and their ranges, and every table are in
``DellPowerEdgeXE8812/spec_room.md``; ``tools/xe8812_room_tables.py`` is a
second implementation that shares no code with this one, and
``tests/test_room.py`` compares the two.

**Nothing here is a Dell specification.** The rack's outline, its
emissivity, the coupling between coolant and skin, the room temperature, the
supply temperature, the busbar's resistance and voltage, and the shelves'
rating, efficiency and cooling are estimates; each constant below says what
it rests on.

Pure: no I/O, no clock, no randomness. Imports ``typing`` and
``twinkit.air`` only.
"""

from __future__ import annotations

from typing import NamedTuple, Optional

from twinkit import air

#: Stefan-Boltzmann constant, W/(m²·K⁴). CODATA 2018, exact.
SIGMA = 5.670374419e-8
#: Standard gravity, m/s². Exact by definition.
G0 = 9.80665

SHELF_COOLING = ("air", "liquid", "unknown")


class SurfaceSpec(NamedTuple):
    """One exposed outer surface of the rack."""

    id: str
    area_m2: float
    #: The length the Rayleigh number is built on: the height of a vertical
    #: surface; area over perimeter for a surface facing up.
    length_m: float
    orientation: str                 # "vertical" | "up"
    emissivity: float
    #: Conductance from coolant to skin, W/(m²·K). ``None`` is the upper
    #: bound: the skin at coolant temperature.
    coupling_w_per_m2k: Optional[float]
    coolant: str                     # "supply" | "return" | "mean"
    source: str


class ShelfSpec(NamedTuple):
    """The rack's power shelves, taken together."""

    rated_w: float
    #: (load fraction, efficiency) points. One point is a flat efficiency.
    #: Three points fix the loss curve a + b x + c x² that passes through
    #: them (``shelf_loss``).
    efficiency_curve: tuple[tuple[float, float], ...]
    cooling: str                     # "air" | "liquid" | "unknown"
    source: str


class BusbarSpec(NamedTuple):
    volts: float
    #: End to end, micro-ohms.
    resistance_uohm: float
    taps: int
    feed: str                        # "end" | "middle"
    source: str


class RoomCase(NamedTuple):
    supply_c: float
    room_c: float
    position: str                    # "in-row" | "end-of-row"


class RoomLedger(NamedTuple):
    """The rack boundary at one step, in watts, unrounded.

    ``low`` and ``high`` are the two ends of what is not known: the surfaces
    at the loose coupling or at the bound, and the shelf loss in liquid or in
    air. With the shelf cooling stated, only the surfaces separate them."""

    facility_watts: float
    shelf_loss_watts: float
    shelf_loss_air_low: float
    shelf_loss_air_high: float
    busbar_loss_watts: float
    surface_watts_low: float
    surface_watts_high: float
    room_watts_low: float
    room_watts_high: float
    #: Heat the CDU receives. ``liquid_out_watts_high`` goes with
    #: ``room_watts_low`` and the reverse; each pair sums to the facility's.
    liquid_out_watts_low: float
    liquid_out_watts_high: float


# --- the estimates --------------------------------------------------------------

#: Rack outline, metres: 600 mm wide, 1.2 m deep, 2.2 m tall. An estimate.
#: No Dell page that could be opened gives the PowerRack 9100's dimensions,
#: and the Open Rack V3 base specification sets no outer dimensions. Dell's
#: IR7000 (IR7044) is 750 × 1,200 × 2,286 mm; spec_room.md carries that
#: outline as a sensitivity.
RACK_WIDTH_M, RACK_DEPTH_M, RACK_HEIGHT_M = 0.6, 1.2, 2.2
#: Painted steel. An estimate.
EMISSIVITY = 0.9
#: A loose thermal path from coolant to sheet metal, W/(m²·K). An estimate,
#: and the low end of the range; the high end needs no coupling at all.
LOOSE_COUPLING_W_PER_M2K = 5.0

_SURFACE_BASIS = (
    "estimate: outline 0.6 x 1.2 x 2.2 m, painted steel, emissivity 0.9; "
    "no PowerRack 9100 dimensions were found"
)


def rack_surfaces(position: str = "in-row") -> tuple[SurfaceSpec, ...]:
    """The surfaces a rack shows the room: front, rear and top in a row, and
    one side as well at the end of a row. All at the mean coolant temperature
    and with no coupling given, which is the upper bound.

    The manifolds are inside the rear of the rack, so their loss is part of
    the rear face's and is not added to it."""
    if position not in ("in-row", "end-of-row"):
        raise ValueError(f"unknown position {position!r}")
    w, d, h = RACK_WIDTH_M, RACK_DEPTH_M, RACK_HEIGHT_M
    face = w * h
    top_length = (w * d) / (2 * (w + d))
    out = [
        SurfaceSpec("front", face, h, "vertical", EMISSIVITY, None, "mean", _SURFACE_BASIS),
        SurfaceSpec("rear", face, h, "vertical", EMISSIVITY, None, "mean", _SURFACE_BASIS),
        SurfaceSpec("top", w * d, top_length, "up", EMISSIVITY, None, "mean", _SURFACE_BASIS),
    ]
    if position == "end-of-row":
        out.append(
            SurfaceSpec("side", d * h, h, "vertical", EMISSIVITY, None, "mean", _SURFACE_BASIS))
    return tuple(out)


#: The case the trace is computed at. 40 °C supply is illustrative: Dell says
#: its PowerCool CDU C7000 takes facility water up to 40 °C, and NVIDIA says
#: the Rubin generation takes coolant up to 45 °C; neither is a supply
#: temperature for this rack. 25 °C room air is an estimate.
DEFAULT_CASE = RoomCase(supply_c=40.0, room_c=25.0, position="in-row")

#: The shelves. Everything here is an estimate. The three points lean on one
#: vendor's Open Rack V3 power supply (Advanced Energy, 5.5 kW: peak 97.5 %,
#: at least 96.5 % from 30 to 100 % load); the 10 % point is a guess; the
#: rating is the 300 kW Dell says the rack supports. Dell has published no
#: shelf rating or efficiency for this rack, nor how the shelves are cooled.
DEFAULT_SHELF = ShelfSpec(
    rated_w=300_000.0,
    efficiency_curve=((0.10, 0.94), (0.50, 0.975), (1.00, 0.975)),
    cooling="unknown",
    source="estimate: 94 % at a tenth of 300 kW, 97.5 % at half and at full; "
           "cooling not published by Dell",
)

#: The busbar. Estimates: a 50 V class bar (Dell's IR7000 shelf supplies "up
#: to 54 VDC"; the voltage of this rack's bar is not published) of 20 µΩ end
#: to end, which is about 1,700 mm² of copper over 2 m, fed from one end,
#: with one tap per board.
DEFAULT_BUSBAR = BusbarSpec(
    volts=50.0, resistance_uohm=20.0, taps=36, feed="end",
    source="estimate: 50 V class, 20 micro-ohm (about 1,700 mm2 of copper, 2 m), end-fed",
)


def flat_shelf(efficiency: float, cooling: str = "unknown",
               rated_w: float = DEFAULT_SHELF.rated_w) -> ShelfSpec:
    """A shelf at one efficiency whatever the load."""
    return ShelfSpec(rated_w, ((1.0, efficiency),), cooling,
                     f"estimate: flat {efficiency:.1%}")


# --- natural convection and radiation -------------------------------------------

def rayleigh(skin_c: float, room_c: float, length_m: float) -> float:
    """Ra = g β ΔT L³ Pr / ν², air properties at the film temperature."""
    film_c = (skin_c + room_c) / 2.0
    nu = air.nu(film_c)
    return (G0 * air.beta(film_c) * (skin_c - room_c) * length_m ** 3
            * air.pr(film_c) / (nu * nu))


def h_vertical(skin_c: float, room_c: float, height_m: float) -> float:
    """Natural convection off a vertical surface, W/(m²·K): Churchill and
    Chu's correlation for all Rayleigh numbers."""
    if skin_c <= room_c:
        return 0.0
    film_c = (skin_c + room_c) / 2.0
    ra = rayleigh(skin_c, room_c, height_m)
    pr = air.pr(film_c)
    nusselt = (0.825 + 0.387 * ra ** (1.0 / 6.0)
               / (1.0 + (0.492 / pr) ** (9.0 / 16.0)) ** (8.0 / 27.0)) ** 2
    return nusselt * air.k(film_c) / height_m


def h_up(skin_c: float, room_c: float, length_m: float) -> float:
    """Natural convection off a hot surface facing up, W/(m²·K).

    The textbook pair is 0.54 Ra^(1/4) below Ra = 10⁷ and 0.15 Ra^(1/3)
    above, which steps up by 6.4 % at the join. This takes the larger of the
    two, which is the same pair except between Ra = 4.7 × 10⁶ and 10⁷, where
    it is on the turbulent branch early and at most 6.4 % above the textbook.
    It has no step, so the surface balance below has a root to find."""
    if skin_c <= room_c:
        return 0.0
    film_c = (skin_c + room_c) / 2.0
    ra = rayleigh(skin_c, room_c, length_m)
    nusselt = max(0.54 * ra ** 0.25, 0.15 * ra ** (1.0 / 3.0))
    return nusselt * air.k(film_c) / length_m


def h_radiation(skin_c: float, room_c: float, emissivity: float) -> float:
    """Linearised radiation to surroundings at room temperature, W/(m²·K):
    ε σ (T_s² + T_a²)(T_s + T_a), in kelvin. Exact, not an approximation:
    times (T_s − T_a) it is ε σ (T_s⁴ − T_a⁴)."""
    ts, ta = skin_c + air.KELVIN, room_c + air.KELVIN
    return emissivity * SIGMA * (ts * ts + ta * ta) * (ts + ta)


def loss_flux(surface: SurfaceSpec, skin_c: float, room_c: float) -> float:
    """W/m² leaving a skin at ``skin_c``: convection plus radiation."""
    if surface.orientation == "vertical":
        hc = h_vertical(skin_c, room_c, surface.length_m)
    elif surface.orientation == "up":
        hc = h_up(skin_c, room_c, surface.length_m)
    else:
        raise ValueError(f"unknown orientation {surface.orientation!r}")
    return (hc + h_radiation(skin_c, room_c, surface.emissivity)) * (skin_c - room_c)


def balance(surface: SurfaceSpec, coupling: float, coolant_c: float,
            skin_c: float, room_c: float) -> float:
    """Lemma 2's f: heat arriving at the skin less heat leaving it, W/m²."""
    return coupling * (coolant_c - skin_c) - loss_flux(surface, skin_c, room_c)


def solve_skin(surface: SurfaceSpec, coolant_c: float, room_c: float,
               coupling: Optional[float] = None) -> tuple[float, float]:
    """(skin °C, W/m²) for one surface.

    With no coupling the skin is at coolant temperature, the upper bound.
    Otherwise the one root of ``balance`` on [room, coolant], by bisection:
    the interval halves 40 times, which from any gap under 100 K is closer
    than 10⁻¹⁰ K."""
    if coolant_c <= room_c:
        return room_c, 0.0
    if coupling is None:
        return coolant_c, loss_flux(surface, coolant_c, room_c)
    if coupling <= 0:
        return room_c, 0.0
    lo, hi = room_c, coolant_c
    for _ in range(40):
        mid = (lo + hi) / 2.0
        if balance(surface, coupling, coolant_c, mid, room_c) > 0:
            lo = mid
        else:
            hi = mid
    skin = (lo + hi) / 2.0
    return skin, coupling * (coolant_c - skin)


def _coolant_c(surface: SurfaceSpec, supply_c: float, rise_c: float) -> float:
    if surface.coolant == "supply":
        return supply_c
    if surface.coolant == "return":
        return supply_c + rise_c
    if surface.coolant == "mean":
        return supply_c + rise_c / 2.0
    raise ValueError(f"unknown coolant {surface.coolant!r}")


def surface_watts(surfaces: tuple[SurfaceSpec, ...], case: RoomCase,
                  coolant_rise_c: float, loose: Optional[float] = None) -> float:
    """Total surface loss, W. A surface with its own coupling uses it; one
    with ``None`` is at the bound, or at ``loose`` when that is given."""
    total = 0.0
    for s in surfaces:
        coupling = s.coupling_w_per_m2k if s.coupling_w_per_m2k is not None else loose
        _, flux = solve_skin(s, _coolant_c(s, case.supply_c, coolant_rise_c),
                             case.room_c, coupling)
        total += flux * s.area_m2
    return total


# --- shelves and busbar ---------------------------------------------------------

def loss_coefficients(shelf: ShelfSpec) -> tuple[float, float, float]:
    """(a, b, c) of the loss curve, as fractions of the rating:
    loss / rated = a + b x + c x², x the load fraction.

    The three terms are the usual ones for a converter: a fixed draw (fans,
    control), a part in proportion to the load (switching, diode drops) and
    a resistive part. They are fixed by asking the curve to pass through the
    three (x, η) points, where the loss is x (1/η − 1). A flat efficiency is
    b alone."""
    curve = shelf.efficiency_curve
    if len(curve) == 1:
        return 0.0, 1.0 / curve[0][1] - 1.0, 0.0
    if len(curve) != 3:
        raise ValueError("an efficiency curve is one point or three")
    (x0, y0), (x1, y1), (x2, y2) = [(x, x * (1.0 / eta - 1.0)) for x, eta in curve]
    # Newton's divided differences, then expanded to powers of x.
    d01 = (y1 - y0) / (x1 - x0)
    d12 = (y2 - y1) / (x2 - x1)
    c = (d12 - d01) / (x2 - x0)
    b = d01 - c * (x0 + x1)
    a = y0 - b * x0 - c * x0 * x0
    return a, b, c


def shelf_loss(shelf: ShelfSpec, output_w: float) -> float:
    """Lemma 1: a converter delivering P at efficiency η dissipates
    P (1/η − 1), here as the loss curve at P. Nothing delivered, nothing
    lost: with no load on the busbar the shelves are taken to be off, as
    they are in the trace until the busbar is energised."""
    if output_w <= 0:
        return 0.0
    a, b, c = loss_coefficients(shelf)
    x = output_w / shelf.rated_w
    return shelf.rated_w * (a + b * x + c * x * x)


def shelf_efficiency(shelf: ShelfSpec, output_w: float) -> float:
    """Output over input at this output."""
    return output_w / (output_w + shelf_loss(shelf, output_w))


def busbar_factor(taps: int, feed: str = "end") -> float:
    """Lemma 3: the loss as a fraction of I²R for ``taps`` equal loads spaced
    evenly along the bar. End-fed it is (N+1)(2N+1)/(6N²), which falls to a
    third; fed from the middle each half carries half the current through
    half the resistance."""
    if feed == "end":
        n = taps
        return (n + 1) * (2 * n + 1) / (6.0 * n * n)
    if feed == "middle":
        if taps % 2:
            raise ValueError("a middle-fed bar needs an even number of taps")
        n = taps // 2
        return (n + 1) * (2 * n + 1) / (6.0 * n * n) / 4.0
    raise ValueError(f"unknown feed {feed!r}")


def busbar_loss(busbar: BusbarSpec, it_watts: float) -> float:
    """I²R along the bar, W, with the tray load drawn at the bar's voltage."""
    current = it_watts / busbar.volts
    return (current * current * busbar.resistance_uohm * 1e-6
            * busbar_factor(busbar.taps, busbar.feed))


# --- the ledger -----------------------------------------------------------------

def room_ledger(
    it_watts: float,
    flow_lpm: float,
    coolant_rise_c: float,
    case: RoomCase = DEFAULT_CASE,
    surfaces: Optional[tuple[SurfaceSpec, ...]] = None,
    shelf: ShelfSpec = DEFAULT_SHELF,
    busbar: BusbarSpec = DEFAULT_BUSBAR,
    loose: float = LOOSE_COUPLING_W_PER_M2K,
) -> RoomLedger:
    """The rack boundary for one step.

    The coolant is taken to be at the case's supply temperature whenever it
    is flowing, loaded or not, so a filled and idle rack already warms the
    room a little and that heat comes from the facility loop
    (``liquid_out`` is then negative). A dry rack loses nothing."""
    if shelf.cooling not in SHELF_COOLING:
        raise ValueError(f"unknown shelf cooling {shelf.cooling!r}")
    if surfaces is None:
        surfaces = rack_surfaces(case.position)

    bus = busbar_loss(busbar, it_watts)
    loss = shelf_loss(shelf, it_watts + bus)
    facility = it_watts + bus + loss

    if flow_lpm > 0:
        surf_high = surface_watts(surfaces, case, coolant_rise_c)
        surf_low = surface_watts(surfaces, case, coolant_rise_c, loose)
    else:
        surf_high = surf_low = 0.0

    air_low = loss if shelf.cooling == "air" else 0.0
    air_high = 0.0 if shelf.cooling == "liquid" else loss

    room_low = surf_low + bus + air_low
    room_high = surf_high + bus + air_high
    return RoomLedger(
        facility_watts=facility,
        shelf_loss_watts=loss,
        shelf_loss_air_low=air_low,
        shelf_loss_air_high=air_high,
        busbar_loss_watts=bus,
        surface_watts_low=surf_low,
        surface_watts_high=surf_high,
        room_watts_low=room_low,
        room_watts_high=room_high,
        liquid_out_watts_low=it_watts - surf_high + (loss - air_high),
        liquid_out_watts_high=it_watts - surf_low + (loss - air_low),
    )
