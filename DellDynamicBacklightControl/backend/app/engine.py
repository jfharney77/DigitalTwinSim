"""A lamp, a hundred shutters and a picture: how much light reaches the eye, is swallowed, or is never made.

A square is as bright as the lamp allows through its shutter. With the control on,
the lamp gives only what the brightest square needs.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, bar, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FILM, FILM_BRIGHT, LAMP_MAX, SQUARES, WINDOW
from .leveling import L

ACT_PHASE = "lamp-and-blind"
ACT_TITLE = "One lamp, a hundred shutters, and a white window"
INTRO = L(
    novice="Behind a laptop's screen there is a lamp, and in front of it are millions of tiny shutters. A dark picture is made by shutting them, so most of the light is made for nothing. Some laptops turn the lamp down and open the shutters "
           "wider, and the picture stays the same. See how much that saves, and why the screen seems to breathe when something white appears.",
    standard="In a dark picture a laptop's lamp burns for nothing, because the shutters in front of it swallow most of the light. Dynamic Backlight Control turns the lamp down. It works until something white needs the whole lamp.",
    expert="Content-adaptive backlight: dim to the peak pixel, compensate in the panel, and jump back on white.")

WHITE = 100


def film_squares() -> int:
    """How many squares of the film are bright."""
    return sum(row.count("X") for row in FILM)


def squares(window: bool, page: bool = False) -> list[float]:
    """How bright each square ought to be, in reading order."""
    row, first, last = WINDOW
    return [WHITE if page or (window and r == row and first <= c <= last) else FILM_BRIGHT if mark == "X" else 0
            for r, line_ in enumerate(FILM) for c, mark in enumerate(line_)]


def lamp_for(brightest: float, control: bool) -> float:
    """The lamp's setting: everything, or only what the brightest square needs."""
    return brightest if control else LAMP_MAX


def light(wanted: list[tuple[float, float]], lamp: float) -> tuple[float, float, float]:
    """Parts of light that arrive, are swallowed, and are never made, for ``(share of the screen, brightness wanted)``."""
    arrive = round(sum(share * min(want, lamp) for share, want in wanted), 2)
    return arrive, round(lamp - arrive, 2), round(LAMP_MAX - lamp, 2)


def book(parts: tuple[float, float, float]):
    return ledger("The light the lamp could give", "parts", [("Reaches your eye", parts[0]), ("Swallowed by the shutters", parts[1]), ("Never made", parts[2])], "All of it", "arithmetic")


def _tone(level: float) -> str:
    return "off" if level == 0 else "on" if level == WHITE else "second"


