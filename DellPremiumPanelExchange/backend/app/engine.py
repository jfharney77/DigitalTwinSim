"""100 monitors, six with a fault, and two lists of what a buyer has to accept.

The ledger splits the 100 into monitors without a fault, monitors that keep one
and monitors that were exchanged. The rule is ``goes_back``; everything else counts.
"""

from __future__ import annotations

from dataclasses import dataclass

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BETTER, CHEAPER, LARGE_ALIENWARE, TWO_LIT, Allowed
from .leveling import L

ACT_PHASE = "one-dot"
ACT_TITLE = "Unpack 100 monitors, and see which ones go back"
INTRO = L(
    novice="A screen is made of millions of tiny lamps, and in a few screens one lamp is broken. It may be stuck on, or it may never come on. Dell has a list that says which screens it "
           "takes back. Watch 100 new monitors being looked at with two of these lists, and see which kind of fault counts.",
    standard="A 4K screen has 24.9 million lamps, and no maker promises that all of them work. On Dell's better monitors one lamp that is always lit is enough for another monitor, and "
             "five that are always dark are not.",
    expert="Premium Panel Exchange: zero bright subpixels, up to 5 dark, for the warranty term. Compared with the standard list.")

BATCH = 100
#: The faults in the story: (always lit, always dark) for each monitor that has one.
FAULTY = ((1, 0), (0, 2), (0, 2), (0, 2), (0, 2), (0, 6))
#: What comes by itself later on two sound monitors.
LATE_LIT, LATE_DARK = (1, 0), (0, 1)


def goes_back(allowed: Allowed, lit: int, dark: int) -> bool:
    return lit > allowed.lit or dark > allowed.dark or lit + dark > allowed.total


@dataclass(frozen=True)
class Count:
    sound: int
    kept: int
    exchanged: int
    lit_left: int
    dark_left: int


def sort_out(faulty, allowed: Allowed | None, batch: int = BATCH) -> Count:
    """What becomes of a batch under a list; ``None`` before anybody has asked for anything."""
    back = [f for f in faulty if allowed is not None and goes_back(allowed, *f)]
    kept = [f for f in faulty if f not in back]
    return Count(batch - len(faulty), len(kept), len(back), sum(f[0] for f in kept), sum(f[1] for f in kept))


def book(c: Count):
    return ledger("What became of the 100 monitors", "monitors", [("Without a fault", c.sound), ("Kept, with a fault", c.kept), ("Exchanged", c.exchanged)], "All monitors", "arithmetic")


#: Where the faults sit on the two drawings of 14 by 9 cells, always the same places.
CELLS = 14 * 9
LIT_AT = 46
DARK_AT = (17, 39, 65, 78, 100, 116)


def _dark_picture(lit: int):
    return [("off", LIT_AT), ("on", 1), ("off", CELLS - LIT_AT - 1)] if lit else [("off", CELLS)]


def _white_picture(dark: int):
    runs, at = [], 0
    for spot in DARK_AT[:dark]:
        runs += [("second", spot - at), ("off", 1)]
        at = spot + 1
    return [*runs, ("second", CELLS - at)]


