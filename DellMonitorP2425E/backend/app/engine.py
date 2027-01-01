"""Two screens of the same width, one of them 120 lines taller, and who gets those lines.

The ledger splits the 1,200 lines of the taller screen into menus, what is being
looked at, and lines that are black or not there. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import A4_MM, DOT_MM, FILM_LINES, LINES, MENU_LINES, ROW_LINES, SISTER_LINES
from .leveling import L

ACT_PHASE = "window"
ACT_TITLE = "The same table, the same menus, 120 lines more"
INTRO = L(
    novice="A computer screen is made of thin lines, one under the other. This monitor has 1,200 of them and its flatter sister has 1,080. Menus and the bar with the clock "
           "take the same number on both. Watch where the extra lines go when there is a table on the screen, and where they go when there is a film.",
    standard="The P2425E has 1,200 lines and its sister P2425H has 1,080, on glass of nearly the same width. Menus take the same share of both, so a table gets all 120 extra "
             "lines. A film gets none of them.",
    expert="16:10 against 16:9 at 1,920 wide: fixed chrome, so 11.1% more lines is 14.3% more rows. 16:9 video letterboxes.")


def menus(size: int = 100, base: int = MENU_LINES) -> int:
    """Lines that menus and bars take when everything is drawn at ``size`` percent."""
    return base * size // 100


def rows(lines: int, size: int = 100, base: int = MENU_LINES) -> int:
    """Whole table rows that fit under the menus. Never rounded up."""
    return max(0, (100 * lines - base * size) // (ROW_LINES * size))


def table(lines: int, size: int = 100, base: int = MENU_LINES) -> tuple[int, int, int]:
    """Menus, work and missing lines, out of the taller screen's 1,200."""
    m = menus(size, base)
    return m, lines - m, LINES - lines


def film() -> tuple[int, int, int]:
    """A 16:9 picture over the whole width: no menus, and what is left stays black."""
    return 0, FILM_LINES, LINES - FILM_LINES


def call() -> tuple[int, int, int]:
    """Somebody else's 16:9 screen, with the buttons of the call under it."""
    return LINES - FILM_LINES, FILM_LINES, 0


def sheet_lines() -> int:
    """How many lines a sheet of A4 covers at its real size."""
    return round(A4_MM / DOT_MM)


def book(parts: tuple[int, int, int]):
    m, work, gone = parts
    return ledger("Where the taller screen's lines go", "lines",
                  [("Menus and buttons", m), ("Your table or picture", work), ("Black, or not there", gone)], "Lines of the taller screen", "arithmetic")


