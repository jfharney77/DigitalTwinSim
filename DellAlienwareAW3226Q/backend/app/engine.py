"""One second of pictures: how many the graphics card makes, and how many each screen can show.

The ledger splits the 240 places in a second of the faster screen into those this
screen fills, those it leaves empty and those it doesn't have, missed or not. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BEYOND, DESK, FAST_HZ, FAST_PRICE, FILM, HEAVY, HELPED, LIGHT, THIS_HZ, THIS_PRICE
from .leveling import L

ACT_PHASE = "frames"
ACT_TITLE = "Count the pictures that were really shown"
INTRO = L(
    novice="A film or a game is many still pictures shown quickly one after another. Gaming screens are sold by how many they can show in one second. This one "
           "stops at 165, and a dearer one goes to 240. But a computer has to draw the pictures first. Watch how many there are to show.",
    standard="The AW3226Q shows up to 165 new pictures a second and Dell's AW3225QF up to 240, for $350 more. How much of that anyone sees depends on "
             "how many pictures the graphics card can draw at this size.",
    expert="165 Hz against 240 Hz at 4K. Below 165 fps the frame count is identical; above it the slower panel drops the difference.")


def shown(made: int, hz: int) -> int:
    """New pictures a screen really shows in a second: never more than were made."""
    return min(made, hz)


def places(made: int) -> tuple[int, int, int]:
    """The faster screen's 240 places: filled on this screen, free on it, beyond it."""
    here = shown(made, THIS_HZ)
    return here, THIS_HZ - here, BEYOND


def missed(made: int) -> int:
    """Pictures that only the faster screen shows."""
    return shown(made, FAST_HZ) - shown(made, THIS_HZ)


def draw_ms(hz: int) -> float:
    return round(1000 / hz, 1)


def book(made: int):
    here, free, beyond = places(made)
    return ledger("One second of the 240 Hz screen, in places for a new picture", "places",
                  [("Filled on this screen", here), ("Empty on this screen", free), ("Not on this screen, none missed", beyond - missed(made)), ("Not on this screen, and missed", missed(made))],
                  "Places in a second at 240 Hz", "arithmetic")