def _step(label: str, when: str, prose: dict[str, str], faulty, allowed: Allowed | None, *, listed: str, lit: int, dark: int, year: float, hold: int = 3) -> dict:
    """``lit`` and ``dark`` are the two monitors drawn large on this step."""
    c = sort_out(faulty, allowed)
    looks = [
        look("dark-picture", f"{lit} always lit" if lit else "no fault to see", tone="on" if lit else "off", cells=_dark_picture(lit)),
        look("white-picture", f"{dark} always dark", tone="second", cells=_white_picture(dark)),
        look("hundred", f"{c.exchanged} exchanged", tone="on" if c.exchanged else "warn", cells=[("good", c.sound), ("warn", c.kept), ("on", c.exchanged)]),
        look("warranty", "first day" if year < 0.1 else f"year {int(year) + 1}", tone="second", fill=max(0.01, year / 3)),
        look("which-list", listed, tone="on" if allowed else "off"),
    ]
    lines, on = [], ["dark-picture", "white-picture", "hundred"]
    if allowed:
        on += ["lit-allowed", "dark-allowed", "which-list"]
        looks += [look("lit-allowed", f"{allowed.lit} allowed", tone="good" if allowed.lit else "on", cells=[("good", allowed.lit)]),
                  look("dark-allowed", f"{allowed.dark} allowed", tone="good", cells=[("good", allowed.dark)])]
        if lit:
            lines.append(line("dark-picture", "lit-allowed", tone="on"))
            if goes_back(allowed, lit, 0):
                lines.append(line("lit-allowed", "exchange", tone="on", weight=0.6))
        if dark:
            lines.append(line("white-picture", "dark-allowed", tone="second"))
            if goes_back(allowed, 0, dark):
                lines.append(line("dark-allowed", "exchange", tone="on", weight=0.6))
        if len(lines) > bool(lit) + bool(dark):
            on.append("exchange")
        looks.append(look("exchange", f"{c.exchanged} so far", tone="on" if "exchange" in on else "off"))
    dots = f"{c.lit_left} lit, {c.dark_left} dark"
    return step(L, ACT_PHASE, label, prose, when=when, lit=on, looks=looks, lines=lines, hold=hold, book=book(c),
                readouts=[readout("exchanged", f"{c.exchanged} of {BATCH}"), readout("faulty lamps left on the desks", dots)])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One point is three lamps", dict(
            novice="Go very close to a screen and each point turns out to be three tiny lamps: red, green and blue. Mixed together they make every color. A 4K screen has almost 8.3 million "
                   "points, so it has nearly 25 million lamps. A few screens leave the factory with one that is stuck.",
            standard="Each pixel is three lamps: red, green and blue. A 4K screen has 8,294,400 pixels, so 24,883,200 lamps. No factory gets every one right on every screen at an ordinary price.",
            expert="3 subpixels per pixel: 24,883,200 on a UHD panel."),
             when="under a magnifying glass", lit=["one-pixel"], looks=[look("one-pixel", "3 lamps", cells=[("warn", 1), ("good", 1), ("second", 1)])]),
        step(L, SETUP, "The same screen on black and on white", dict(
            novice="A lamp can be stuck in two ways. If it is always lit, you see it as a bright speck whenever the picture is dark. If it is always dark, it is a tiny speck on a "
                   "white page. Our map has no white, so the white page is drawn in light blue. Each kind hides in the other picture.",
            standard="A lamp that is always lit shows in dark pictures. One that is always dark shows on a white page, drawn here in light blue. Each kind disappears in the other picture.",
            expert="Stuck-on subpixels show on black, stuck-off ones on white (drawn light blue here)."),
             when="the same evening", lit=["dark-picture", "white-picture"],
             looks=[look("dark-picture", "1 always lit", cells=_dark_picture(1)), look("white-picture", "2 always dark", tone="second", cells=_white_picture(2))]),
        _step("100 monitors are unpacked", "first day", dict(
            novice="An office unpacks 100 new monitors and looks at each one on black and on white. Ninety-four are perfect, in green. Six have a fault, in orange: one has a lit speck, four have "
                   "two dark ones each, and one has six dark ones. These numbers are made up, since Dell doesn't publish any.",
            standard="Of 100 new monitors 94 are without a fault. One has a lit lamp, four have 2 dark ones and one has 6. The numbers are illustrative; Dell publishes none.",
            expert="Illustrative batch: 94 clean, 1 × 1 bright, 4 × 2 dark, 1 × 6 dark."),
              FAULTY, None, listed="none yet", lit=1, dark=2, year=0),
        _step("The list for the cheaper series", "first day", dict(
            novice="Suppose these were Dell's cheaper monitors. Their list allows up to five faults of either kind. Only the monitor with six goes back, in yellow. The one with the lit "
                   "speck stays on somebody's desk, and Dell calls it sound.",
            standard="On the list for the SE, IN and Pro E series, five faults are allowed, lit or dark. Only the monitor with 6 dark lamps goes back. The one with a lit lamp stays.",
            expert="Standard list, 5 bright, 5 dark, 5 total: only the 6-dark unit is exchanged."),
              FAULTY, CHEAPER, listed="cheaper series", lit=1, dark=6, year=0),
        _step("The better list: one lit lamp is enough", "first day", dict(
            novice="Now suppose they were Dell's better monitors. The first row of places is empty: not one lit speck is allowed. One lamp in almost 25 million is enough, and another monitor is "
                   "sent. But look at the second row. Five dark ones are still allowed, so the four monitors with two dark specks stay where they are. That is the price of this list.",
            standard="With Premium Panel Exchange no lit lamp is allowed, so one in 24.9 million is enough for another monitor. Up to five dark ones are still allowed, and the four monitors "
                     "with 2 stay on their desks.",
            expert="PPE, 0 bright, 5 dark: the 1-bright unit goes too. Four units with 2 dark remain in spec."),
              FAULTY, BETTER, listed="better series", lit=1, dark=2, year=0, hold=5),
        _step("A lit speck in the third year", "year 3", dict(
            novice="More than two years later a lamp gets stuck on one of the good monitors, and it is lit. The promise runs as long as the warranty, so this monitor is exchanged like the one on "
                   "the first day.",
            standard="In the third year a lamp on a sound monitor sticks and stays lit. The promise holds for the whole warranty, so it is exchanged as on the first day.",
            expert="Late bright subpixel in year 3: covered for the warranty term."),
              (*FAULTY, LATE_LIT), BETTER, listed="better series", lit=1, dark=2, year=2.3),
        _step("A dark speck in the same year", "year 3", dict(
            novice="A few weeks later a lamp dies on another monitor and stays dark. One dark lamp is allowed, so nothing happens. The owner has a new speck on every white page and no claim to "
                   "another monitor. Five people now live with a fault that the list calls none.",
            standard="Another monitor gets one dark lamp. That is within the five, so it stays. Five of the 100 now keep a fault, and none of them has a lit lamp.",
            expert="Late dark subpixel: within limits, not exchanged. 5 kept, 9 dark, 0 bright."),
              (*FAULTY, LATE_LIT, LATE_DARK), BETTER, listed="better series", lit=0, dark=1, year=2.5, hold=4),
    ])