def _stripes(top: int, middle: int, bottom: int, black: int = 0):
    """Runs of the drawn stripes, each of them 20 lines high."""
    s = ROW_LINES
    return [("off", black // s), ("second", top // s), ("on", middle // s), ("second", bottom // s), ("off", black // s)]


def _menus_on(lines: int, size: int = 100):
    m = menus(size)
    return _stripes(m * 2 // 3, lines - m, m // 3)


def _count(region: str, n: int, tone="on"):
    return look(region, f"{n} rows" if n else "no table", tone=tone if n else "off", fill=n * ROW_LINES / LINES)


def simulate() -> list[IdeaState]:
    flat_table = look("flat-glass", f"{rows(SISTER_LINES)} rows of the table", cells=_menus_on(SISTER_LINES))
    gap = look("missing", tone="off")
    a4 = sheet_lines()
    return number([
        step(L, SETUP, "Two screens of the same width", dict(
            novice="Here are two office monitors, drawn next to each other. Both are sold as 24 inches and both are 1,920 dots wide. The one on the right is the P2425E. It has 1,200 "
                   "lines of dots from top to bottom, and the one on the left has 1,080. One stripe on the map stands for 20 lines.",
            standard="Left the P2425H with 1,080 lines, right the P2425E with 1,200. Both are 1,920 dots wide and sold as 24 inches. One stripe on the map is 20 lines.",
            expert="P2425H, 1,920 x 1,080, and P2425E, 1,920 x 1,200. One stripe is 20 lines."),
             when="on the desk", lit=["flat-glass", "tall-glass", "missing", "stand"],
             looks=[gap, look("flat-glass", "1,080 lines", tone="on", cells=[("on", SISTER_LINES // ROW_LINES)]),
                    look("tall-glass", "1,200 lines", tone="on", cells=[("on", LINES // ROW_LINES)])]),
        step(L, SETUP, "A sheet of paper between them", dict(
            novice="A sheet of A4 paper held between the screens shows the difference. It is 297 mm high. The glass on the left is half a millimetre shorter than that, so the sheet "
                   "sticks out. On the right it fits at its real size, with 100 lines to spare.",
            standard=f"A sheet of A4 is 297 mm high and covers {a4:,} lines at its real size. The sister's glass is 296.46 mm, so the sheet doesn't quite fit. On the P2425E it does, "
                     f"with {LINES - a4} lines to spare.",
            expert=f"A4 at 1:1 needs {a4:,} lines: 296.46 mm is too short, 324 mm leaves {LINES - a4}."),
             when="a minute later", lit=["sheet", "flat-glass", "tall-glass"],
             looks=[gap, look("sheet", f"{a4:,} lines", tone="second"), look("flat-glass", "296 mm of glass", tone="warn", cells=[("on", SISTER_LINES // ROW_LINES)]),
                    look("tall-glass", "324 mm of glass", tone="good", cells=[("on", LINES // ROW_LINES)])]),
        step(L, ACT_PHASE, "A table on the flatter screen", dict(
            novice="A long table is opened on the left screen. The blue stripes are menus above it and the bar with the clock below. Together they take 240 lines, which is more than a fifth of this screen. "
                   "The yellow stripes are the table, and 42 rows can be seen.",
            standard="On the sister, menus and bars take 240 of 1,080 lines. That leaves 840 for the table: 42 rows of 20 lines.",
            expert="1,080 less 240 of chrome: 840 lines, 42 rows."),
             when="09:00", lit=["flat-glass", "rows-flat", "missing"], book=book(table(SISTER_LINES)),
             looks=[gap, flat_table, look("tall-glass", "not used yet", tone="off"), _count("rows-flat", rows(SISTER_LINES)), look("letters", "100%", tone="second")],
             readouts=[readout("rows you can see", str(rows(SISTER_LINES))), readout("lines for menus", str(menus()))]),
        step(L, ACT_PHASE, "The same table on the taller one", dict(
            novice="The same table on the right screen. The menus are no taller here, so they take the same 240 lines. They have already had their share, and every one of the 120 extra lines goes "
                   "to the table. There are 48 rows now. A ninth more lines has given a seventh more table.",
            standard="Same program, same letters, same 240 lines of menus. All 120 extra lines are table: 960 lines, 48 rows against 42. That is 14.3% more table from 11.1% more lines.",
            expert="Chrome is fixed, so +120 lines is +6 rows: 11.1% more height, 14.3% more content."),
             when="09:05", lit=["tall-glass", "laptop", "rows-tall", "rows-flat"], book=book(table(LINES)), hold=5,
             looks=[gap, flat_table, look("tall-glass", f"{rows(LINES)} rows of the table", cells=_menus_on(LINES)), look("laptop", "a table"),
                    _count("rows-flat", rows(SISTER_LINES)), _count("rows-tall", rows(LINES), "good"), look("letters", "100%", tone="second")],
             lines=[line("laptop", "tall-glass", tone="on", weight=0.6)],
             readouts=[readout("rows you can see", str(rows(LINES))), readout("lines for menus", str(menus()))]),
        step(L, ACT_PHASE, "A film, and two black bars", dict(
            novice="At noon a film fills both screens from edge to edge. A film has the shape of the left one. On the right it can't get any larger, because it already reaches both sides. "
                   "So there is a black bar above it and another below, and the 120 lines are wasted.",
            standard="A 16:9 film needs 1,080 lines at this width. It fills the sister exactly. On the P2425E it is the same size, with 60 black lines above and 60 below.",
            expert="16:9 video: 1,080 active, 60 + 60 letterbox. No gain."),
             when="12:30", lit=["tall-glass", "flat-glass", "laptop"], book=book(film()), hold=4,
             looks=[gap, look("flat-glass", "a film, no bars", cells=[("on", SISTER_LINES // ROW_LINES)]),
                    look("tall-glass", "a film, 120 lines black", tone="warn", cells=_stripes(0, FILM_LINES, 0, black=(LINES - FILM_LINES) // 2)),
                    look("laptop", "a film"), _count("rows-flat", 0), _count("rows-tall", 0)],
             lines=[line("laptop", "tall-glass", tone="on", weight=0.6)],
             readouts=[readout("size of the film", "the same on both"), readout("black lines", str(film()[2]))]),
        step(L, ACT_PHASE, "A call, with the buttons underneath", dict(
            novice="In the afternoon a colleague shows their screen in a video call. Theirs has the shape of a film too. On the right the 120 lines below it are just enough for the buttons of the call. "
                   "On the left the buttons lie on top of the picture and hide part of it.",
            standard="A colleague shares a 16:9 screen. It takes 1,080 lines at full width, and on the P2425E the buttons of the call sit in the 120 lines under it. On the sister they cover the picture.",
            expert="16:9 share at 1:1 plus 120 lines of call controls. On 16:9 glass the controls overlay."),
             when="15:00", lit=["tall-glass", "laptop"], book=book(call()),
             looks=[gap, look("flat-glass", "buttons on the picture", tone="warn", cells=_stripes(0, SISTER_LINES - 120, 120)),
                    look("tall-glass", "buttons under the picture", tone="good", cells=_stripes(0, FILM_LINES, 120)), look("laptop", "a call"),
                    _count("rows-flat", 0), _count("rows-tall", 0)],
             lines=[line("laptop", "tall-glass", tone="on", weight=0.6)],
             readouts=[readout("lines for the buttons", str(call()[0])), readout("black lines", "0")]),
        step(L, ACT_PHASE, "Larger letters take it all back", dict(
            novice="By evening the eyes are tired, and everything on the right screen is set a quarter larger. Now the menus take 300 lines and each row takes 25. Only 36 rows are left. That is "
                   "fewer than the flatter screen shows with ordinary letters. A taller screen helps only as long as the letters stay the same.",
            standard="The P2425E is set to 125%. Menus take 300 lines and a row takes 25, so 36 rows remain, six fewer than the sister shows at 100%. A stripe on the map is still 20 lines. The letters cost twice what the shape had given.",
            expert="125% scaling: 300 of chrome, 25 per row, 36 rows. Below 1,080 lines at 100%."),
             when="18:00", lit=["tall-glass", "letters", "rows-tall", "rows-flat"], book=book(table(LINES, 125)), hold=4,
             looks=[gap, flat_table, look("tall-glass", f"{rows(LINES, 125)} larger rows", tone="warn", cells=_menus_on(LINES, 125)), look("laptop", "a table"),
                    _count("rows-flat", rows(SISTER_LINES)), _count("rows-tall", rows(LINES, 125), "warn"), look("letters", "125%", tone="warn")],
             lines=[line("laptop", "tall-glass", tone="on", weight=0.6)],
             readouts=[readout("rows you can see", str(rows(LINES, 125))), readout("lines for menus", str(menus(125)))]),
    ])


def _answer(base: int, size: int):
    here, there, plain = rows(LINES, size, base), rows(SISTER_LINES, size, base), rows(SISTER_LINES, 100, base)
    said = f"You see {here} rows here and {there} on the flatter screen, {100 * (here - there) / there:.0f}% more at the same size of letters."
    if size > 100:
        verb = "still more than" if here > plain else "exactly" if here == plain else "fewer than"
        said += f" That is {verb} the {plain} rows the flatter one shows with ordinary letters."
    return book(table(LINES, size, base)), said, "good" if here > plain else "on" if here == plain else "warn"


WHAT_IF = what_if(
    "Your menus, your letters",
    L(novice="Choose how much of the screen your program's menus take, and how large you set the letters. The more the menus take, the more the extra lines are worth. Find the size "
             "of letters at which the taller screen has nothing left to give.",
      standard="Choose the lines your menus take and the size of the letters. The gain grows with the menus. With 240 lines of menus it is used up at 110%.",
      expert="Rows against chrome and scaling. Break-even with 1,080 at 100% is 110% for 240 lines of chrome."),
    [("menus", "Lines that menus take", [(str(n), n) for n in (120, 180, 240, 300, 360)], 2),
     ("size", "Size of everything", [(f"{n}%", n) for n in (100, 105, 110, 115, 125, 150)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A table or a picture, and where it comes from",
    second="Menus, buttons, letters, or a sheet of paper",
    good="The better fit",
    warn="Something covered, wasted or too small",
    off="Black, not there, or not used",
    ledger={"Menus and buttons": "second", "Your table or picture": "on", "Black, or not there": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert table(LINES)[1] == 960 and rows(LINES) == 48 and rows(SISTER_LINES) == 42
