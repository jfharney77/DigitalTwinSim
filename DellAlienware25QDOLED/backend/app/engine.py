"""An almost square picture pulled wide: what it does to a target, and what it does to the view.

The ledger splits the 106 degrees of the wide view into those on the screen and
those cut off. Both, and the width of every target, follow from the shape alone.
"""

from __future__ import annotations

from math import atan, degrees, radians, tan

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DOOR, PANEL_H, PANEL_W, PICTURES_A_SECOND, RUN_DOTS, SQUARE, SQUARE_H, SQUARE_W, TARGET_DOTS, UP_DOWN, WIDE
from .leveling import L

ACT_PHASE = "stretch"
ACT_TITLE = "Press the button, and count what grows and what goes"
INTRO = L(
    novice="This is a screen for people who play shooting games for a living. It has a button that does something odd. It takes a picture in the almost square shape of old televisions and pulls it sideways until it fills "
           "the wide screen. Everybody in the picture gets a third too fat, and many players want just that. Watch what they pay for it.",
    standard="A button on this monitor stretches an almost square picture across the wide panel. Every target gets a third wider. The square picture also shows less of the world: 90 degrees in place of 106.",
    expert="4:3 stretched on a 16:9 panel: 1.33× target width, 90° in place of 106° horizontal FOV.")


def view(shape: float) -> float:
    """Degrees from side to side for a picture of this shape, with top and bottom held still."""
    return degrees(2 * atan(shape * UP_DOWN))


def seen(shape: float) -> int:
    return round(view(shape))


ALL = seen(WIDE)


def stretch(shape: float, stretched: bool) -> float:
    """How much wider things are drawn than in the normal wide picture."""
    return WIDE / shape if stretched else 1.0


def width(shape: float, stretched: bool, dots: float = TARGET_DOTS) -> float:
    return dots * stretch(shape, stretched)


def speed(shape: float, stretched: bool, dots: float = RUN_DOTS) -> float:
    return dots * stretch(shape, stretched)


def passing(shape: float, stretched: bool) -> float:
    """Seconds a runner takes to pass one point of the screen."""
    return width(shape, stretched) / speed(shape, stretched)


def in_view(shape: float, angle: float) -> bool:
    return angle < view(shape) / 2


def book(shape: float):
    return ledger("Where the wide view went", "degrees", [("On the screen", seen(shape)), ("Cut off at the sides", ALL - seen(shape))], "The wide view, side to side", "arithmetic")


# --- drawing it in squares ----------------------------------------------------

SCREEN_COLS, SCREEN_ROWS = 32, 9
CLOSE_COLS, CLOSE_ROWS = 16, 8
#: The figure up close, row by row: ("mid", n) is n squares in the middle, ("legs", n) two legs of n at the edges.
_FIGURE = [None, ("mid", 3), ("mid", 3), ("mid", 6), ("mid", 6), ("mid", 6), ("legs", 2), ("legs", 2)]


