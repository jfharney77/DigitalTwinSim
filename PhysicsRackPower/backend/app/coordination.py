"""Which breaker opens on a short (DCI-389). Pure; plain numbers only.

Two breakers in series: the PDU's phase breaker (the branch) and the breaker
that feeds the PDU (the feed). A short on one cord draws

    I_f = U0 / (Z_source + Z_cable),   Z_cable = 2 L rho / A

through both. Each breaker's magnetic release has a band, in multiples of its
rating, set by its curve letter: it does not trip instantly below the band's
lower edge, it may anywhere inside the band, and it is sure to above the
upper edge.

Current selectivity, the only kind claimed here: below

    I_s = lower edge of the feed's band x the feed's rating

the feed cannot trip instantly, so the branch alone clears the fault. At or
above I_s the feed may open too. Makers' selectivity tables, which compare
let-through energy, often give better limits than this; none was read, so
none is claimed.

What is sourced and what is an estimate:

* The band multiples are IEC 60898-1's, as ABB's technical article gives
  them (read 2026-12-18): B 3 to 5, C 5 to 10, D 10 to 20 times rating.
* Copper's resistivity is the annealed-copper figure, 1.72e-8 ohm metre at
  20 degC (Wikipedia's table, read 2026-12-18). A warm cable has more
  resistance and so a smaller fault current.
* Source impedance, cable length and cable size are the scenario's, and
  their defaults are estimates.
"""

from __future__ import annotations

from typing import Literal, NamedTuple

Curve = Literal["B", "C", "D"]
Trip = Literal["sure", "may", "no"]

BANDS_URL = "https://library.e.abb.com/public/b5acf03b2a1f42e3b08ed2fc27672c30/What%20you%20need%20to%20know%20about%20MCB%20trip%20curves.pdf"  # noqa: E501
RESISTIVITY_URL = "https://en.wikipedia.org/wiki/Electrical_resistivity_and_conductivity"

#: Instantaneous tripping bands, multiples of rated current (lower, upper).
BANDS: dict[str, tuple[float, float]] = {
    "B": (3.0, 5.0),
    "C": (5.0, 10.0),
    "D": (10.0, 20.0),
}

#: Annealed copper at 20 degC, in ohm mm^2 per metre (1.72e-8 ohm metre).
COPPER_OHM_MM2_PER_M = 0.0172

#: The scenario defaults, all estimates.
DEFAULT_SOURCE_OHM = 0.35
DEFAULT_WHIP_LENGTH_M = 3.0
DEFAULT_WHIP_MM2 = 2.5


class Device(NamedTuple):
    curve: str
    amps: float

    @property
    def name(self) -> str:
        return f"{self.curve}{self.amps:g}"


def band(curve: str) -> tuple[float, float]:
    if curve not in BANDS:
        raise ValueError(f"unknown curve {curve!r}")
    return BANDS[curve]


def band_amps(device: Device) -> tuple[float, float]:
    """The device's instantaneous band in amps: (may trip from, sure above)."""
    lo, hi = band(device.curve)
    return lo * device.amps, hi * device.amps


def cable_ohm(length_m: float, area_mm2: float,
              rho: float = COPPER_OHM_MM2_PER_M) -> float:
    """Out and back along ``length_m`` of copper of ``area_mm2``."""
    if area_mm2 <= 0 or length_m < 0:
        raise ValueError("a cable needs a positive cross-section and a length")
    return 2.0 * length_m * rho / area_mm2


def fault_current(u0: float, z_src: float, length_m: float, area_mm2: float) -> float:
    """Bolted line-to-neutral fault at the end of the cable, in amps."""
    z = z_src + cable_ohm(length_m, area_mm2)
    if z <= 0:
        raise ValueError("the fault loop needs some impedance")
    return u0 / z


def trip(device: Device, amps: float) -> Trip:
    """Whether the magnetic release opens at ``amps``: below the band no, in
    the band maybe, at or above its upper edge for sure."""
    lo, hi = band_amps(device)
    if amps >= hi:
        return "sure"
    if amps >= lo:
        return "may"
    return "no"


def selectivity_limit(up: Device) -> float:
    """The largest fault current the feed is certain not to trip on
    instantly: the lower edge of its band."""
    return band_amps(up)[0]


def source_ohm_for_limit(u0: float, up: Device) -> float:
    """Total loop impedance at which the fault equals the selectivity limit.
    A weaker source than this (more ohms) is selective."""
    return u0 / selectivity_limit(up)


class Outcome(NamedTuple):
    fault_amps: float
    branch_trip: Trip
    feed_trip: Trip
    limit_amps: float
    selective: bool      # only the branch opens
    feed_opens: bool     # as played: the worse case where it is not certain
    worst_case: bool     # the feed's opening is a maybe, played as yes
    reason: str


def outcome(down: Device, up: Device, i_f: float) -> Outcome:
    """Who opens when ``i_f`` flows through ``down`` under ``up``.

    The branch always clears the fault in the end (magnetically, or by its
    thermal release when the fault is below its band). The feed opens with
    it when the fault reaches the feed's band. Inside the band that is a
    maybe, and the worse case is played. A feed no larger than the branch
    cannot be relied on to wait for it either way, so that is played as
    opening too.
    """
    b, f = trip(down, i_f), trip(up, i_f)
    limit = selectivity_limit(up)
    if up.amps <= down.amps:
        return Outcome(i_f, b, f, limit, False, True, f != "sure",
                       "the feed is no larger than the branch, so nothing makes it wait")
    if f == "no":
        return Outcome(i_f, b, f, limit, True, False, False,
                       "the fault is below the feed's band, so only the branch opens")
    if f == "may":
        return Outcome(i_f, b, f, limit, False, True, True,
                       "the fault is inside the feed's band: it may open, and the "
                       "worse case is played")
    return Outcome(i_f, b, f, limit, False, True, False,
                   "the fault is above the feed's band: both open")
