"""One camera, two places to look: who is in the picture, and how many points the paper really has.

The ledger splits the sent picture into you, the paper and anything else, in
hundredths. Straightening the sheet changes the paper's share and never the
number of points the camera measured on it.
"""

from __future__ import annotations

from math import sqrt

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FAR_EDGE, LETTER_MM, LETTER_NEEDS, NEAR_EDGE, PICTURE, POINTS, SHEET_HEIGHT, SHEET_MM, TILT_DEGREES
from .leveling import L

ACT_PHASE = "bow"
ACT_TITLE = "Tip the camera down, and pull the sheet straight"
INTRO = L(
    novice="This is a small camera that sits on top of a monitor and films you during a video call. It can also be tipped forward, so that it looks down at a sheet of paper on the desk. "
           "A program then makes the slanted sheet look straight. Watch what the others see, and look out for two things: where you have gone, and what happens to the far edge of the sheet.",
    standard="The WB526 can be tipped down to show the paper on your desk, and software pulls the slanted sheet straight. The far edge gets larger and no sharper, and you are out of the "
             "picture for as long as it takes.",
    expert="Document View: 60° tilt plus a four-point perspective correction. No added resolution, and no presenter.")

#: The picture on the map: 20 by 10 squares, so two squares are one hundredth.
COLS, ROWS = 20, 10
CELLS = COLS * ROWS


def _rows(widths: list[int], tone: str) -> list[tuple[str, int]]:
    """Runs of squares: each row holds ``width`` squares of ``tone`` in its middle."""
    runs = []
    for w in widths:
        left = (COLS - w) // 2
        runs += [("off", left), (tone, w), ("off", COLS - w - left)]
    return runs


YOU = _rows([0, 6, 6, 6, 6, 4, 10, 14, 14, 14], "second")
SLANTED = _rows([0, 0, 7, 8, 9, 10, 11, 12, 13, 0], "on")