def _step(label: str, when: str, made: int, game: str, tricks: bool, prose: dict[str, str], hold: int = 3) -> dict:
    here, fast, only = shown(made, THIS_HZ), shown(made, FAST_HZ), missed(made)
    return step(
        L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(made),
        lit=["game", "card", "this-screen", "fast-screen", *(["tricks"] if tricks else []), *(["beyond"] if only else [])],
        looks=[look("game", game, tone="on"),
               look("card", f"{made} made", tone="on", fill=made / FAST_HZ),
               look("tricks", "on" if tricks else "off", tone="on" if tricks else "off"),
               look("this-screen", f"{here} shown", tone="warn" if only else "good", cells=[("on", here)]),
               look("beyond", tone="second" if only else "off", cells=[("second", only), ("off", BEYOND - only)]),
               look("fast-screen", f"{fast} shown", tone="good", cells=[("on", here), ("second", only)]),
               look("price-this", f"${THIS_PRICE}", tone="off"), look("price-fast", f"${FAST_PRICE}", tone="off"),
               look("price-gap", f"${FAST_PRICE - THIS_PRICE:.0f}", tone="second" if only else "off")],
        lines=[line("game", "card", tone="on", weight=0.2), *([line("tricks", "card", tone="on", weight=0.2)] if tricks else []),
               line("card", "this-screen", tone="on", weight=here / FAST_HZ), line("card", "fast-screen", tone="on", weight=fast / FAST_HZ)],
        readouts=[readout("the faster screen shows more", str(only)), readout("empty places here", str(THIS_HZ - here))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One second, cut into places", dict(
            novice="Two screens of the same size stand side by side. Each small square is one chance to show a new picture, and all the squares of a screen "
                   "together are one second. The left screen has 165 squares. The right one has 240. The 75 grey ones at the bottom left are the ones the left screen is missing.",
            standard="Every square is one place for a new picture, and each screen's squares make up one second: 165 on the AW3226Q, 240 on the AW3225QF. "
                     "The 75 grey ones are what the slower screen lacks.",
            expert="Refresh slots per second: 165 and 240. Grey: the 75 the slower panel doesn't have."),
             when="in the shop", lit=["this-screen", "fast-screen", "beyond"],
             looks=[look("this-screen", "165 places", tone="on"), look("fast-screen", "240 places", tone="second"), look("beyond", tone="off", cells=[("off", BEYOND)]),
                    look("price-this", f"${THIS_PRICE}", tone="off"), look("price-fast", f"${FAST_PRICE}", tone="off"),
                    look("price-gap", f"${FAST_PRICE - THIS_PRICE:.0f}", tone="off")]),
        step(L, SETUP, "Somebody has to draw the pictures", dict(
            novice="The squares are empty until something is drawn. That is the work of the graphics card, a strong part inside the computer. Each picture has more "
                   "than eight million dots. The richer the game, the longer one picture takes, and the fewer there are in a second.",
            standard="Between the screens is the graphics card. At 3840 by 2160 it has to work out 8.3 million dots for every picture, and how many "
                     "pictures it manages in a second depends on the game. Both screens get the same ones.",
            expert="The GPU sets the frame rate: 8.3 MP a frame, title dependent. Same source for both panels."),
             when="at home", lit=["card", "game"], looks=[look("card", "0 made", fill=0), look("game", "none yet")],
             lines=[line("game", "card", tone="on", weight=0.2, moving=False), line("card", "this-screen", tone="off", weight=0.2, moving=False),
                    line("card", "fast-screen", tone="off", weight=0.2, moving=False)]),
        _step("Work at the desk", "Monday, 10:00", DESK, "a letter", False, dict(
            novice="First some writing. The computer makes about 60 new pictures a second while the text moves. Yellow squares are pictures that were shown. Count them on "
                   "both sides: 60 and 60. All the other squares had nothing new to show.",
            standard="Scrolling through a letter needs about 60 new pictures a second. Both screens show all 60, in yellow. Here 105 places stay empty, "
                     "and on the faster screen 180.",
            expert="Desktop at 60 fps: 60 shown on both. 105 slots idle here, 180 there.")),
        _step("A heavy game: the same 40 on both", "Monday, 21:00", HEAVY, "a heavy game", False, dict(
            novice="Now a new game with rich forests and light. Even a strong card makes only about 40 pictures a second. The left screen shows 40. The right screen "
                   "also shows 40, because there are no others. It costs 350 dollars more, and tonight its extra squares are all empty.",
            standard="In the heaviest games an RTX 5080 draws about 40 pictures a second at this size. Both screens show the same 40. The faster one costs "
                     "$350 more and has 200 empty places where this one has 125.",
            expert="40 fps native 4K: 40 shown on both. $350 buys 75 more idle slots."), hold=5),
        _step("The card helps itself", "Monday, 21:10", HELPED, "a heavy game", True, dict(
            novice="The card has some tricks. It can draw a smaller picture and enlarge it, and it can make up pictures between two real ones. Say that gives 110 a "
                   "second. It looks smoother. Both screens still show the same number.",
            standard="With upscaling and made-up pictures in between, the card might reach 110. That number is an example. It is still under 165, "
                     "so the two screens again show the same ones.",
            expert="Upscaling plus frame generation, say 110 fps. Still under 165: no difference in count.")),
        _step("A light, quick game: 75 are lost", "Saturday, 20:00", LIGHT, "a light game", False, dict(
            novice="An older game with simple pictures is easy work, and the card makes 240 a second. Now the left screen is full at 165. The blue squares are the 75 "
                   "pictures that only the right screen can show. For someone who plays this every evening, the left screen is the wrong one.",
            standard="In a light game the card draws 240. This screen is full at 165, and the 75 in blue are seen only on the faster one. Whoever plays mostly such games "
                     "should pay the $350.",
            expert="240 fps in a light title: 75 frames, 31%, exist only on the 240 Hz panel. Competitive players buy that one."), hold=5),
        _step("In the evening a film", "Sunday, 21:00", FILM, "a film", False, dict(
            novice="A film has 24 pictures a second, as it has had for a hundred years. No screen can make more of them. Each picture simply stays for several squares. "
                   "What counts now is how good each one looks.",
            standard="A film brings 24 new pictures a second to either screen. Neither speed matters; black, colour and sharp letters do.",
            expert="24 fps film: refresh is irrelevant on both.")),
    ])


def _answer(drawn: int, extra: int):
    made = drawn * (1 + extra)
    only = missed(made)
    here = shown(made, THIS_HZ)
    if not only:
        said, tone = f"The card makes {made} pictures a second, and both screens show all {here} of them.", "good"
    elif made > FAST_HZ:
        said, tone = f"The card makes {made} pictures a second. This screen shows {here}, the faster one {FAST_HZ}, and neither shows them all.", "warn"
    else:
        said, tone = f"The card makes {made} pictures a second. This screen shows {here}, and the faster one shows {only} more.", "warn"
    return book(made), said, tone


WHAT_IF = what_if(
    "Try your own game",
    L(novice="Choose how many pictures your computer draws in a second, and whether the card makes up some in between. Look for the point where the two screens stop "
             "showing the same.",
      standard="Choose how many pictures are drawn and how many the card makes up between them. Real cards gain a little less than this full multiple. The two "
               "screens part above 165.",
      expert="Base fps times frame generation, idealised. Divergence starts at 166."),
    [("drawn", "Pictures drawn in a second", [(str(n), n) for n in (24, 40, 60, 80, 120, 165, 180, 240)], 1),
     ("extra", "Made up between two drawn ones", [("none", 0), ("one", 1), ("two", 2), ("three", 3)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="New pictures, and the card that draws them",
    second="The faster screen, and what only it shows",
    good="Every picture is shown",
    warn="This screen is full",
    off="A place this screen lacks, or not in use",
    ledger={"Filled on this screen": "on", "Empty on this screen": "rest", "Not on this screen, none missed": "off", "Not on this screen, and missed": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