def _s(n: int, kind: str) -> str:
    return f"{n} {kind} {'lamp' if n == 1 else 'lamps'}"


def _answer(allowed: Allowed, lit: int, dark: int):
    faults = lit + dark
    back = goes_back(allowed, lit, dark)
    # Yours takes the place of the monitor with the lit lamp; the other five faulty ones are those of the story.
    kept = book(sort_out(((lit, dark), *FAULTY[1:]) if faults else FAULTY[1:], allowed))
    if not faults:
        return kept, "Nothing is wrong with this one, so there is nothing to ask for.", "good"
    if not back:
        seen = " and ".join(_s(n, kind) for n, kind in ((lit, "lit"), (dark, "dark")) if n)
        return kept, f"It stays with you: {seen} {'is' if faults == 1 else 'are'} within what this list allows.", "warn"
    if lit > allowed.lit:
        why = f"{_s(lit, 'lit')}, and this list allows {allowed.lit or 'none'}"
    elif dark > allowed.dark:
        why = f"{_s(dark, 'dark')}, and this list allows {allowed.dark}"
    else:
        why = f"{faults} faults together, and this list allows {allowed.total}"
    return kept, f"Dell sends another monitor: it has {why}.", "good"


WHAT_IF = what_if(
    "Look at your own monitor",
    L(novice="Count the specks on a black picture and on a white one, and choose which list your monitor falls under. It takes the place of the one with the lit lamp among the 100. Look for the smallest fault that gets you another monitor on each list.",
      standard="Choose a list and the faults you can see. Your monitor takes the place of the one with the lit lamp among the 100; the other five with a fault stay as they are. On the better list the turning point is one lit lamp or six dark ones.",
      expert="Pixel policy lookup: list, bright count, dark count."),
    [("list", "Dell's list for", [("UltraSharp, Pro P, S from 2020", BETTER), ("SE, IN, Pro E", CHEAPER), ("AW2526HL, AW2726DL", TWO_LIT), ("AW5520QF, AW3926QW", LARGE_ALIENWARE)], 0),
     ("lit", "Always lit", [(str(n), n) for n in (0, 1, 2, 3, 6)], 1),
     ("dark", "Always dark", [(str(n), n) for n in (0, 1, 2, 5, 6, 12, 13)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Exchanged, or a lamp that is always lit",
    second="A white page, the warranty, or a blue lamp",
    good="Without a fault, allowed, or a green lamp",
    warn="Kept, with a fault; or a red lamp",
    off="A dark lamp or picture, or not in use",
    ledger={"Without a fault": "good", "Kept, with a fault": "warn", "Exchanged": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
