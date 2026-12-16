"""Every number the Pro Rugged 12 Tablet engine uses, with its unit and where
it came from.

A ``Constant`` is either *sourced* (``estimated=False``: the page it was read
on is named, with the date) or an *estimate* (``estimated=True``: a labelled
illustrative value, with the source that would settle it named). Nothing
here is a Dell figure unless the source says dell.com. The README carries
the same split in prose, and ``tests/test_engine.py`` checks that every
constant names a source.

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


DELL_UK = (
    "dell.com/en-uk Dell Pro Rugged 12 Tablet (RA02260) product page, "
    "read 2026-12-10"
)
STH = "ServeTheHome, Dell Pro Rugged 12 Tablet review, read 2026-12-10"
STORAGEREVIEW = "StorageReview, Dell Pro Rugged 10 and 12 review, read 2026-12-10"
INTEL_236V = "intel.com Core Ultra 5 236V specifications page, read 2026-12-10"

# --- Dell figures ------------------------------------------------------------

#: Box dimensions: 29.60 x 301.00 x 208.00 mm.
DEPTH_M = Constant(0.0296, "m", DELL_UK, False)
WIDTH_M = Constant(0.301, "m", DELL_UK, False)
HEIGHT_M = Constant(0.208, "m", DELL_UK, False)
#: Minimum weight, 1.31 kg (2.89 lb).
MASS_KG = Constant(1.31, "kg", DELL_UK, False)
#: Panel rating, 1,200 nits (cd/m²).
PANEL_MAX_NITS = Constant(1200.0, "cd/m²", DELL_UK, False)
#: One 2-cell 35.6 Wh battery, and a second 35.6 Wh battery as a listed option
#: (hot-swappable per ServeTheHome and StorageReview).
PACK_WH = Constant(35.6, "Wh", DELL_UK, False)
PACKS = 2

# --- Intel figures -----------------------------------------------------------

#: Core Ultra 5 236V: processor base power 17 W.
CPU_BASE_W = Constant(17.0, "W", INTEL_236V, False)
#: Maximum turbo power 37 W (not used for the sustained shift; shown in the anatomy).
CPU_TURBO_W = Constant(37.0, "W", INTEL_236V, False)
#: Minimum assured power 8 W: the floor the twin will not cut the processor below.
CPU_FLOOR_W = Constant(8.0, "W", INTEL_236V, False)
#: Max operating temperature 100 °C, used as the junction limit.
JUNCTION_LIMIT_C = Constant(100.0, "°C", INTEL_236V, False)
#: Performance-core base frequency 2.1 GHz.
BASE_CLOCK_GHZ = Constant(2.1, "GHz", INTEL_236V, False)

# --- Physics: exact ----------------------------------------------------------

#: Stefan-Boltzmann constant (CODATA, exact since the 2019 SI).
SIGMA = Constant(5.670374419e-8, "W/(m²·K⁴)", "CODATA 2018, exact in the SI", False)
KELVIN = 273.15

# --- Estimates (each names what would settle it) ------------------------------

#: Shell emissivity: dark painted or rubberised surfaces sit near 0.9.
EMISSIVITY = Constant(0.9, "1", "estimate; a heat-transfer text's emissivity table", True)
#: Solar absorptance of the sunlit face (glass over a dark panel and a dark bezel).
ABSORPTANCE = Constant(0.8, "1", "estimate; a measured absorptance of the face", True)
#: Effective convection coefficient in still cab air. It folds in the sealed
#: blower ServeTheHome describes, which moves heat to the shell from inside.
H_STILL = Constant(10.0, "W/(m²·K)", "estimate; natural convection is a few W/(m²·K), raised for the internal blower", True)
#: Outdoors with a light breeze.
H_BREEZE = Constant(15.0, "W/(m²·K)", "estimate; forced convection at about 2 m/s from a heat-transfer text", True)
#: Wet and windy: rain on the shell.
H_RAIN = Constant(30.0, "W/(m²·K)", "estimate; wetted surface in wind", True)
#: Hand-held skin limit for the shell.
SKIN_LIMIT_C = Constant(48.0, "°C", "estimate; the TS1-class figure commonly quoted for plastic touched over a minute (IEC 62368-1, table not read)", True)
#: Die to shell thermal resistance through the spreader and the blower loop.
R_DIE_SHELL = Constant(2.0, "K/W", "estimate; a teardown or a thermal test", True)
#: Shell heat capacity per kilogram, a mix of magnesium, plastic and cells.
SHELL_C = Constant(900.0, "J/(kg·K)", "estimate; mixed-material specific heat", True)
#: Panel system efficacy: lumens out of the panel per watt into the backlight.
PANEL_EFFICACY = Constant(22.0, "lm/W", "estimate; a high-brightness LCD panel's datasheet", True)
#: Active area of a 12-inch 16:10 panel (0.2585 x 0.1615 m).
PANEL_AREA_M2 = Constant(0.2585 * 0.1615, "m²", "computed from a 12.0-inch 16:10 diagonal (StorageReview gives 1920 x 1200)", False)
#: Total reflectance of the anti-glare front, as a fraction.
REFLECTANCE = Constant(0.018, "1", "estimate; a measured specular plus diffuse reflectance", True)
#: Native contrast ratio of the panel.
NATIVE_CONTRAST = Constant(1000.0, "1", "estimate; typical IPS panel datasheet", True)
#: Ambient contrast ratio a reader needs.
ACR_NEEDED = Constant(3.0, "1", "estimate; a commonly used legibility floor in display-readability work", True)
#: Brightness the worker sets indoors, whatever the light.
COMFORT_NITS = Constant(200.0, "cd/m²", "illustrative", True)
#: Processor power the field application asks for, sustained.
CPU_WANTED_W = Constant(12.0, "W", "illustrative workload", True)
#: Memory, SSD, radios and the rest of the platform.
PLATFORM_W = Constant(3.0, "W", "illustrative", True)


#: Clear sun arriving square-on to a surface, for the tilt control. The trace's
#: 500 W/m² as held is this sun met at 60 degrees, or a sun half as strong met
#: square-on; the engine cannot tell the two apart.
DIRECT_SUN_WM2 = Constant(1000.0, "W/m²", "estimate; clear-sky direct irradiance, to be settled by a pyranometer on the day", True)


def box_area_m2() -> float:
    """All six faces of the box."""
    d, w, h = DEPTH_M.value, WIDTH_M.value, HEIGHT_M.value
    return 2 * (w * h + w * d + h * d)


def face_area_m2() -> float:
    """The one face the sun lands on."""
    return WIDTH_M.value * HEIGHT_M.value


ALL = {name: value for name, value in dict(globals()).items() if isinstance(value, Constant)}

__all__ = ["Constant", "ALL", "box_area_m2", "face_area_m2"]
