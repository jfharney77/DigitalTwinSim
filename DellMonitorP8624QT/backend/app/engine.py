"""A worksheet on an 86-inch screen, and who in a class of thirty can read it.

Every seat is judged from its own distance and the height of a capital letter. The
ledger's thirty seats never change; the share of the page on the wall pays for them.
"""

from __future__ import annotations

from math import floor, radians, tan

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, look, number, readout, step, what_if

from .facts import (ANSI_EASY_ARCMIN, ANSI_LIMIT_ARCMIN, CAPITAL_MM, DOTS_HIGH, EASY_ARCMIN, LIMIT_ARCMIN, PAGE_H_MM, PAGE_W_MM, ROWS_M, SCREEN_H_MM, SCREEN_INCH, SCREEN_W_MM,
                    SEATS_PER_ROW)
from .leveling import L

ACT_PHASE = "rows"
ACT_TITLE = "Make the letters larger, and count who can read"
INTRO = L(
    novice="A teacher puts a worksheet on a screen as wide as a tall person is long. The front row reads it and the back row can't. The picture is perfectly sharp. The letters are simply too small for people "
           "so far away. Watch what happens when they are made larger: more of the class can read, and less of the page is left to see.",
    standard="The P8624QT is an 86-inch 4K touch screen for a classroom. A whole A4 page on it has capitals one centimetre high, which five of thirty seats can read easily. Larger letters reach further and leave less of the page on the wall.",
    expert="Legibility by visual angle, not resolution: A4 at full height on 86 inches gives a 10 mm cap height, 15 arcmin at 2.3 m.")

EASY, EFFORT, NONE = "easy", "effort", "no"


def screen_height(inch: float = SCREEN_INCH) -> float:
    return SCREEN_H_MM * inch / SCREEN_INCH


def capital(times: float, inch: float = SCREEN_INCH) -> float:
    """Height in millimetres of a capital when the page is shown ``times`` larger than the whole page fits."""
    return CAPITAL_MM * screen_height(inch) / PAGE_H_MM * times


def reach(letter_mm: float, arcmin: float) -> float:
    """The distance in metres at which a letter fills ``arcmin`` minutes of arc."""
    return letter_mm / tan(radians(arcmin / 60)) / 1000


def seat(distance_m: float, letter_mm: float, easy: float = EASY_ARCMIN, limit: float = LIMIT_ARCMIN) -> str:
    return EASY if distance_m <= reach(letter_mm, easy) else EFFORT if distance_m <= reach(letter_mm, limit) else NONE


def seats(letter_mm: float, easy: float = EASY_ARCMIN, limit: float = LIMIT_ARCMIN) -> tuple[int, int, int]:
    said = [seat(d, letter_mm, easy, limit) for d in ROWS_M]
    return tuple(said.count(k) * SEATS_PER_ROW for k in (EASY, EFFORT, NONE))


def shown(times: float) -> float:
    """The share of the page that is on the wall. It is the same for every screen of this shape."""
    wide = min(1.0, SCREEN_W_MM / (PAGE_W_MM * SCREEN_H_MM / PAGE_H_MM * times))
    return wide * min(1.0, 1 / times)


def dots(times: float, dots_high: int = DOTS_HIGH) -> int:
    """How many dots high a capital is. The size of the screen makes no difference to it."""
    return round(CAPITAL_MM / PAGE_H_MM * dots_high * times)


def book(letter_mm: float, easy: float = EASY_ARCMIN, limit: float = LIMIT_ARCMIN):
    a, b, c = seats(letter_mm, easy, limit)
    return ledger("The seats in the room", "seats", [("Read easily", a), ("Read with effort", b), ("Cannot read", c)], "The whole class", "arithmetic")


_TONE = {EASY: "good", EFFORT: "on", NONE: "warn"}
_SAID = {EASY: "easy", EFFORT: "effort", NONE: "can't"}
#: What the two bars under the seats measure at full length, in metres (they are drawn to the scale of the room).
BAR_M = 89 / 9


def _metres(d: float) -> str:
    """Rounded down, so that a bar never claims a row it does not reach."""
    return f"{floor(d * 10) / 10:.1f} m"


