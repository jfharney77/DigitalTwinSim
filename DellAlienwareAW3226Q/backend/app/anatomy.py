"""The two screens as one second of places for a picture, with the graphics card between them.

Both grids are fifteen places wide, so the same picture has the same place in each.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("this-screen", "display", "This screen, AW3226Q", (2, 2, 34, 30.8), dict(
        novice="The monitor this page is about, drawn as one second of time. Each square is a chance to show a new picture, and there are 165. A yellow square is a picture that was "
               "shown. An empty one had nothing new.",
        standard="The AW3226Q: 31.5 inches, 3840 by 2160 dots, up to 165 new pictures a second. The 165 squares are one second, and yellow ones were used.",
        expert="AW3226Q, 31.5-inch 4K OLED, 165 Hz. One cell per refresh."), grid=[15, 11]),
    _r("beyond", "nothing", "Places it doesn't have", (2, 34.1, 34, 9.9), dict(
        novice="The 75 squares that the dearer screen has and this one doesn't. They are grey while nobody misses them. Blue ones are pictures that the computer made and this screen "
               "couldn't show. It is drawn here and isn't a part.",
        standard="The gap between 165 and 240, drawn here and not a part. Grey: no picture was there to show. Blue: a picture this screen left out.",
        expert="Refreshes 166 to 240. Blue: rendered frames dropped here."), grid=[15, 5]),
    _r("fast-screen", "display", "Faster screen, AW3225QF", (64, 2, 34, 42), dict(
        novice="A dearer monitor of the same size from the same maker, also drawn as one second. It has 240 squares. Blue ones are pictures that only this screen shows.",
        standard="Dell's AW3225QF: also 32-inch 4K, curved, up to 240 pictures a second. It stands here for comparison. Blue squares are pictures only it shows.",
        expert="AW3225QF, 32-inch 4K QD-OLED, 240 Hz, for comparison."), grid=[15, 16]),
    _r("game", "work", "What is running", (42, 2, 16, 10), dict(
        novice="The program that wants pictures: a letter, a game or a film. A rich game takes much longer to draw than a simple one.",
        standard="The game or program. It decides how much work one picture is, and so how many there are.",
        expert="The workload that sets frame time.")),
    _r("card", "gpu", "Graphics card", (42, 17, 16, 12), dict(
        novice="The part of the computer that draws. The bar fills with the number of pictures it makes in a second. It sends the same ones to whichever screen is connected.",
        standard="The part that draws every picture, here an RTX 5080. The bar shows pictures a second, full at 240.",
        expert="RTX 5080 class GPU. Gauge: fps, full scale 240."), gauge="up"),
    _r("tricks", "software", "The card's tricks", (42, 34, 16, 10), dict(
        novice="Ways to get more pictures out of the same card: draw them smaller and enlarge them, or make some up between two real ones.",
        standard="Upscaling and made-up pictures in between. They add smoothness, and the made-up ones don't react to the hand any faster.",
        expert="Upscaling and frame generation. Raises fps, not input rate.")),
    _r("price-this", "price", "Price", (2, 47, 34, 7), dict(
        novice="What this screen cost in Dell's American shop on 30 December 2026.",
        standard="Dell's price on 2026-12-30, down from $699.99.",
        expert="Dell US, 2026-12-30; launch $699.99.")),
    _r("price-gap", "price", "Difference", (42, 47, 16, 7), dict(
        novice="How much more the faster screen costs. It turns blue when that money buys something you can see.",
        standard="The faster screen's extra price, about half as much again. Blue on the steps where it buys pictures.",
        expert="Premium for 240 Hz: about 54%.")),
    _r("price-fast", "price", "Price", (64, 47, 34, 7), dict(
        novice="What the faster screen cost in the same shop on the same day.",
        standard="Dell's price for the AW3225QF on 2026-12-30.",
        expert="AW3225QF, Dell US, same day.")),
]

ANATOMY = IdeaAnatomy(
    id="aw3226q", name="Alienware AW3226Q", tagline="A 32-inch 4K gaming monitor that stops at 165 pictures a second",
    height=56, left_caption="This screen", right_caption="A faster one from the same maker",
    kind_labels={"display": "one second of a screen", "nothing": "missing places, not a part", "work": "the game", "gpu": "graphics card",
                 "software": "help from the card", "price": "prices"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a large, very sharp screen for playing games. It can show 165 new pictures in one second. Dearer ones can show 240, and shops put that number first. But a "
               "computer must draw each picture before a screen can show it. In the richest games even a strong computer draws only about 40 in a second. Then both screens show the "
               "same 40. Only in light, quick games does the dearer one show more.",
        plain="A 32-inch gaming screen that shows up to 165 pictures a second. Others show 240. In heavy games the computer makes only about 40, so both look the same. In light games "
              "the faster one shows more.",
        standard="The AW3226Q is a 31.5-inch 4K OLED monitor that stops at 165 pictures a second and costs $649.99. Dell's 240 Hz model of the same size costs $350 more. In the heaviest "
                 "games a strong graphics card draws about 40 a second at this size, and both screens show the same 40. The faster one pulls ahead only above 165.",
        technical="4K OLED at 165 Hz against 240 Hz. For any frame rate up to 165 the two present the same frames; at 240 fps this one drops 75. Scanout is 6.1 against 4.2 ms, so the "
                  "faster panel keeps a 1.9 ms edge at any rate.",
        expert="31.5-inch 4K OLED, 165 Hz. GPU-bound at 4K: identical frame counts to 240 Hz up to 165 fps, 1.9 ms slower scanout."),
    stats=[Stat(label="Size", value="31.5 inches, 3840 x 2160"), Stat(label="Pictures a second", value="up to 165"), Stat(label="Dell price", value="$649.99 on 2026-12-30"),
           Stat(label="Brightness", value="250 cd/m², 1,000 at the peak"), Stat(label="Sockets", value="2 HDMI 2.1, 1 DisplayPort 1.4"),
           Stat(label="Cover", value="3 years, burn-in included"), Stat(label="Speakers", value="none")],
)