def pointed_at() -> list[tuple[str, int]]:
    """The slanted sheet with a hand on its near half."""
    runs = []
    for i, w in enumerate([0, 0, 7, 8, 9, 10, 11, 12, 13, 0]):
        left = (COLS - w) // 2
        covered = {5: 2, 6: 2, 7: 2, 8: 3}.get(i, 0)
        runs += [("off", left), ("on", w * 2 // 3 - covered), ("off", covered), ("on", w - w * 2 // 3), ("off", COLS - w - left)]
    return runs


def share(runs, *tones: str) -> int:
    """Hundredths of the picture in these tones."""
    return sum(n for t, n in runs if t in tones) * 100 // CELLS


def straight_columns() -> int:
    """Squares across that a straight A4 sheet takes when it is as high as the picture."""
    return round(SHEET_MM[0] / SHEET_MM[1] * PICTURE[1] / PICTURE[0] * COLS)


def width_at(depth: float) -> float:
    """Points across the sheet, at 0 the far edge and at 1 the near one: it narrows as a road does."""
    return 1 / ((1 - depth) / FAR_EDGE + depth / NEAR_EDGE)


def soft_rows() -> int:
    """Rows of the straightened sheet, from the top, in which every measured point has to fill two or more."""
    across = PICTURE[0] * straight_columns() / COLS
    return sum(round(across / width_at((i + 0.5) / ROWS), 3) >= 2 for i in range(ROWS))


def straightened(hand: bool) -> list[tuple[str, int]]:
    wide = straight_columns()
    side = (COLS - wide) // 2
    runs = []
    for i in range(ROWS):
        tone = "warn" if i < soft_rows() else "on"
        if hand and i >= ROWS - 5:
            runs += [("off", side), (tone, 9), ("off", 4), (tone, wide - 13), ("off", COLS - side - wide)]
        else:
            runs += [("off", side), (tone, wide), ("off", COLS - side - wide)]
    return runs


def measured(runs=None) -> int:
    """Points the camera has on the sheet; with ``runs``, only on what a hand leaves free."""
    whole = (NEAR_EDGE + FAR_EDGE) * SHEET_HEIGHT // 2
    return whole if runs is None else whole * share(runs, "on", "warn") // share(straightened(False), "on", "warn")


def shown(you: int, paper: int):
    return ledger("What the sent picture shows", "%", [("You", you), ("The paper", paper), ("Anything else", 100 - you - paper)], "The whole picture", "illustrative")


def book(runs):
    return shown(share(runs, "second"), share(runs, "on", "warn"))


def _millions(points: int) -> str:
    return f"{points / 1e6:.2f} million"


def _step(label: str, when: str, sees, sends, on_paper: int, prose: dict[str, str], *, down: bool, straight: bool = False, hand: bool = False, hold: int = 3) -> dict:
    subject, other = ("paper", "person") if down else ("person", "paper")
    tone = "on" if down else "second"
    sent_paper = share(sends, "on", "warn") * POINTS // 100
    looks = [
        look("camera", "at the desk" if down else "at you", tone=tone),
        look("tilt", f"{TILT_DEGREES}° down" if down else "level", tone=tone if down else "off", fill=TILT_DEGREES / 90 if down else 0),
        look(subject, ("a hand on it" if hand else "in view"), tone=tone),
        look(other, "out of view" if down else "not seen", tone="off"),
        look("camera-sees", "slanted" if down else "you", tone=tone, cells=sees),
        look("software", "pulls the sheet straight" if straight else "passes the picture on", tone="on" if straight else "off"),
        look("others-see", "straight" if straight else "slanted" if down else "you", tone=tone, cells=sends),
        look("measured", _millions(on_paper) if on_paper else "none", tone="on" if on_paper else "off", fill=on_paper / POINTS),
        look("sent", _millions(sent_paper) if on_paper else "none", tone="on" if on_paper else "off", fill=sent_paper / POINTS if on_paper else 0),
    ]
    lines = [line(subject, "camera", tone=tone, weight=0.6), line("camera", "camera-sees", tone=tone, weight=0.5),
             line("camera-sees", "software", tone=tone, weight=0.4), line("software", "others-see", tone=tone, weight=0.4)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["camera", subject, "camera-sees", "software", "others-see", *(["measured", "sent"] if down else []), *(["tilt"] if down else [])],
                looks=looks, lines=lines, hold=hold, book=book(sends),
                readouts=[readout("points measured on the paper", _millions(on_paper) if on_paper else "none"), readout("you are", "out of the picture" if down else "in the picture")])


def simulate() -> list[IdeaState]:
    flat, hand = straightened(False), straightened(True)
    near, far = NEAR_EDGE / SHEET_MM[0], FAR_EDGE / SHEET_MM[0]
    return number([
        step(L, SETUP, "A camera on top of the monitor", dict(
            novice="The camera sits on the top edge of the monitor and looks at whoever is in front of it. Its picture is made of tiny points of color, about 3.7 million of them, and it takes "
                   "30 pictures a second.",
            standard="The WB526 sits on the monitor's top edge. Its picture is 2,560 points wide and 1,440 high, 3.7 million in all, 30 times a second.",
            expert="WB526, 2560 × 1440 at 30 fps."),
             when="before the call", lit=["camera", "camera-sees"], looks=[look("camera", "2,560 × 1,440", tone="second"), look("camera-sees", "you", tone="second", cells=YOU)]),
        step(L, SETUP, "It can look at you or at the desk", dict(
            novice="The camera can be tipped forward on its stand until it looks down at the desk. There is one lens. It can look at your face or at your papers, and never at both.",
            standard="The stand lets the camera tip forward. From about 60 degrees it sees the desk in front of the monitor. It has one lens, so it sees you or the paper.",
            expert="Tilt to 60° or more for the desk. One lens, one subject."),
             when="before the call", lit=["person", "paper", "camera", "tilt"], looks=[look("person", "either this", tone="second"), look("paper", "or this", tone="on")],
             lines=[line("person", "camera", tone="second", weight=0.2, moving=False), line("paper", "camera", tone="on", weight=0.2, moving=False)]),
        _step("The call begins", "10:00", YOU, YOU, 0, dict(
            novice="The camera is level, and the others see you, in blue. Your drawing lies on the desk, and nobody can see it. If you held it up, it would shake, and it would be too close.",
            standard="The camera is level and shows you. The drawing you want to talk about is on the desk, out of view.",
            expert="Level: presenter 40% of the frame, document unseen."), down=False),
        _step("The camera is tipped forward", "10:05", SLANTED, SLANTED, measured(), dict(
            novice="Now the camera bows, and the paper is in the picture. It lies still, but it looks like a road running into the distance: wide at the near edge and narrow at the far one. "
                   "And you have gone. The others hear you and see a sheet of paper.",
            standard="Tipped down by 60 degrees, the camera sees the sheet at a slant, wide in front and narrow behind. It fills about a third of the picture, 1.29 million points. "
                     "You are no longer in it.",
            expert="60° down: trapezoid, 35% of frame, 1.29 Mpx. Presenter lost."), down=True),
        _step("Four corners, and the sheet is straight", "10:06", SLANTED, flat, measured(), dict(
            novice="You mark the four corners of the sheet once, and the program pulls it straight and large. It looks as if it lay in front of everybody. Compare the two yellow bars at the "
                   "bottom. The sheet is sent with 2.95 million points, and the camera still has only 1.29 million of it. The rest is filled in, most of all in the orange rows at the far edge.",
            standard=f"With the four corners marked, the software pulls the sheet straight, and it fills 80% of the picture. The camera has measured no more than before: {near:.0f} points to the "
                     f"millimeter at the near edge and {far:.0f} at the far one. In the orange rows each measured point has to fill two or more.",
            expert=f"Homography applied: 80% of frame sent, 1.29 Mpx measured. {near:.0f} px/mm near, {far:.0f} far; top rows upsampled 2× or more."), down=True, straight=True, hold=5),
        _step("A hand points at a line", "10:10", pointed_at(), hand, measured(hand), dict(
            novice="You point at a line, and your hand covers part of the sheet. That is all the others see of you. If the paper slips while you point, the corners no longer fit, and "
                   "you have to mark them again.",
            standard="A hand covers an eighth of the sheet, and it is all that is left of you. If the paper is moved, the four corners no longer fit and have to be set again.",
            expert="Hand occludes 1/8. Any shift invalidates the four points."), down=True, straight=True, hand=True, hold=4),
        _step("Tipped back up", "10:15", YOU, YOU, 0, dict(
            novice="The camera is set level again. You are back, and the drawing is gone. To show both at once you would need a second camera, and most laptops have one.",
            standard="Level again, and you are back without the drawing. Whoever wants to show both needs a second camera, such as the one in a laptop's lid.",
            expert="Level: presenter back, document gone. Both at once takes a second camera."), down=False),
    ])


def points_per_mm(share_of_picture: float, sheet_width_mm: int) -> tuple[float, float]:
    """Points to the millimeter at the near and the far edge, for the story's slant at another size."""
    grown = sqrt(share_of_picture * POINTS / measured())
    return NEAR_EDGE * grown / sheet_width_mm, FAR_EDGE * grown / sheet_width_mm


LEVEL, SLANT, STRAIGHT = "level", "slanted", "straight"


def _answer(camera: str, fills: float, sheet: tuple[int, int]):
    width_mm, print_size = sheet
    if camera == LEVEL:
        return shown(share(YOU, "second"), 0), "You are in the picture and the sheet is not, so nobody can read any of it.", "second"
    paper = share(straightened(False), "on", "warn") if camera == STRAIGHT else round(100 * fills)
    b = shown(0, paper)
    near, far = (p * LETTER_MM[print_size] for p in points_per_mm(fills, width_mm))
    lead = f"The sheet fills {paper}% of what is sent, and you are out of it."
    seen = f"A small letter has {near:.0f} points across at the near edge and {far:.0f} at the far one."
    if far >= LETTER_NEEDS:
        return b, f"{lead} {seen} That is enough to read all of it.", "good"
    if near >= LETTER_NEEDS:
        return b, f"{lead} {seen} The near edge can be read, and the far one can't.", "warn"
    return b, f"{lead} {seen} Nothing of it can be read, however large it looks.", "off"


_SHEETS = [("A4, 14-point, a heading", (297, 14)), ("A4, 10-point, a letter", (297, 10)), ("A4, 6-point, a footnote", (297, 6)),
           ("A5, half as large, 10-point", (210, 10)), ("A3, twice as large, 10-point", (420, 10)), ("A3, twice as large, 6-point", (420, 6))]

WHAT_IF = what_if(
    "Put your own sheet under it",
    L(novice="Choose what the camera does, how much of its picture the slanted sheet fills, and which sheet it is. Pull the sheet straight and compare: it gets larger, and the letters have no more points than before. Only "
             "bringing the camera and the sheet closer together makes it clearer.",
      standard="The slant stays as in the story, with the far edge half as wide as the near one. Pulled straight, the sheet is always sent at the same size. What decides whether it can be read is how much of the picture "
               "it filled before.",
      expert="Warp changes share, never sampling density. Near and far points per x-height by fill, sheet and type size."),
    [("camera", "The camera", [("looks at you", LEVEL), ("looks at the desk, sheet left slanted", SLANT), ("looks at the desk, sheet pulled straight", STRAIGHT)], 2),
     ("fills", "The slanted sheet fills", [("20% of the picture", 0.2), ("35%", 0.35), ("50%", 0.5), ("65%", 0.65)], 1),
     ("sheet", "The sheet and its print", _SHEETS, 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The paper, and looking at it",
    second="You, and looking at you",
    warn="The paper, stretched and blurred",
    off="Anything else, or out of view",
    ledger={"You": "second", "The paper": "on", "Anything else": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
