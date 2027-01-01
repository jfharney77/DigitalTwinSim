"""One office of 30 laptops, three pens one after another: on how many does the pen write?

A pen writes when it is sending the kind of signal the screen listens for and its
battery is not empty. The ledger splits the 30 laptops into those on which it
writes and those that do not notice it.
"""

from __future__ import annotations

from dataclasses import dataclass

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AES, LIFE_MONTHS, LIFE_MONTHS_MPP, MPP, OFFICE, USI, WGP
from .leveling import L

ACT_PHASE = "match"
ACT_TITLE = "One pen after another, on thirty laptops"
INTRO = L(
    novice="A pencil writes on any paper. A pen for a laptop writes on nothing until the screen has noticed it, and a screen notices only one kind of pen. Follow three "
           "pens through an office with thirty laptops of three kinds, and count on how many each of them leaves a line.",
    standard="A laptop pen sends a signal from its tip, and a screen listens for one kind of signal only. The PN526 sends five kinds. Three pens go through an office of "
             "30 laptops here, and the ledger counts the laptops that notice each one.",
    expert="Pen protocol against digitizer: AES, WGP, USI 2.0, MPP 2.0. PN526 covers all of them; MPP costs a third of the battery life.")


@dataclass(frozen=True)
class Pen:
    """The kinds a pen knows, and the ones it sends when it comes out of its box."""

    knows: tuple[str, ...]
    sends: tuple[str, ...]


SINGLE = Pen((AES, WGP), (AES, WGP))
OLDER = Pen((AES, MPP), (AES,))
FIVE = Pen((AES, WGP, MPP, USI), (AES, WGP, MPP, USI))


def life(screen: str) -> int:
    """Months one battery lasts, by the kind of signal in use."""
    return LIFE_MONTHS_MPP if screen == MPP else LIFE_MONTHS


def writes(pen: Pen, screen: str, switched: bool = False, months: int = 0) -> bool:
    """Whether the pen leaves a line. ``switched`` means its owner has set it to the screen's kind, if it knows it."""
    kinds = pen.knows if switched else pen.sends
    return screen in kinds and months <= life(screen)


def count(pen: Pen, office: dict[str, int], switched: bool = False, months: int = 0) -> tuple[int, int]:
    """Laptops on which the pen writes, and laptops that do not notice it."""
    good = sum(n for screen, n in office.items() if writes(pen, screen, switched, months))
    return good, sum(office.values()) - good


def book(good: int, dead: int):
    return ledger("What the pen in hand does", "laptops", [("It writes", good), ("Not noticed", dead)], "Laptops in the office", "arithmetic")


_SIGNALS = {"sig-aes1": AES, "sig-aes2": AES, "sig-mpp": MPP, "sig-usi": USI, "sig-wgp": WGP}
_PLACE = {AES: "aes", MPP: "mpp", USI: "usi"}