def _percent(times: float) -> int:
    return round(shown(times) * 100)


def _step(label: str, when: str, times: float, prose: dict[str, str], *, inch: float = SCREEN_INCH, hold: int = 3) -> dict:
    letter = capital(times, inch)
    near, far = reach(letter, EASY_ARCMIN), reach(letter, LIMIT_ARCMIN)
    a, b, c = seats(letter)
    here = _percent(times)
    looks = [look("wall-screen", f"{round(inch)} in", tone="second")]
    for i, d in enumerate(ROWS_M):
        s = seat(d, letter)
        looks.append(look(f"row-{i + 1}", _SAID[s], tone=_TONE[s], cells=[(_TONE[s], SEATS_PER_ROW)]))
    looks += [
        look("reach-easy", _metres(near), tone="good", fill=min(1, near / BAR_M)), look("reach-limit", _metres(far), tone="on", fill=min(1, far / BAR_M)),
        look("worksheet", f"{here}% on the wall", tone="second", cells=[("second", here), ("off", 100 - here)]),
        look("letter", f"{letter:.0f} mm", tone="second", fill=min(1, letter / 60)), look("dots", f"{dots(times)} high", tone="second"),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(letter), looks=looks,
                lit=["wall-screen", *(f"row-{i + 1}" for i in range(len(ROWS_M))), "reach-easy", "reach-limit", "worksheet", "letter", "dots"],
                readouts=[readout("seats that can read", f"{a + b} of {a + b + c}"), readout("a capital letter", f"{letter:.0f} mm, {dots(times)} dots"), readout("page on the wall", f"{here}%")])


def simulate() -> list[IdeaState]:
    all_rows = [f"row-{i + 1}" for i in range(len(ROWS_M))]
    return number([
        step(L, SETUP, "A screen as wide as a door is high", dict(
            novice="This is a classroom seen from above. The screen hangs on the wall at the left. It is 1.9 metres wide, and pupils can write on it with a finger or a pen. Thirty seats stand in front of it in six rows. "
                   "The first row is two metres away and the last nine and a half.",
            standard="The room from above, to scale from left to right: an 86-inch touch screen on the wall, 1.9 m wide, and six rows of five seats at 2 to 9.5 m.",
            expert="Plan view to scale. 86-inch 4K, 1.9 m wide; 6 × 5 seats, 2 to 9.5 m."),
             when="before the lesson", lit=["wall-screen", *all_rows, "touch", "speakers", "buttons", "small-computer"], looks=[look("wall-screen", "86 in", tone="second")]),
        step(L, SETUP, "How large a letter has to be", dict(
            novice="A letter looks smaller the further away you are. There is a rule for it: to be read easily, a letter needs 4.4 millimetres of height for every metre between it and the reader. With effort 2.9 will do. The two long bars "
                   "will show how far the letters on the screen reach, on the same scale as the seats above them.",
            standard="Legibility goes by the angle a letter fills. Fifteen minutes of arc reads easily and ten is the limit: 4.4 and 2.9 mm for every metre. The two bars under the seats show how far the letters reach, to the scale of the room.",
            expert="15 arcmin comfortable, 10 arcmin limit: 4.4 and 2.9 mm of character height per metre. Bars share the room's scale."),
             when="with a ruler", lit=["letter", "reach-easy", "reach-limit"],
             looks=[look("reach-easy", "4.4 mm a metre", tone="good"), look("reach-limit", "2.9 mm a metre")]),
        _step("The whole page on the wall", "09:00", 1, dict(
            novice="The teacher shows a whole sheet of paper, as high as the screen. Now a capital letter is one centimetre high. It is drawn with twenty dots from top to bottom and has clean edges. The first row reads it. Everyone else sees neat, sharp, tiny letters. More dots would not make them taller.",
            standard="One A4 worksheet at full height. Its capitals are 10 mm high and 20 dots tall, which is plenty. But 10 mm carries only 2.3 m with ease and not quite 3.5 at the limit, where the second row begins. Five seats of thirty can read. A sharper screen of the same size would change none of them.",
            expert="A4 full height: 10 mm caps, 20 px, 15 arcmin at 2.3 m. 5 of 30 seats. Angle-bound; more pixels change nothing."), hold=5),
        _step("Twice as large", "09:02", 2, dict(
            novice="The teacher zooms in. The letters are two centimetres high now, and four rows can read them, two of those with effort. Only half of the page is on the screen.",
            standard="At twice the size capitals are 20 mm. Two rows read easily, two with effort and two not at all, and half of the page has left the wall.",
            expert="2×: 20 mm caps, 10/10/10 seats, 50% of the page.")),
        _step("Three times", "09:04", 3, dict(
            novice="Three times as large, and nobody is left out any more, though the last two rows have to try hard. A little more than a quarter of the page can be seen.",
            standard="Three times the size reaches everybody: four rows with ease and the last two with effort. Now the page is wider than the screen as well, and 28% of it is left.",
            expert="3×: 30 mm caps, 20/10/0. Page clips in both axes, 28% visible.")),
        _step("Five times, and one exercise at a time", "09:06", 5, dict(
            novice="At five times the size the whole class reads without trouble. But only a tenth of the page fits on this very large screen. That is one exercise. The teacher has to push the page about for the rest of the lesson, or bring one that was made for a wall.",
            standard="Five times the size, 50 mm capitals, and every seat reads easily. The price is the page: a tenth of it is on the wall, one exercise at a time, and the teacher scrolls.",
            expert="5×: 50 mm caps, 30/0/0, 10% of the page. Content has to be authored for the wall."), hold=4),
        _step("The same on a smaller screen", "in the room next door", 5, dict(
            novice="Next door hangs a 55-inch screen with the same tenth of the page on it. Its letters are a third smaller, and the two rows at the back have to make an effort. That is what the larger screen buys: two rows.",
            standard="A 55-inch screen shows the same tenth of the page with letters of 32 mm. Four rows still read easily and the last two with effort. So the larger screen is worth two rows in this room, and nothing at all in a room four metres deep.",
            expert="55-inch, same crop: 32 mm caps, 20/10/0. The 86-inch buys the last two rows."), inch=55),
    ])