def _step(label: str, when: str, prose: dict[str, str], *, control: bool, window: bool = False, page: bool = False, late: bool = False, hold: int = 3) -> dict:
    """``late`` is the moment in which the window is there and the lamp hasn't followed yet."""
    want = squares(window, page)
    lamp = lamp_for(FILM_BRIGHT if late else max(want), control)
    seen = [min(v, lamp) for v in want]
    parts = light([(1 / SQUARES, v) for v in want], lamp)
    arrive, swallowed, saved = parts
    lit = {_tone(v) for v in seen}
    looks = [
        look("lamp", f"{lamp:g}%", tone=_tone(lamp), fill=lamp / LAMP_MAX),
        look("shutters", "all wide open" if page else "wide or shut" if lamp < LAMP_MAX else "half or shut" if not window else "wide for white", tone=_tone(max(seen) / lamp * WHITE), cells=[(_tone(v / lamp * WHITE), 1) for v in seen]),
        look("picture", "white page" if page else "white is gray" if late else "white is white" if window else "dark film", tone="on" if "on" in lit else "second", cells=[(_tone(v), 1) for v in seen]),
        look("brightest", f"wants {max(want):g}%", tone=_tone(max(want))),
        look("switch", "on" if control else "off", tone="good" if control else "off"),
        look("control", ("still at 50%" if late else f"lamp to {lamp:g}%") if control else "does nothing", tone="good" if control else "off"),
    ]
    lines = [line("lamp", "shutters", tone=_tone(lamp), weight=lamp / LAMP_MAX), line("shutters", "picture", tone="on" if "on" in lit else "second", weight=max(arrive / LAMP_MAX, 0.12)), line("picture", "brightest", tone="good" if control else "off", moving=control, weight=0.2)]
    lines += [line("brightest", "switch", tone="good" if control else "off", moving=control, weight=0.2)]
    if control:
        lines += [line("switch", "control", tone="good", weight=0.2), line("control", "lamp", tone="good", weight=0.2)]
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, looks=looks, lines=lines, book=book(parts), lit=["lamp", "shutters", "picture", "light", "brightest", "switch", "control"],
                bars=[bar("light", LAMP_MAX, [("on", arrive, f"{arrive:g} arrive"), ("warn", swallowed, f"{swallowed:g} swallowed"), ("good", saved, f"{saved:g} never made")])],
                readouts=[readout("lamp", f"{lamp:g}%"), readout("brightest place, wanted and shown", f"{max(want):g}% and {max(seen):g}%")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A lamp behind, shutters in front", dict(
            novice="A laptop's screen makes no light in its picture. Behind it is one lamp for the whole screen. In front of the lamp is a field of tiny shutters, drawn here as a hundred squares. A square is bright when its shutter is wide open "
                   "and black when it is shut. The lamp burns behind all of them.",
            standard="One lamp lights the whole screen from behind. Each point has a shutter of liquid crystal that lets through as much light as the picture needs. Black means that the shutter is closed, and the lamp burns all the same.",
            expert="Single-zone LCD: a global backlight, modulated per pixel."),
             when="how a screen works", lit=["lamp", "shutters", "picture"], looks=[look("lamp", "100%", fill=1), look("shutters", "one each"), look("picture", "")],
             lines=[line("lamp", "shutters", weight=1), line("shutters", "picture")]),
        step(L, SETUP, "Somebody looks for the brightest place", dict(
            novice="This laptop has a control that looks at the picture all the time and asks one question: how bright is its brightest place? The lamp never has to be brighter than that. It sets the lamp accordingly. On some laptops there is a "
                   "switch for it in the BIOS, the settings below Windows.",
            standard="Dynamic Backlight Control looks at the picture, finds its brightest place and sets the lamp to suit. Some models have a switch for it in the BIOS, and others don't.",
            expert="DBC: peak detection drives the backlight level. BIOS toggle on some models."),
             when="what Dell has added", lit=["brightest", "switch", "control"], looks=[look("brightest", "how bright?", tone="good"), look("switch", "on", tone="good"), look("control", "sets the lamp", tone="good")],
             lines=[line("picture", "brightest", tone="good", weight=0.2), line("brightest", "switch", tone="good", weight=0.2), line("switch", "control", tone="good", weight=0.2), line("control", "lamp", tone="good", weight=0.2)]),
        _step("A white page", "in the morning", dict(
            novice="You are reading a white page. Every shutter is wide open, and all the light goes through. The control is on and finds nothing to save, since white needs the whole lamp. On an ordinary day of letters and tables it is like this most of the "
                   "time.",
            standard="A white page needs the whole lamp and every shutter wide open. All 100 parts reach the eye. The control is on and has nothing to do.",
            expert="Full-white: peak 100%, no headroom, no saving."), control=True, page=True),
        _step("A dark film, without the control", "in the evening", dict(
            novice="Now a dark film: a moon over a mountain. Its bright places are only half as bright as white. The control is switched off, so the lamp burns as for the white page. Of 100 parts of light 20 reach you. The other 80 run into shut or "
                   "half-shut shutters, and the battery has paid for them.",
            standard="A dark film with the control off. The brightest places are at half, and the rest is black. 20 of 100 parts arrive, and the shutters swallow 80.",
            expert="APL 20%, peak 50%, backlight 100%: 80% absorbed in the panel."), control=False),
        _step("The same film, with the control", "the same minute", dict(
            novice="The control is on. It sees that nothing in the picture is brighter than half, turns the lamp down to half, and the shutters in the bright places open from half to wide. Look at the picture: it is the same. But half of the light was "
                   "never made, and that part the battery keeps.",
            standard="The lamp goes to half, and the shutters in the bright places open from half to wide. The same 20 parts arrive, and the picture is the same. 50 parts were never made.",
            expert="Backlight 50%, pixel drive doubled: identical luminance, half the backlight power."), control=True, hold=5),
        _step("A small white window opens", "a moment later", dict(
            novice="A message pops up, a small white window in the dark film. Its shutters are wide open, and still it is only gray, because the lamp behind it is at half. White needs the whole lamp. For a moment the window is as dull as the moon.",
            standard="A white window opens on 5 of the 100 squares. Its shutters are wide open, but the lamp is at half, so white comes out as gray until the lamp follows. Dell's article gives no time for that.",
            expert="5% white window, backlight still at 50%: white clipped to 50% until the loop reacts."), control=True, window=True, late=True, hold=4),
        _step("The lamp has caught up", "just after that", dict(
            novice="The lamp has jumped back to full, and the window is white. The film's shutters have gone back to half at the same time, so that the film should look as before. If they are a little late, the whole picture flares up, and the "
                   "screen seems to breathe. The saving is gone, all of it, for a twentieth of the screen. There is only one lamp.",
            standard="The lamp is at full, and white is white. All of the saving is gone, for 5% of the screen, because one lamp serves every square. If lamp and shutters don't change in the same instant, one sees the screen brighten and darken. That "
                     "is what people report, most of all with white beside black.",
            expert="Backlight back at 100%, film pixels re-halved. Zero saving for 5% white; any skew is visible as pumping."), control=True, window=True, hold=4),
    ])