def _step(label: str, when: str, pen: Pen, prose: dict[str, str], board: str, switched: bool = False, months: int = 0, hold: int = 3,
          extra: tuple[str, ...] = ()) -> dict:
    good, dead = count(pen, OFFICE, switched, months)
    looks, lines = [], []
    for sid, kind in _SIGNALS.items():
        if kind not in pen.knows:
            looks.append(look(sid, "not known", tone="off"))
        elif kind in OFFICE and months > life(kind):
            looks.append(look(sid, "battery empty", tone="warn"))
        elif kind in OFFICE and writes(pen, kind, switched, months):
            looks.append(look(sid, "sent", tone="on"))
            lines.append(line(sid, f"glass-{_PLACE[kind]}", tone="on", weight=0.5))
        else:
            looks.append(look(sid, "idle", tone="second"))
    for kind, n in OFFICE.items():
        ok = writes(pen, kind, switched, months)
        looks.append(look(f"glass-{_PLACE[kind]}", "hears it" if ok else "hears nothing", tone="good" if ok else "warn"))
        looks.append(look(f"laptops-{_PLACE[kind]}", f"{n if ok else 0} of {n} write", tone="good" if ok else "warn", cells=[("good" if ok else "warn", n)]))
    empty = months > LIFE_MONTHS_MPP
    looks += [look("signal-board", board, tone="on"),
              look("battery", "new" if not months else "MPP: empty", tone="warn" if empty else "good", fill=max(0.0, 1 - months / LIFE_MONTHS)),
              look("months", f"{months} of {LIFE_MONTHS}", tone="warn" if empty else "on", fill=months / LIFE_MONTHS)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["pen", "signal-board", *[f"laptops-{p}" for p in _PLACE.values()], *extra], looks=looks, lines=lines, hold=hold,
                book=book(good, dead), readouts=[readout("laptops the pen writes on", f"{good} of {good + dead}"), readout("messages on the others", "none")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "The tip sends a signal", dict(
            novice="A pen for a laptop has no ink. It has a battery and a small circuit, and its tip sends out a weak electrical signal. How hard the hand presses and which "
                   "button is held travel along with it.",
            standard="The pen runs on one AAAA battery. A small board makes a weak electrical signal, the tip sends it out, and the pressure and the two buttons travel along with it.",
            expert="Active stylus: AAAA cell, tip transmitter, 4,096 pressure levels, two barrel buttons."),
             when="out of the box", lit=["pen", "tip", "pressure", "signal-board", "battery"],
             looks=[look("battery", "new", tone="good", fill=1)]),
        step(L, SETUP, "A screen listens for one kind", dict(
            novice="Behind the glass of a laptop with a pen screen lies a fine grid that feels fingers. It also listens for a pen, and it is built to know one kind of signal. "
                   "Several companies made up such signals, so there are several kinds. A laptop without a pen screen notices no pen at all. This office has three kinds "
                   "of laptop.",
            standard="The touch layer of a pen screen listens for one kind of signal, chosen when the laptop was designed. This office has 12 laptops that listen for AES, 12 for MPP "
                     "and 6 Chromebooks for USI. A screen without pen support notices no pen at all.",
            expert="Digitizer protocol is fixed per laptop. Fleet: 12 AES, 12 MPP, 6 USI. Touch-only panels take none."),
             when="the same morning", lit=["glass-aes", "glass-mpp", "glass-usi", "laptops-aes", "laptops-mpp", "laptops-usi"],
             looks=[*(look(f"laptops-{p}", f"{OFFICE[k]} laptops", tone="second", cells=[("second", OFFICE[k])]) for k, p in _PLACE.items()),
                    *(look(f"glass-{p}", "listening", tone="second") for p in _PLACE.values())]),
        _step("A pen that knows AES", "first pen", SINGLE, dict(
            novice="Everybody gets the pen that came with the first dozen laptops. It writes on those twelve. On the other eighteen it leaves no faint line and brings up no message. "
                   "Those screens don't know that a pen is there, and the pen looks broken.",
            standard="Dell's PN5122W knows AES and WGP. It writes on the 12 AES laptops. The other 18 show no line and no message, because their screens do not detect it at all.",
            expert="PN5122W, AES and WGP: 12 of 30. Protocol mismatch is silent."), "AES, WGP"),
        _step("A pen for two kinds, out of its box", "second pen", OLDER, dict(
            novice="The next pen, an older one, knows two kinds. The count stays at twelve all the same. It comes set to the first kind, and nobody has read that it can be changed. "
                   "The right pen is lying on the right laptop, and it does nothing.",
            standard="The older PN579X knows AES and MPP and comes set to AES. So it writes on the same 12 laptops. On the MPP machines the right pen is in the hand and still "
                     "does nothing.",
            expert="PN579X ships in AES mode: still 12 of 30."), "set to AES"),
        _step("Both buttons, held for two seconds", "after a call to the help desk", OLDER, dict(
            novice="The help desk knows the trick: hold both buttons down for two seconds. The pen changes over, and twelve more laptops write. It has to be done on each of those twelve "
                   "pens. The six Chromebooks still show nothing.",
            standard="Holding both buttons for two seconds changes a PN579X over to MPP. Done on 12 pens, it brings the count to 24. The 6 Chromebooks still notice nothing.",
            expert="Both barrel buttons, 2 s: AES to MPP. 24 of 30; USI uncovered."), "AES or MPP", switched=True, extra=("button-low", "button-high")),
        _step("One pen, and every screen notices it", "third pen", FIVE, dict(
            novice="Now everybody gets the PN526. It can send five kinds of signal, and all three kinds of laptop find theirs among them. Thirty of thirty write. Its guide names no "
                   "button to hold and no setting to change.",
            standard="The PN526 knows AES 1.0, AES 2.0, WGP, USI 2.0 and MPP 2.0. All 30 laptops notice it. Dell's guide for it describes no switch between the kinds.",
            expert="PN526: AES 1.0/2.0, WGP, USI 2.0, MPP 2.0. 30 of 30, no documented mode change."), "five kinds", hold=5),
        _step("Nine months later", "nine months later", FIVE, dict(
            novice="On one of the five kinds, MPP, the battery lasts up to eight months. On the others it lasts up to twelve. After nine months twelve pens have "
                   "gone quiet, and once more there is no message. A drawer of small AAAA batteries mends it.",
            standard="Dell gives up to 12 months for one battery and up to 8 on MPP. After nine months the pens on the 12 MPP laptops are empty, and Dell's settings program does not work with "
                     "this pen there. The count is 18 until somebody brings new AAAA batteries.",
            expert="MPP: 8 months against 12, and no DDPM support there. Month 9: 18 of 30 until the AAAA cells are swapped."), "five kinds", months=9, hold=4, extra=("battery", "months")),
    ])


