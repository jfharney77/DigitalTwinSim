"""Every number the Pro 7 Webcam engine uses, with its unit and where it came
from.

A ``Constant`` is either *sourced* (``estimated=False``: the page it was read
on is named, with the date), *exact* (derived from SI definitions, source
says how), or an *estimate* (``estimated=True``: a labelled illustrative
value that Dell does not publish). The sensor's size, pixel pitch, quantum
efficiency and read noise are **not published by Dell**; the twin's values
are illustrative, and the lux thresholds move with them while the ratios
between modes do not.

Pure module: no imports beyond ``dataclasses``.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Constant:
    value: float
    unit: str
    source: str
    estimated: bool


DELL_US = "dell.com/en-us Dell Pro 7 Webcam 4K (WB726) product page, read 2026-12-10"
NOT_PUBLISHED = "not published by Dell; illustrative value from DCI-092, labelled as such"

# Anti Flicker needs no constant here: the period is 1 / (2 f). Dell's user's
# guide for the WB726 (Rev. A00, April 2026) names the setting (DDPM > Color
# and Image, a toggle and a 50Hz / 60Hz choice); it was read on 2026-12-12
# from a reseller's copy:
# https://cdn.iceshop.nl/objects/mmo_148400045_1783011706_5326_3731819.pdf
# The guide gives no default and says nothing about detecting the mains
# frequency or about exposure times. "Off by default" and "whole flicker
# periods only" are the twin's model.

# --- Dell figures ------------------------------------------------------------

#: Maximum aperture f/2.0.
F_NUMBER = Constant(2.0, "1", DELL_US, False)
#: Field of view 90 degrees.
FOV_DEG = Constant(90.0, "deg", DELL_US, False)
#: Maximum resolution 3840 x 2160 at 60 fps.
MAX_WIDTH_PX = Constant(3840.0, "px", DELL_US, False)
MAX_HEIGHT_PX = Constant(2160.0, "px", DELL_US, False)
MAX_FPS = Constant(60.0, "1/s", DELL_US, False)

# --- Exact -------------------------------------------------------------------

#: Photons per second per square metre per lux at 555 nm: (1/683) W/m^2 per
#: lux divided by hc/lambda = 3.579e-19 J. Broadband white light gives more
#: photons per lux, so this is the conservative end.
PHOTONS_PER_LUX = Constant(
    4.09e15, "1/(s*m^2*lx)",
    "exact for 555 nm: (1/683 W/m^2 per lx) / (h*c/555 nm); conservative for white light",
    False,
)

# --- Not published by Dell (illustrative) ------------------------------------

#: Pixel pitch, a 4K sensor of roughly 1/2.5-inch class.
PIXEL_PITCH_M = Constant(1.45e-6, "m", NOT_PUBLISHED, True)
#: Quantum efficiency.
QE = Constant(0.7, "1", NOT_PUBLISHED, True)
#: Read noise per sensor pixel.
READ_NOISE_E = Constant(2.0, "e-", NOT_PUBLISHED, True)
#: Lens transmission.
LENS_T = Constant(0.9, "1", NOT_PUBLISHED, True)
#: Reflectance of the face.
FACE_REFLECTANCE = Constant(0.25, "1", "illustrative (a typical skin reflectance), labelled", True)
#: What auto exposure aims for per sensor pixel before it stops lengthening
#: the exposure; below it the exposure is the frame time and gain makes up
#: the rest.
AE_TARGET_E = Constant(1000.0, "e-", NOT_PUBLISHED, True)
#: The DOL-HDR long exposure's share of the frame time.
HDR_LONG_SHARE = Constant(0.5, "1", "twin's assumption: Dell does not publish the DOL-HDR timing", True)

# --- The room (illustrative) -------------------------------------------------

#: Sunset on the face: 400 lux at the start of the call, 15 lux at the end.
ROOM_START_LUX = Constant(400.0, "lx", "illustrative room, labelled", True)
ROOM_END_LUX = Constant(15.0, "lx", "illustrative room, labelled", True)
#: A desk lamp switched on adds this much on the face.
LAMP_LUX = Constant(200.0, "lx", "illustrative lamp, labelled", True)
#: The call lasts an hour.
CALL_MINUTES = Constant(60.0, "min", "illustrative call, labelled", True)


def pixel_area_m2() -> float:
    return PIXEL_PITCH_M.value ** 2


ALL = {
    name: value
    for name, value in dict(globals()).items()
    if isinstance(value, Constant)
}