def runs(cells: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for c in cells:
        if out and out[-1][0] == c:
            out[-1] = (c, out[-1][1] + 1)
        else:
            out.append((c, 1))
    return out


def strip(shape: float, door: bool, ahead: bool) -> list[tuple[str, int]]:
    """One cell for each degree, from the left edge of the wide view to the right."""
    lost = (ALL - seen(shape)) // 2
    cells = ["off" if i < lost or i >= ALL - lost else "second" for i in range(ALL)]
    if ahead:
        half = round(degrees(atan(TARGET_DOTS / 2 / (PANEL_W / 2 / tan(radians(view(WIDE) / 2))))))
        for i in range(ALL // 2 - half, ALL // 2 + half):
            cells[i] = "on"
    if door:
        at = round(ALL / 2 - DOOR)
        for i in (at - 1, at, at + 1):
            cells[i] = "good" if in_view(shape, DOOR) else "warn"
    return runs(cells)


def screen(shape: float, stretched: bool, door: bool, ahead: bool) -> list[tuple[str, int]]:
    bar = 0 if stretched else round(SCREEN_COLS * (1 - shape / WIDE) / 2)
    rows = []
    for r in range(SCREEN_ROWS):
        row = ["off" if c < bar or c >= SCREEN_COLS - bar else "second" for c in range(SCREEN_COLS)]
        if ahead and 3 <= r <= 5:
            row[SCREEN_COLS // 2] = "on"
        if door and in_view(shape, DOOR) and 3 <= r <= 6:
            x = PANEL_W / 2 - PANEL_W / 2 / tan(radians(view(WIDE) / 2)) * tan(radians(DOOR)) * stretch(shape, stretched)
            row[int(x / PANEL_W * SCREEN_COLS)] = "good"
        rows += row
    return runs(rows)


def close_up(shape: float, stretched: bool) -> list[tuple[str, int]]:
    """The figure ahead at ten dots to a square."""
    by = stretch(shape, stretched)
    wide = round(6 * by)
    left = (CLOSE_COLS - wide) // 2
    cells = []
    for part in _FIGURE:
        row = ["off"] * CLOSE_COLS
        if part:
            n = round(part[1] * by)
            spots = [(wide - n) // 2] if part[0] == "mid" else [0, wide - n]
            for spot in spots:
                row[left + spot:left + spot + n] = ["on"] * n
        cells += row
    return runs(cells)


def _dots(shape: float, stretched: bool) -> str:
    return str(round(width(shape, stretched)))


def _step(label: str, when: str, shape: float, stretched: bool, prose: dict[str, str], *, running: bool = False, door: bool = False, hold: int = 3) -> dict:
    square = shape != WIDE
    ahead = not door
    cut = ALL - seen(shape)
    looks = [
        look("door", ("in view" if in_view(shape, DOOR) else "not drawn") if door else "nobody", ("good" if in_view(shape, DOOR) else "warn") if door else "off"),
        look("ahead", ("running" if running else "standing") if ahead else "nobody", "on" if ahead else "off"),
        look("shape", "4:3" if square else "16:9", "second"),
        look("shown", f"{seen(shape)} of {ALL}°", "second", fill=seen(shape) / ALL),
        look("cut", f"{cut}°", "warn" if cut else "off"),
        look("world", cells=strip(shape, door, ahead)),
        look("card", f"{SQUARE_W} × {SQUARE_H}" if square else f"{PANEL_W} × {PANEL_H}", "second"),
        look("button", "stretched" if stretched else "not pressed", "on" if stretched else "off"),
        look("panel", "filled" if stretched or not square else "black bars", "second", cells=screen(shape, stretched, door, ahead)),
        look("close", f"{_dots(shape, stretched)} dots wide" if ahead else "nobody ahead", "on" if ahead else "off", cells=close_up(shape, stretched) if ahead else [("off", CLOSE_COLS * CLOSE_ROWS)]),
        look("speed", f"{round(speed(shape, stretched))} dots/s" if running else "still", "on" if running else "off"),
        look("under", f"{passing(shape, stretched):.2f} s" if running else "still", "good" if running else "off"),
    ]
    lines = [line("card", "panel", tone="second", weight=0.5 * (SQUARE_W * SQUARE_H if square else PANEL_W * PANEL_H) / (PANEL_W * PANEL_H))]
    if stretched:
        lines.append(line("button", "panel", tone="on", weight=0.25))
    lit = ["world", "panel", "shape", "shown", *(["button"] if stretched else []), *(["door"] if door else ["ahead", "close"]), *(["speed", "under"] if running else []), *(["cut"] if cut else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(shape),
                readouts=[readout("width of the target", f"{_dots(shape, stretched)} dots" if ahead else "nobody ahead"), readout("degrees cut off", str(cut))])


def simulate() -> list[IdeaState]:
    wide_v, square_v = f"{round(passing(WIDE, False), 2):.2f}", f"{round(passing(SQUARE, True), 2):.2f}"
    return number([
        step(L, SETUP, "A small, very fast screen", dict(
            novice=f"The large block at the bottom is the screen. It is small for a desk, 24.5 inches from corner to corner, and it draws {PICTURES_A_SECOND} new pictures every second. It is made for shooting games, where a "
                   "hundredth of a second counts. It was shown in September and is not in the shops yet.",
            standard=f"The Alienware 25 is a 24.5-inch monitor of {PANEL_W} × {PANEL_H} dots and {PICTURES_A_SECOND} pictures a second, made for shooting games. It was shown at a fair in September 2026 and should go on sale early in "
                     "2027.",
            expert=f"AW2527HX: 24.5-inch QD-OLED, FHD, {PICTURES_A_SECOND} Hz. Announced, due Q1 2027."),
             when="before the match", lit=["panel", "card"], looks=[look("panel", f"{PICTURES_A_SECOND} a second", "second", cells=[("second", SCREEN_COLS * SCREEN_ROWS)]), look("card", f"{PANEL_W} × {PANEL_H}", "second")],
             lines=[line("card", "panel", tone="second", weight=0.5)]),
        step(L, SETUP, "The world, one square to a degree", dict(
            novice="The long strip is what lies in front of the player, from far left to far right. Each narrow square is one degree. A full circle would have 360 of them, and the game shows 106 at most. An opponent stands straight "
                   "ahead, in yellow.",
            standard=f"The strip is the view in Counter-Strike 2 from side to side, one square to a degree. The wide picture shows {ALL} of them. An opponent stands straight ahead.",
            expert=f"Horizontal FOV strip, 1° per cell. 16:9 shows {ALL}°."),
             when="the round begins", lit=["world", "ahead"],
             looks=[look("world", cells=strip(WIDE, False, True)), look("ahead", "standing", "on")]),
        _step("The normal wide picture", "the normal picture", WIDE, False, dict(
            novice=f"This is how the game normally looks. All {ALL} degrees are on the screen and nothing is cut off. On the right you see the opponent up close, one square for ten dots. They are {TARGET_DOTS} dots wide.",
            standard=f"In the normal shape, 16:9, all {ALL} degrees are on the screen and the opponent ahead is {TARGET_DOTS} dots wide.",
            expert=f"16:9 native: {ALL}°, target {TARGET_DOTS} px.")),
        _step("The square shape, with black bars", "the older shape", SQUARE, False, dict(
            novice=f"Now the player chooses the almost square shape of old screens. The picture no longer reaches the edges, so there are two black bars. Eight degrees have gone on each side of the world. The opponent is just as wide "
                   "as before. So far something is lost and nothing gained.",
            standard=f"In the shape 4:3 the game draws {seen(SQUARE)} degrees, and {ALL - seen(SQUARE)} are gone, eight on each side. With black bars the target is still {_dots(SQUARE, False)} dots wide. Something is lost and nothing gained, except that the "
                     "graphics card has 59% of the dots to draw.",
            expert=f"4:3 letterboxed: {seen(SQUARE)}°, target unchanged, 59% of the pixels.")),
        _step("The button: a third wider", "the button", SQUARE, True, dict(
            novice=f"Here is the button. The picture is pulled sideways until the black bars are gone. Everything in it gets a third wider, the opponent too: {TARGET_DOTS} dots become {_dots(SQUARE, True)}. The lost degrees at the edges do not come back.",
            standard=f"The button stretches the square picture over the whole panel. The bars go, and everything is drawn a third wider: the target grows from {TARGET_DOTS} to {_dots(SQUARE, True)} dots. The {ALL - seen(SQUARE)} degrees stay gone.",
            expert=f"4:3 stretched: ×{stretch(SQUARE, True):.2f} horizontally, {TARGET_DOTS} to {_dots(SQUARE, True)} px. FOV still {seen(SQUARE)}°."), hold=5),
        _step("The target runs, and the gain is gone", "two seconds later", SQUARE, True, dict(
            novice=f"The opponent starts to run across. They are a third wider, and they also cross the screen a third faster, because the whole picture was pulled. The two cancel out. Any one point of the screen is covered for {square_v} seconds, as "
                   "in the normal picture. For somebody who runs past, the button has given nothing.",
            standard=f"A running target is a third wider and a third faster: {round(speed(SQUARE, True))} dots a second in place of {RUN_DOTS}. It covers any point of the screen for {square_v} seconds, " + ("the same as in" if square_v == wide_v else f"against {wide_v} in") + " the normal picture. The gain is "
                     "real only for a target that stands or comes closer.",
            expert=f"Width and speed both ×1.33. Dwell on the crosshair {square_v} s either way."), running=True, hold=4),
        _step("An opponent at the door", "ten seconds later", SQUARE, True, dict(
            novice=f"Somebody is standing beside the door, {DOOR} degrees to the left. The square picture ends at 45. So they are not on the screen at all, not even a shoulder. The player will hear the shot first.",
            standard=f"An opponent stands {DOOR} degrees to the left. The square picture ends at {seen(SQUARE) // 2}, so nothing of them is drawn. The strip shows them in orange, outside the view.",
            expert=f"Target at {DOOR}°, half-FOV {seen(SQUARE) // 2}°: outside the frustum."), door=True, hold=4),
        _step("The same door in the wide picture", "had it been wide", WIDE, False, dict(
            novice=f"The same moment without the button. The wide picture reaches 53 degrees to each side, so the figure at the door is there, in green, near the left edge. Targets are back to their normal width. That is the choice: "
                   "wider targets, or a wider world.",
            standard=f"The same moment in the normal picture. It reaches {ALL // 2} degrees to each side, so the opponent at the door is on the screen, near the left edge. Targets are back to {TARGET_DOTS} dots. A player has to choose "
                     "between a wider target and a wider world.",
            expert=f"16:9: half-FOV {ALL // 2}°, target at {DOOR}° visible at the left edge. Back to {TARGET_DOTS} px."), door=True, hold=4),
    ])


_SHAPES = {"16:9, wide": WIDE, "3:2, the button's other shape": 3 / 2, "4:3, almost square": SQUARE}


def _answer(shape: float, stretched: bool, angle: int):
    there = in_view(shape, angle)
    dots = round(width(shape, stretched))
    wide = f"A target that would be {TARGET_DOTS} dots wide is {dots}" if dots != TARGET_DOTS else f"Targets keep their {TARGET_DOTS} dots"
    if there:
        said, tone = f"{wide}, and the opponent at {angle}° is on the screen.", "good" if dots > TARGET_DOTS or shape == WIDE else "on"
    else:
        said, tone = f"{wide}, and the opponent at {angle}° is not drawn, because the picture ends at {view(shape) / 2:.0f}°.", "warn"
    return book(shape), said, tone


WHAT_IF = what_if(
    "Choose your picture",
    L(novice="Choose the shape of the picture, whether it is stretched, and how far to the side an opponent stands. Find the angle at which the stretched picture loses somebody the wide one still shows.",
      standard="Choose the shape, whether it is stretched, and where an opponent stands. Beyond 45 degrees only the wider shapes show them. The shape 3:2 lies between the two.",
      expert="Aspect, scaling and target bearing. Hor+ scaling with a fixed 73.7° vertical FOV."),
    [("shape", "Shape of the picture", list(_SHAPES.items()), 2),
     ("fill", "How it fills the panel", [("Black bars", False), ("Stretched", True)], 1),
     ("angle", "Opponent, degrees to the side", [(str(n), n) for n in (0, 20, 40, 44, DOOR, 50, 52, 60)], 4)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The opponent, and the button's work",
    second="The picture, and what it shows of the world",
    good="In view at the door, or the time to hit",
    warn="How much is cut off, and who isn't drawn",
    off="Cut off at the sides, or nothing there",
    ledger={"On the screen": "second", "Cut off at the sides": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