_PENS = [("Knows AES and WGP", (SINGLE, False)), ("Knows AES and MPP, as delivered", (OLDER, False)), ("The same, changed over by hand", (OLDER, True)), ("PN526, five kinds", (FIVE, False))]
_OFFICES = [("12 AES, 12 MPP, 6 USI", OFFICE), ("All 30 AES", {AES: 30}), ("All 30 MPP", {MPP: 30}), ("20 USI, 10 MPP", {USI: 20, MPP: 10}), ("15 AES, 15 MPP", {AES: 15, MPP: 15})]


def _answer(pen: tuple[Pen, bool], office: dict[str, int], months: int):
    kind, switched = pen
    good, dead = count(kind, office, switched, months)
    flat = sum(n for s, n in office.items() if writes(kind, s, switched) and not writes(kind, s, switched, months))
    if not dead:
        said, tone = f"The pen writes on all {good} laptops.", "good"
    elif flat == dead:
        said, tone = f"The pen writes on {good} laptops, and {dead} pens have an empty battery.", "warn"
    elif flat:
        said, tone = f"The pen writes on {good} laptops. {flat} pens are empty and {dead - flat} send a kind the screen does not know.", "warn"
    else:
        said, tone = f"The pen writes on {good} laptops. The other {dead} do not notice it.", "warn"
    return book(good, dead), said, tone


WHAT_IF = what_if(
    "Try a pen on your own laptops",
    L(novice="Choose a pen, the laptops it has to work with, and how old its battery is. Look for the office in which the simple pen does as well as the one with five kinds.",
      standard="Choose the pen, the laptops and the age of the battery. Where all laptops are of one kind, a pen for that kind does as well as the PN526. Battery life is Dell's for the PN526, and "
               "is assumed to be the same for the older pens.",
      expert="Protocol coverage by fleet mix and battery age. A single-protocol fleet gains nothing from the PN526."),
    [("pen", "The pen", _PENS, 0), ("office", "The laptops", _OFFICES, 0), ("months", "Months on one battery", [(str(m), m) for m in (0, 6, 9, 13)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The pen, and the signals it sends",
    second="Laptops before a pen, or a signal nobody needs",
    good="It writes, or the battery is new",
    warn="Not noticed, or the battery is empty",
    off="A kind that this pen doesn't know",
    ledger={"It writes": "good", "Not noticed": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
