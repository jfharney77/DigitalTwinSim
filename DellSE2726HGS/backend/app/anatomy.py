"""One point of the screen, enormous, with the clock it runs against and what the eye makes of it.

The point is a gauge: how full it is says how far the crystal has turned when
the next picture comes. The field at the right has a cell for each of the 240
pictures of one second.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("computer", "source", "Computer", (2, 2, 17, 15), dict(
        novice="The computer or game console that draws the pictures and sends them over the cable. It decides how many come in a second, up to the 240 that this monitor can show.",
        standard="The source, over HDMI or DisplayPort. Both can carry 240 pictures a second at this monitor's 1,920 × 1,080. The sockets are not the limit here.",
        expert="Source: 2 × HDMI or DP 1.4, FHD at up to 240 Hz on each.")),
    _r("menu", "menu", "Response Time", (2, 21, 17, 34), dict(
        novice="A page in the monitor's own menu, reached with the buttons on the monitor. It has three settings. They differ in how hard the drops of crystal are pushed.",
        standard="The Response Time entry in the monitor's menu, with three settings. A quicker one drives the crystals with a stronger push.",
        expert="OSD Response Time: overdrive level.")),
    _r("fast", "setting", "Fast", (3.5, 24.5, 14, 8.5), dict(
        novice="The gentlest of the three, whatever its name says. A point needs five thousandths of a second to turn.",
        standard="The gentlest setting: 5 ms from grey to grey. The name promises more than it does at 240 Hz.",
        expert="Least overdrive, 5 ms GtG."), parent="menu"),
    _r("super-fast", "setting", "Super Fast", (3.5, 35, 14, 8.5), dict(
        novice="The one in the middle. The drops are pushed harder, and a point turns in three thousandths of a second.",
        standard="The middle setting: 3 ms from grey to grey, which fits into a picture at 240 Hz.",
        expert="Medium overdrive, 3 ms GtG."), parent="menu"),
    _r("extreme", "setting", "Extreme", (3.5, 45.5, 14, 8.5), dict(
        novice="The hardest push. A point turns in one thousandth of a second, and in half of that at the very best. Dell warns that it can leave small marks in the picture.",
        standard="The hardest push: 1 ms, and 0.5 ms as the least it ever reaches. Dell's guide says that it may cause minor visual artifacts.",
        expert="Max overdrive, 1 ms GtG, 0.5 ms minimum. Artifacts possible."), parent="menu"),
    _r("point", "crystal", "One point, from dark to light", (25, 2, 20, 41), dict(
        novice="One of the two million points of the screen, drawn enormous. The filled part shows how far the drop of crystal has turned when the next picture arrives. If the box isn't full, the "
               "picture was never finished.",
        standard="One point of the screen, enlarged. The filled part is how far the crystal gets before the next picture, at an even speed. Orange means that it doesn't arrive, or that it "
                 "swings past.",
        expert="One pixel's transition reached at frame end, linear model. Orange: unsettled or overshoot."), gauge="up"),
    _r("backlight", "light", "Light behind the glass", (25, 47, 20, 8), dict(
        novice="A lamp behind the whole screen that never goes out. The points don't shine by themselves. They only let this light through or hold it back.",
        standard="An LED light along the edge that shines through the whole panel all the time. The crystals only let it through or block it.",
        expert="Edge-lit LED backlight, 300 cd/m² typical.")),
    _r("picture-time", "clock", "Turning time in one picture's time", (51, 2, 47, 11), dict(
        novice="Not a part. The whole bar is the time one picture has before the next one comes. The filled part is the time a point needs for turning. When the bar is full, there is nothing left "
               "for standing still.",
        standard="Drawn here, not a part. The bar is the life of one picture, and the filled part is what a point spends turning. Full means that the next picture comes too soon.",
        expert="GtG as a share of frame time. Not hardware."), gauge="right"),
    _r("pictures", "pictures", "The pictures of one second", (51, 17, 47, 21), dict(
        novice="One small square for each picture that is shown in a second. Green ones were finished before the next came. Orange ones were not.",
        standard="A square for each of the 240 pictures in a second. Green were complete for at least a moment, orange never.",
        expert="Frames per second, 240 cells. Green settled, orange not."), grid=[40, 6]),
    _r("eye", "eye", "A ball moving to the right, as the eye sees it", (51, 42, 47, 13), dict(
        novice="What it looks like. A ball flies across the screen from left to right. If the points are late, a shadow follows it. If they are pushed too hard, a bright line "
               "appears along its edge.",
        standard="What the viewer notices on something that moves: a shadow behind it when points are late, a bright seam when they overshoot. The words are ours, not measurements.",
        expert="Trailing against inverse ghosting on a moving edge. Qualitative.")),
    _r("shadow", "mark", "Shadow behind it", (52.5, 45.5, 15, 8.5), dict(
        novice="The place where the ball was a moment ago, not yet cleared. It comes from points that are still on their way.",
        standard="Points that haven't finished leaving the ball's last place show as a shadow behind it.",
        expert="Trailing from slow transitions."), parent="eye"),
    _r("ball", "ball", "The ball", (69.5, 45.5, 10, 8.5), dict(
        novice="The thing that is moving, for example a ball in a game.",
        standard="Something that moves across the screen.",
        expert="Moving target."), parent="eye"),
    _r("seam", "mark", "Bright seam", (81.5, 45.5, 15, 8.5), dict(
        novice="A thin line that is brighter than it should be. It comes from drops that were pushed so hard that they went past the right place.",
        standard="Points that swung past their mark show for a moment as a bright line along the ball's edge.",
        expert="Overshoot, inverse ghosting."), parent="eye"),
]

ANATOMY = IdeaAnatomy(
    id="se2726hgs", name="Dell 27 240Hz Monitor SE2726HGS", tagline="A 27-inch gaming monitor for a small budget",
    height=57, left_caption="What is sent and what is set", right_caption="What is seen",
    kind_labels={"source": "computer", "menu": "the monitor's menu", "setting": "a setting", "crystal": "one point", "light": "the light", "clock": "a clock, not a part",
                 "pictures": "pictures", "eye": "what the eye sees", "mark": "marks in the picture", "ball": "something that moves"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a monitor for games. It shows 240 new pictures every second, so things that move look smooth. Each point of the screen is a drop of liquid crystal, and it has to turn "
               "before the point has the right brightness. A picture lasts a little more than four thousandths of a second. In the gentlest setting, the one called Fast, turning takes five. So the "
               "next picture always comes before the last one is finished. The menu has two quicker settings. They push the drops harder, and at the hardest push they swing too far.",
        plain="A monitor for games with 240 pictures a second. In the setting called Fast, a point of the screen needs longer to change than a picture lasts, so no picture is ever finished. Quicker "
              "settings cure that, and the quickest leaves a bright edge.",
        standard="The SE2726HGS is a 27-inch Full HD monitor that shows a new picture every 4.17 ms. Its menu has three settings for how hard the liquid crystal is pushed. In Fast a point needs "
                 "5 ms to turn, so at 240 Hz it is never done when the next picture comes. Super Fast needs 3 ms and Extreme 1, and Extreme can swing past the mark and leave a bright seam.",
        technical="FHD IPS at 240 Hz, 4.17 ms a frame. GtG is given as 5, 3 and 1 ms for three overdrive levels, with 0.5 ms as Extreme's minimum. Fast can't settle above 200 Hz.",
        expert="27-inch FHD IPS, 240 Hz, 5 / 3 / 1 (0.5 min) ms GtG. Fast unsettled above 200 Hz; Extreme overshoots."),
    stats=[Stat(label="Screen", value="27 inches, 1,920 × 1,080, IPS"), Stat(label="Pictures a second", value="up to 240"), Stat(label="Time for one picture", value="4.17 ms"),
           Stat(label="Fast, Super Fast, Extreme", value="5, 3 and 1 ms"), Stat(label="Shortest time in Extreme", value="0.5 ms"), Stat(label="Sockets", value="2 × HDMI, 1 × DisplayPort 1.4"),
           Stat(label="Price", value="$169.99, seen in December 2026")],
)
