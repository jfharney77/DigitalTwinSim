"""ComfortView Plus drawn: a monitor on the left, its blue light spread out on the right, and what is measured below."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import COLUMNS, ROWS
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: The spectrum's columns are 3 units wide from here on, and the three blocks under it follow them.
_X = 36.6

REGIONS = [
    _r("panel", "panel", "The panel", (2, 2, 28, 10), dict(
        novice="The part of the monitor that makes the light. What it is made of decides where its blue lies, and no menu can change that.",
        standard="The panel with the lamps behind it. ComfortView Plus is built in here and is on from the start.",
        expert="LCD module and backlight. The blue emitter sets the spectrum.")),
    _r("yellow", "slider", "Yellow setting", (2, 15, 13, 12), dict(
        novice="An older setting in the menu. It turns the blue down, and the page goes yellow. Monitors with ComfortView Plus don't have it.",
        standard="The older ComfortView in the menu of other monitors. It lowers all the blue. Dell's guide says that monitors with ComfortView Plus don't offer it.",
        expert="Legacy ComfortView preset. Absent on Plus models.")),
    _r("brightness", "slider", "Brightness", (17, 15, 13, 12), dict(
        novice="The oldest control of all. It turns all the light down and leaves the colours as they are.",
        standard="Lowers all the light alike. The page gets darker and stays white.",
        expert="Luminance control. Spectrum shape taken as unchanged."), gauge="up"),
    _r("page", "page", "The page on the screen", (2, 30, 28, 23), dict(
        novice="A white page, as you see it. It is the test that everybody can make: does it still look white?",
        standard="What somebody in front of the monitor sees. If the page turns yellowish, people switch the setting off.",
        expert="Perceived white of a blank page.")),
    _r("spectrum", "light", "Its blue light, spread out by colour", (36, 2, 61.2, 29), dict(
        novice="The blue part of the light, sorted by its kind. Each square is a small amount of light. Yellow squares lie inside the band that is measured, blue ones beside it. All of it is blue light in truth.",
        standard="Blue light by wavelength, 5 nanometres to a column and 2.5 parts to a square. Yellow marks the band and not the colour of the light. The shape is drawn by hand and isn't a measurement.",
        expert="400–500 nm, 5 nm bins, 2.5 parts per cell. Illustrative shapes."), grid=[COLUMNS, ROWS]),
    _r("below", "scale", "400 to 415", (_X, 32.5, 8.7, 6), dict(
        novice="The first bit of blue, next to violet. It isn't in the band.",
        standard="400 to 415 nanometres, beside the band. It counts only in the lower half of the fraction.", expert="Denominator only.")),
    _r("band", "scale", "The band: 415 to 455 nanometres", (_X + 9.15, 32.5, 23.7, 6), dict(
        novice="The narrow strip that the certificate looks at. A nanometre is a very small unit of length, and light of each colour has its own.",
        standard="The band whose light is measured. Dell's guide ends it at 455 nanometres, and TÜV Rheinland's own page at 460.",
        expert="Numerator: 415–455 nm in Dell's guide, 415–460 on TÜV's page.")),
    _r("above", "scale", "455 to 500 nanometres", (_X + 33.15, 32.5, 26.85, 6), dict(
        novice="The rest of the blue, towards green. This is where the blue of the better panels has gone.",
        standard="455 to 500 nanometres, beside the band. The light that left the band is here, and it is still blue.", expert="Denominator only; destination of the shift.")),
    _r("amount", "measure", "In the band: the amount", (36, 43, 18, 10), dict(
        novice="How much light there really is in the band. The certificate doesn't ask for it.",
        standard="The light in the band, in parts of an ordinary panel's blue. No line leads from here to the certificate.",
        expert="Absolute in-band emission. Not certified."), gauge="right"),
    _r("ratio", "measure", "The ratio", (58, 43, 16, 10), dict(
        novice="The light in the band divided by all the blue. If both are cut in half, the result stays the same.",
        standard="The band's share of all the blue. It doesn't change if all the light gets weaker.", expert="In-band over total blue."), gauge="right"),
    _r("certificate", "stamp", "Certificate", (80, 43, 17.2, 10), dict(
        novice="A stamp from a testing company, TÜV Rheinland. It has three grades, and it looks at the ratio.",
        standard="TÜV Rheinland's category, given for the ratio at the monitor's default settings. The newer star rating asks for more, such as faster pictures.",
        expert="TÜV Rheinland hardware LBL category, default settings.")),
]

ANATOMY = IdeaAnatomy(
    id="comfortview-plus", name="Dell ComfortView Plus", tagline="A monitor panel whose blue light lies a little to one side, and a certificate that measures a share",
    height=55, left_caption="The monitor", right_caption="Yellow: inside the measured band. Blue: beside it",
    kind_labels={"panel": "panel", "slider": "controls", "page": "what one sees", "light": "blue light by colour", "scale": "the band and its sides", "measure": "what can be measured", "stamp": "certificate"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="The white on a screen contains blue light. For one narrow part of that blue there is a certificate, and a monitor gets it if only a small share of its blue lies there. The old way to reduce this light was a setting that "
               "made the page yellow. ComfortView Plus does it inside the monitor: the blue lies a little to one side, the page stays white, and there is nothing to turn on. The certificate looks at the share. How bright the "
               "monitor is, it doesn't ask. This page explains the measurement and says nothing about health.",
        plain="A monitor whose blue light lies mostly outside one narrow band, so that the page stays white. The certificate measures the share in that band, whatever the brightness. This page makes no statement about health.",
        standard="ComfortView Plus is a panel with less of its blue light in the band from 415 to 455 nanometres: under 35%, where an ordinary low blue light panel has under 50%. The blue is moved and not turned down, so the page stays white. "
                 "What is certified is a ratio, which is the same at every brightness. What the light does to anybody is outside this twin.",
        technical="Hardware low blue light: the 415–455 nm share of 400–500 nm falls from under 50% to under 35% (category 2) with the white point kept. Certified at default settings. Ratio is luminance-independent. No health claim.",
        expert="Shifted blue emitter, ratio < 35%, TÜV category 2 or four stars. Measures mix, not dose of light."),
    stats=[Stat(label="The band", value="415 to 455 nm of 400 to 500 nm"), Stat(label="Ratio", value="under 35%, category 2"), Stat(label="Without it", value="under 50%, category 3"), Stat(label="Best category", value="under 20%"),
           Stat(label="Turned on", value="from the start, nothing to set"), Stat(label="Certified at", value="default settings")],
)