def _answer(control: bool, bright: int, white: int):
    share = film_squares() / SQUARES
    wanted = [(white / 100, WHITE), ((1 - white / 100) * share, bright)]
    lamp = lamp_for(WHITE if white else bright, control)
    parts = light(wanted, lamp)
    saved = parts[2]
    if saved:
        said, tone = f"The lamp goes down to {lamp:g}%, and the picture looks the same.", "good"
    elif white == 100:
        said, tone = "Nothing can be saved on a white page, and nothing is wasted either.", "on"
    elif not control:
        said, tone = f"The lamp burns in full, and {parts[1]:g} of its 100 parts are swallowed.", "off"
    else:
        said, tone = f"Nothing is saved: the white window on {white}% of the screen needs the whole lamp.", "warn"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Put your own picture on the screen",
    L(novice="Choose whether the control is on, how bright the bright places of the film are, and how much of the screen a white window covers. Try the smallest window first, and see what is left of the saving.",
      standard="Choose the switch, the film's brightest places and the size of a white window. The lamp is shown after it has followed. Any white at all brings the saving to nothing.",
      expert="DBC state, peak level, white area. Settled state. Single zone, so any full-white pixel removes the headroom."),
    [("control", "Dynamic Backlight Control", [("off", False), ("on", True)], 1),
     ("bright", "Bright places of the film", [(f"{n}% of white", n) for n in (25, FILM_BRIGHT, 75)], 1),
     ("white", "White window", [("none", 0), ("5% of the screen", 5), ("25%", 25), ("50%", 50), ("the whole screen", 100)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Full light, wide open, or light that arrives",
    second="Half the light, or half open",
    good="The control at work, and light it saves",
    warn="Light swallowed by the shutters",
    off="Black, shut, or switched off",
    ledger={"Reaches your eye": "on", "Swallowed by the shutters": "warn", "Never made": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