_SCREENS = [("55 inches, 4K", (55, DOTS_HIGH)), ("75 inches, 4K", (74.5, DOTS_HIGH)), ("86 inches, 4K", (SCREEN_INCH, DOTS_HIGH)), ("86 inches, 8K", (SCREEN_INCH, 2 * DOTS_HIGH))]


def _answer(times: float, screen: tuple[float, int], rule: tuple[int, int]):
    inch, high = screen
    letter = capital(times, inch)
    a, b, c = seats(letter, *rule)
    said = f"{a + b} of {a + b + c} seats can read, {a} of them easily, and {_percent(times)}% of the page is on the wall. A capital is {letter:.0f} mm high and {dots(times, high)} dots tall."
    return book(letter, *rule), said, "good" if c == b == 0 else "warn" if c else "on"


WHAT_IF = what_if(
    "Your screen, your letters",
    L(novice="Choose how large to show the page, which screen to hang and how strict to be. Compare the two 86-inch screens: twice as many dots, and not one more seat.",
      standard="Choose the size of the page, the screen and the rule. Between 4K and 8K at 86 inches no seat changes. Between 55 and 86 inches rows do.",
      expert="Zoom, panel, criterion. Resolution never moves a seat; diagonal and zoom do."),
    [("times", "The page is shown", [("Whole", 1), ("1.5 times as large", 1.5), ("Twice as large", 2), ("3 times", 3), ("4 times", 4), ("5 times", 5)], 0),
     ("screen", "The screen", _SCREENS, 2),
     ("rule", "How large a letter must look", [("15 minutes of arc, 10 at the limit", (EASY_ARCMIN, LIMIT_ARCMIN)), ("20 minutes of arc, 16 at the limit", (ANSI_EASY_ARCMIN, ANSI_LIMIT_ARCMIN))], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Read with effort",
    second="The screen and the letters on it",
    good="Read easily",
    warn="Cannot be read",
    ledger={"Read easily": "good", "Read with effort": "on", "Cannot read": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
