"""100 parts of blue light: in the measured band, beside it, or not there any more.

The ledger always counts from an ordinary panel at full brightness, so the total
never moves. The ratio is the share of what is left that lies in the band.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BEST, DIMMED, LIMITS, ORDINARY, PLUS, YELLOW_LEAVES
from .leveling import L

ACT_PHASE = "move-the-blue"
ACT_TITLE = "Move the blue aside, and see what the certificate measures"
INTRO = L(
    novice="The white of a screen is mixed from red, green and blue light. There are certificates for monitors that send less of one narrow part of that blue. This twin shows what such a certificate measures: a share, and "
           "never an amount. It doesn't say what the light does to anybody.",
    standard="ComfortView Plus is a panel whose blue light lies less in the band from 415 to 455 nanometres and more beside it, so the page stays white. The certificate measures the ratio of the two. A ratio doesn't change with the "
             "brightness.",
    expert="Low-blue-light panel: 415 to 455 nm over 400 to 500 nm under 35%. A ratio, independent of luminance. No health claim is made here.")

PANELS = {"ordinary": ORDINARY, "ComfortView Plus": PLUS, "category 1": BEST}
#: The hills in the drawing: one square is 2.5 parts, one column 5 nanometres from 400 on. Drawn by hand, and summed by the tests.
PART = 2.5
COLUMNS, ROWS = 20, 8
IN_BAND = range(3, 11)
HILLS = {
    ("ordinary", False, False): (0, 0, 0, 0, 0, 1, 1, 2, 4, 6, 6, 6, 5, 3, 2, 1, 1, 1, 1, 0),
    ("ordinary", True, False): (0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 3, 3, 3, 2, 1, 1, 0, 0, 0, 0),
    ("ComfortView Plus", False, False): (0, 0, 0, 0, 0, 0, 1, 1, 2, 4, 6, 7, 6, 5, 3, 2, 1, 1, 1, 0),
    ("ComfortView Plus", False, True): (0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 4, 3, 2, 2, 1, 1, 0, 0, 0),
    ("category 1", False, False): (0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 4, 7, 7, 6, 5, 3, 2, 1, 1, 0),
}


def parts(ratio: float, left: float = 1.0) -> tuple[float, float, float]:
    """In the band, beside it, gone, when a panel of this ratio keeps ``left`` of its blue."""
    inside = round(ratio * left, 2)
    beside = round((100 - ratio) * left, 2)
    return inside, beside, round(100 - inside - beside, 2)


def ratio_of(inside: float, beside: float) -> float:
    return round(100 * inside / (inside + beside), 1)


def category(ratio: float) -> int:
    """The category whose upper limit the ratio keeps."""
    return next(c for c, most in LIMITS.items() if ratio <= most)


def book(inside: float, beside: float, gone: float):
    return ledger("Where the blue light is", "parts", [("Inside the band", inside), ("Beside the band", beside), ("Not there any more", gone)], "Blue of an ordinary panel at full brightness", "illustrative")


def hill(shape: tuple[int, ...]):
    """The columns as squares, top row first: yellow in the band, blue beside it, empty elsewhere."""
    return [("off" if height < ROWS - row else "on" if col in IN_BAND else "second", 1) for row in range(ROWS) for col, height in enumerate(shape)]


def _step(label: str, when: str, panel: str, prose: dict[str, str], *, yellow: bool = False, dim: bool = False, hold: int = 3) -> dict:
    left = (YELLOW_LEAVES if yellow else 1.0) * (DIMMED if dim else 1.0)
    inside, beside, gone = parts(PANELS[panel], left)
    ratio = ratio_of(inside, beside)
    level = category(ratio)
    page = "yellowish" if yellow else "white, darker" if dim else "white"
    looks = [
        look("panel", panel, tone="on"),
        look("yellow", "on" if yellow else "off" if panel == "ordinary" else "not there", tone="warn" if yellow else "off"),
        look("brightness", "half" if dim else "full", tone="on", fill=DIMMED if dim else 1.0),
        look("page", page, tone="warn" if yellow else "good"),
        look("spectrum", f"{inside:g} in the band, {beside:g} beside it", tone="on", cells=hill(HILLS[panel, yellow, dim])),
        look("below", tone="second"), look("band", tone="on"), look("above", tone="second"),
        look("amount", f"{inside:g} parts", tone="on", fill=inside / 100),
        look("ratio", f"{ratio:g}%", tone="on", fill=ratio / 100),
        look("certificate", f"category {level}", tone="good"),
    ]
    lines = [line("page", "spectrum", tone="on"), line("ratio", "certificate", tone="good")]
    lit = ["panel", "page", "spectrum", "amount", "ratio", "certificate", *(["yellow"] if yellow else []), *(["brightness"] if dim else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(inside, beside, gone),
                readouts=[readout("the page", page), readout("the ratio", f"{ratio:g}%"), readout("in the band", f"{inside:g} parts")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A white page, taken apart", dict(
            novice="A screen shows a white page. If you send its light through a glass wedge, it spreads out into colours. The drawing on the right shows only the blue ones, from violet-blue on the left to blue-green on the right. The "
                   "higher the hill, the more light of that blue.",
            standard="The light of a white page is spread into its colours. The drawing shows the blue part, 400 to 500 nanometres, with more light where the hill is higher.",
            expert="Blue region of the panel's white spectrum, 400 to 500 nm."),
             when="a white page", lit=["page", "spectrum"],
             looks=[look("page", "white", tone="good"), look("spectrum", "100 parts of blue", tone="second", cells=[("second" if t != "off" else t, n) for t, n in hill(HILLS["ordinary", False, False])])],
             lines=[line("page", "spectrum")]),
        step(L, SETUP, "One narrow band and one fraction", dict(
            novice="Those who give the certificate look at a narrow band inside the blue, drawn here in yellow so that it stands out. They divide the light in this band by all the blue. If it is less than half, the monitor gets the "
                   "lowest grade, and there are two better ones.",
            standard="The band goes from 415 to 455 nanometres and is drawn in yellow. The ratio is the light in it divided by all the blue. Under 50% is category 3, under 35% category 2 and under 20% category 1.",
            expert="Ratio = 415–455 nm over 400–500 nm. Categories at 50, 35 and 20%."),
             when="in the laboratory", lit=["below", "band", "above", "ratio", "certificate"],
             looks=[look("below", tone="second"), look("band", tone="on"), look("above", tone="second"), look("ratio", "yellow / all", tone="on"), look("certificate", "3 categories", tone="good")],
             lines=[line("ratio", "certificate", tone="good")]),
        _step("An ordinary panel", "first monitor", "ordinary", dict(
            novice="The first monitor has half of its blue inside the band and half beside it. The page is white. It just about gets the lowest grade.",
            standard="An ordinary panel at the limit of category 3: 50 of 100 parts lie in the band. The page is white.",
            expert="50% ratio, category 3 limit, native white point.")),
        _step("The yellow setting", "same monitor, menu", "ordinary", dict(
            novice="Older monitors have a setting for this. It turns the blue down, all of it alike. Half as much is left in the band. But a page without its blue is yellow, like an old newspaper, and people who work with "
                   "colours soon turn it off again. The ratio hasn't moved at all.",
            standard="The older menu setting turns down all the blue. The band is down to 25 parts and the page has turned yellowish. The ratio is still 50%, because both sides shrank alike. Many people switch it off again.",
            expert="Blue gain halved: 25 parts in band, warm cast, ratio unchanged if attenuation is flat."), yellow=True),
        _step("The blue steps aside", "second monitor", "ComfortView Plus", dict(
            novice="The second monitor has other lamps behind its glass. Its hill stands a little further to the right. 15 parts have left the yellow band, and they are still there, as blue light beside it. The page is as white as "
                   "before and as bright as before. Nobody can see it, and so nobody turns it off.",
            standard="ComfortView Plus is built into the panel. 15 parts have moved out of the band and are still blue, so the page stays white and just as bright. The ratio falls to 35%, category 2. There is nothing to "
                     "switch on or off.",
            expert="Shifted blue emitter: 35 in band, 65 beside, total unchanged. Ratio 35%, white point kept."), hold=5),
        _step("A panel of the best category", "third monitor", "category 1", dict(
            novice="It can be taken further. In the best category no more than a fifth of the blue lies in the band. The page is still white.",
            standard="Category 1 allows at most 20% in the band. 80 parts lie beside it, and the page stays white.",
            expert="Category 1: ratio at most 20%.")),
        _step("The second monitor at half brightness", "second monitor, evening", "ComfortView Plus", dict(
            novice="Now somebody turns the second monitor down to half its brightness. 17.5 parts are left in the band, fewer than in the best panel at full brightness. The ratio says 35% as before, and the certificate wouldn't "
                   "notice. It measures how the blue is mixed. How much light comes off the screen is up to the person in front of it.",
            standard="At half the brightness the same panel sends 17.5 parts in the band, less than the category 1 panel at full brightness. The ratio stays at 35%. The certificate rates the mix and is blind to the amount.",
            expert="50% luminance: 17.5 in band, below the category 1 panel's 20. Ratio invariant at 35%."), dim=True, hold=4),
    ])


def _answer(panel: str, left: float):
    ratio = PANELS[panel]
    inside, beside, gone = parts(ratio, left)
    name = {"ordinary": "An ordinary panel", "ComfortView Plus": "A panel with ComfortView Plus", "category 1": "A category 1 panel"}[panel]
    said = f"{name} at {100 * left:.0f}% brightness has {inside:g} parts in the band, and its ratio is {ratio}% at any brightness."
    return book(inside, beside, gone), said, "good" if inside <= BEST else "on"


WHAT_IF = what_if(
    "Choose a panel and turn it down",
    L(novice="Choose a monitor and how bright it is. See when an ordinary monitor has less in the yellow band than the best one, and watch what the ratio does.",
      standard="Choose the panel and the brightness. An ordinary panel at 40% brightness has as much in the band as a category 1 panel at full brightness, and its ratio is still 50%.",
      expert="In-band amount is ratio times luminance. The ratio ignores the second factor."),
    [("panel", "Panel", [("ordinary, 50%", "ordinary"), ("ComfortView Plus, 35%", "ComfortView Plus"), ("category 1, 20%", "category 1")], 1),
     ("left", "Brightness", [(f"{p}%", p / 100) for p in (100, 80, 60, 50, 40, 20)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Inside the band, and what is measured",
    second="Blue beside the band",
    good="A white page, or the certificate",
    warn="The page has turned yellow",
    off="No light there, or switched off",
    ledger={"Inside the band": "on", "Beside the band": "second", "Not there any more": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
