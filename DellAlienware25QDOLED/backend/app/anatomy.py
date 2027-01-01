"""The world in front of a player, and the screen on which part of it is shown.

The strip has one square for each degree of the view. The close-up has one for ten
dots of the panel. Both are drawn here and aren't parts of the monitor.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import ALL, CLOSE_COLS, CLOSE_ROWS, SCREEN_COLS, SCREEN_ROWS
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("door", "opponent", "Beside the door", (2, 2, 13, 8.5), dict(
        novice="A place 47 degrees to the left, where an opponent may be standing. It is drawn above its own spot on the strip. The number is made up; the edge of the picture is not.",
        standard="An opponent 47 degrees to the left, above the matching spot on the strip. Not a part of the monitor.",
        expert="Target at 47° left. Illustrative.")),
    _r("shape", "setting", "Shape of the picture", (18, 2, 22, 8.5), dict(
        novice="How wide a picture is compared with its height. 16:9 is the shape of today's screens. 4:3 is the shape of old televisions, almost square.",
        standard="The shape chosen in the game: 16:9 is wide, 4:3 almost square. In Counter-Strike 2 it decides how much is seen at the sides, never at top and bottom.",
        expert="Aspect ratio; vertical FOV fixed at 73.7°.")),
    _r("ahead", "opponent", "Straight ahead", (43.5, 2, 13, 8.5), dict(
        novice="An opponent in the middle of the picture, in yellow on the strip, on the screen and up close.",
        standard="An opponent straight ahead, in yellow on the strip, the screen and the close-up. Not a part of the monitor.",
        expert="Target on the crosshair.")),
    _r("shown", "count", "Seen on the screen", (60, 2, 20, 8.5), dict(
        novice="How many degrees of the world are on the screen, out of the 106 that the wide picture shows.",
        standard="A count, not a part: degrees of the wide view that the present picture shows.",
        expert="Horizontal FOV of 106°."), gauge="right"),
    _r("cut", "count", "Cut off", (83, 2, 15, 8.5), dict(
        novice="How many degrees are missing at the two sides together. Whoever stands there is not drawn.",
        standard="A count, not a part: degrees that the wide picture would show and this one does not.",
        expert="FOV lost against 16:9.")),
    _r("world", "world", "What lies in front of the player, one square to a degree", (2, 13, 96, 9.5), dict(
        novice="The world in front of the player, unrolled from left to right. Blue is on the screen. Dark is cut off. Yellow is the opponent ahead. The one at the door is green when they are on the screen and orange when they are not.",
        standard="The view from side to side, a square for each of 106 degrees. Blue is shown, dark is cut off, yellow is the opponent ahead. The one at the door is green if shown and orange if not.",
        expert="106 × 1° cells: blue in frustum, dark outside."), grid=[ALL, 1]),
    _r("card", "gpu", "Graphics card", (2, 26, 16, 12.5), dict(
        novice="The part of the computer that draws the pictures. In the square shape it has fewer dots to draw, so it can draw more pictures a second.",
        standard="The graphics card in the computer. At 1280 × 960 it draws 59% of the dots of 1920 × 1080. Many cards can also do the stretching themselves.",
        expert="GPU: 1.23 Mpx against 2.07 Mpx. Can scale too.")),
    _r("button", "button", "Esports button", (2, 42, 16, 12.5), dict(
        novice="The button that this page is about. One press, and the picture is pulled wide. Another, and it is normal again.",
        standard="The monitor's esports button. It switches to a stretched 4:3 or 3:2 picture. The stretching is an old trick; having it under a finger is new.",
        expert="Hot key for stretched 4:3 and 3:2.")),
    _r("panel", "display", "The screen, 24.5 inches", (24, 26, 42, 28.5), dict(
        novice="The screen as the player sees it, in small squares. Blue is picture. Dark at the sides is a black bar. Yellow and green are opponents. These squares are too coarse to show how wide they are; the close-up does that.",
        standard="The panel in squares of 60 by 120 dots. Blue is picture, dark is a black bar, yellow the opponent ahead, green the one at the door.",
        expert="1920 × 1080 QD-OLED, 560 Hz; 60 × 120 px cells."), grid=[SCREEN_COLS, SCREEN_ROWS]),
    _r("close", "closeup", "The opponent ahead, up close", (69, 26, 29, 19), dict(
        novice="A piece of the screen as if through a magnifying glass. Each square is ten dots wide. Count the squares across the shoulders.",
        standard="A cut-out of the panel, ten dots to a square across. It is drawn here to make the width countable, rounded to whole squares.",
        expert="160 px window, 10 px per cell across."), grid=[CLOSE_COLS, CLOSE_ROWS]),
    _r("speed", "count", "Its speed", (69, 47, 14, 7.5), dict(
        novice="How fast the opponent moves across the screen while running, in dots each second.",
        standard="A count, not a part: the runner's speed on the panel in dots a second.",
        expert="On-screen velocity, px/s.")),
    _r("under", "count", "Time to hit it", (84, 47, 14, 7.5), dict(
        novice="How long the runner covers any one point of the screen, such as the one the player aims at. This is the time there is for a hit.",
        standard="A count, not a part: width divided by speed, the time a runner covers the aiming point.",
        expert="Dwell time: width over velocity.")),
]

ANATOMY = IdeaAnatomy(
    id="aw2527hx", name="Alienware 25 560 Hz QD-OLED", vendor="Dell Technologies (Alienware)", tagline="A small, very fast gaming monitor with a button that stretches the picture",
    height=56.5, left_caption="Left of the player", right_caption="Right of the player",
    kind_labels={"opponent": "opponents", "setting": "a choice in the game", "count": "a count, not a part", "world": "the world of the game", "gpu": "graphics card", "button": "the button",
                 "display": "the screen", "closeup": "a magnified piece of it"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a computer screen made for people who play shooting games very seriously. It has a button with a strange job. It takes a picture in the almost square shape of old televisions and pulls it wide until it fills "
               "the screen. Everybody looks a third too fat. Players like that, because a fat target is easier to see and to hit. But the square picture shows less of the world to the left and right. Whoever stands there is not on "
               "the screen.",
        plain="A gaming screen with a button that pulls an almost square picture wide. Opponents look a third wider. In exchange, eight degrees of the world are missing on the left and eight on the right.",
        standard="The Alienware 25 (AW2527HX) is a 24.5-inch monitor with 560 pictures a second and a button for a stretched 4:3 picture. Stretching makes each target a third wider. In Counter-Strike 2 the 4:3 picture shows 90 degrees "
                 "of the world and the normal one 106, so sixteen are cut off. A runner is also a third faster, which cancels the gain. The monitor is announced for early 2027.",
        technical="24.5-inch FHD QD-OLED at 560 Hz with a hardware key for stretched 4:3 and 3:2. ×1.33 width, 90° in place of 106° horizontal FOV in CS2, equal dwell time for a strafing target.",
        expert="FHD, 560 Hz, 4:3 stretch key. ×1.33 px width, minus 16° FOV, dwell unchanged."),
    stats=[Stat(label="Size", value="24.5 inches"), Stat(label="Dots", value="1920 × 1080"), Stat(label="Pictures a second", value="560"), Stat(label="Button", value="stretched 4:3 or 3:2"),
           Stat(label="Ports", value="DisplayPort 2.1, two HDMI 2.1"), Stat(label="Stand", value="155 mm up and down"), Stat(label="On sale", value="announced for early 2027, no price yet")],
)
