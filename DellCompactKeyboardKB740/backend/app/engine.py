"""Thirty lines typed on three computers with one keyboard: where each of them lands.

The ledger splits the 30 lines into those on the screen that was meant, those on
another screen, and those still to be typed. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DEVICES, KEYBOARD_MM, LINES, LINES_EACH, MINUTES_PER_LINE, NOTICED_AFTER
from .leveling import L

ACT_PHASE = "three"
ACT_TITLE = "Type thirty lines on three computers, and see where they land"
INTRO = L(
    novice="This small keyboard has no cable. It can be connected to three computers, and a key on it moves you from one to the next. Follow one morning in which thirty lines "
           "of text are typed. Watch two things: which computer the keyboard is connected to, in yellow, and which screen the person is looking at, in blue.",
    standard="One keyboard for a PC, a laptop and a tablet. It writes on whichever one it was last told to, and it can't tell where you are looking. In this morning of thirty lines, "
             "six land on the wrong screen.",
    expert="Three-host keyboard. Focus follows the mode key, not the user: 6 of 30 lines misdirected.")

SCREENS = ("pc", "laptop", "tablet")
NAMES = {"pc": "the PC", "laptop": "the laptop", "tablet": "the tablet"}
LINKS = {"pc": "receiver", "laptop": "bluetooth-1", "tablet": "bluetooth-2"}


def desk_cm2(keyboards: int) -> float:
    """Desk covered by this many keyboards of this size."""
    return keyboards * KEYBOARD_MM[0] * KEYBOARD_MM[1] / 100


def lands_on(connected: str, looking_at: str) -> str:
    """Where a line goes. The second argument is there to show that it doesn't matter."""
    return connected


def stray(changes: int, forgotten: int, notice: int) -> int:
    """Lines on the wrong screen when the 30 are shared evenly between ``changes`` + 1 stretches
    and the key is forgotten at ``forgotten`` of the changes, each time for up to ``notice`` lines."""
    return min(forgotten, changes) * min(notice, LINES // (changes + 1))


def book(right: int, wrong: int):
    return ledger("Where the thirty lines are", "lines",
                  [("On the screen that was meant", right), ("On another screen", wrong), ("Still to be typed", LINES - right - wrong)],
                  "To be typed this morning", "illustrative")


def _screen(name: str, right: int, wrong: int, live: bool):
    text = f"{right} right, {wrong} stray" if wrong else f"{right} right" if right else "empty"
    tone = "warn" if wrong else "on" if live else "off" if not right else "good"
    return look(name, text, tone=tone, cells=[("good", right), ("warn", wrong)])


def _step(label: str, when: str, connected: str, looking: str, here: dict[str, tuple[int, int]], prose: dict[str, str], *, lamp: bool, hold: int = 3) -> dict:
    right, wrong = (sum(v[i] for v in here.values()) for i in (0, 1))
    place = SCREENS.index(connected)
    apart = connected != looking
    looks = [
        look("eyes", f"on {NAMES[looking]}", tone="second"),
        *[_screen(s, *here[s], s == connected) for s in SCREENS],
        *[look(LINKS[s], "in use" if s == connected else "waiting", tone="on" if s == connected else "off") for s in SCREENS],
        look("change-key", "pressed" if lamp else "not pressed", tone="on" if lamp else "warn" if apart else "off"),
        look("lights", NAMES[connected] if lamp else "gone out", tone="on" if lamp else "off",
             cells=[("off", place), ("on" if lamp else "off", 1), ("off", DEVICES - 1 - place)]),
        look("desk", f"{desk_cm2(1):,.0f} cm²", tone="good", fill=1 / DEVICES),
    ]
    lines = [line("keyboard", LINKS[connected], tone="on", weight=0.6), line(LINKS[connected], connected, tone="on", weight=0.6),
             line("eyes", looking, tone="second", weight=0.35)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["eyes", "keyboard", "keys", LINKS[connected], connected, looking, *(["change-key", "lights"] if lamp else [])],
                looks=looks, lines=lines, hold=hold, book=book(right, wrong),
                readouts=[readout("keyboard writes on", NAMES[connected]), readout("eyes are on", NAMES[looking]),
                          readout("time to put it right", f"about {wrong * MINUTES_PER_LINE} minutes" if wrong else "none")])


def simulate() -> list[IdeaState]:
    n, late = LINES_EACH, NOTICED_AFTER
    apart = [look(LINKS[s], "connected", tone="second") for s in SCREENS]
    return number([
        step(L, SETUP, "One keyboard in front of three screens", dict(
            novice="On this desk there are a PC, a laptop and a tablet, and room for one keyboard. This one can be introduced to all three. The PC gets a small plug, the receiver. "
                   "The other two use Bluetooth, the radio that headphones use.",
            standard="The KB740 is introduced once to each of three devices: one through a USB receiver, two over Bluetooth. After that all three are known to it.",
            expert="Pair three hosts: one 2.4 GHz, two BT."),
             when="last week", lit=["keyboard", "keys", *SCREENS, *LINKS.values()], looks=apart,
             lines=[line("keyboard", v, tone="second", weight=0.2, moving=False) for v in LINKS.values()] + [line(v, k, tone="second", weight=0.2, moving=False) for k, v in LINKS.items()]),
        step(L, SETUP, "A key to change, and three lights", dict(
            novice="It writes on one computer at a time. One key moves on to the next, and one of three tiny lights comes on to say which. Then the light goes out again, and from "
                   "above the keyboard looks the same whichever computer it is writing on.",
            standard="A key moves on to the next device, and one of three small lights shows which it is. After a few seconds the light is out, and nothing on the keyboard tells "
                     "the three apart.",
            expert="Mode key cycles hosts; per-host LED, transient."),
             when="08:59", lit=["change-key", "lights", "keyboard"], looks=[look("change-key", "one key"), look("lights", "three", cells=[("on", DEVICES)])]),
        _step("Ten lines on the PC", "09:00", "pc", "pc", {"pc": (n, 0), "laptop": (0, 0), "tablet": (0, 0)}, dict(
            novice="The morning starts on the PC. The person looks at the PC, and the keyboard is connected to the PC. The blue arrow and the yellow line end at the same screen, so "
                   "every line lands where it should.",
            standard="Eyes and keyboard are both on the PC. Ten lines, all of them where they belong.",
            expert="Host 1, focus matches: 10 of 10."), lamp=False),
        _step("One key, and the laptop has the hands", "09:40", "laptop", "laptop", {"pc": (n, 0), "laptop": (n, 0), "tablet": (0, 0)}, dict(
            novice="Now something is needed on the laptop. One press of the key, a small light, and the same hands on the same keys write on another computer. Nothing had to be "
                   "moved or plugged in.",
            standard="One press, and the same keys write on the laptop. No cable is moved, and no second keyboard is needed. Ten more lines land where they belong.",
            expert="Mode key to host 2: 10 of 10."), lamp=True),
        _step("The eyes move on, and the hands don't", "10:05", "laptop", "tablet", {"pc": (n, 0), "laptop": (n, late), "tablet": (0, 0)}, dict(
            novice="A message comes up on the tablet. The person looks over and answers at once. Nobody pressed the key, so the keyboard still writes on the laptop. Six lines "
                   "meant for the tablet go into whatever was open there. The keyboard has done as it was told.",
            standard="A message appears on the tablet and is answered at once, without the key. Eyes on the tablet, keyboard on the laptop: six lines land in whatever window "
                     "was open there. The keyboard has done exactly what it was last told.",
            expert="Gaze on host 3, focus on host 2: 6 lines misdirected."), lamp=False, hold=5),
        _step("Noticed after six lines", "10:06", "tablet", "tablet", {"pc": (n, 0), "laptop": (n, late), "tablet": (n - late, 0)}, dict(
            novice="The tablet has stayed empty, and that is how it is noticed. One press of the key, and the last four lines arrive. The six others are still on the laptop, in the middle "
                   "of a table or in a chat with somebody else. Finding them and taking them out costs about six minutes.",
            standard="The empty tablet gives it away. After one press the last four lines go there. The six stray ones have to be found on the laptop and taken out, at about a "
                     "minute each. If they went into an open chat, somebody has read them.",
            expert="Switched to host 3: 4 lines good, 6 to clean up, about 6 min."), lamp=True, hold=4),
        step(L, ACT_PHASE, "The same morning with three keyboards", dict(
            novice="With a keyboard in front of each screen this can't happen, because the hands go where the eyes go. The price is the desk. Three keyboards of this size cover three "
                   "times as much of it, and somewhere the coffee has to stand as well.",
            standard="One keyboard for each screen, and the hands have to follow the eyes. No line goes astray. It takes three times the desk, about 1,320 square centimeters "
                     "for 440, and it means buying three.",
            expert="One keyboard per host: no misdirection, 3× the footprint and cost."),
             when="another desk", lit=["eyes", *SCREENS, "desk"], hold=4, book=book(LINES, 0),
             looks=[look("eyes", "on any of them", tone="second"), *[_screen(s, n, 0, False) for s in SCREENS],
                    *[look(v, "its own keys", tone="on") for v in LINKS.values()], look("change-key", "not needed", tone="off"),
                    look("desk", f"{desk_cm2(DEVICES):,.0f} cm²", tone="warn", fill=1)],
             lines=[line(v, k, tone="on", weight=0.4) for k, v in LINKS.items()] + [line("eyes", s, tone="second", weight=0.25) for s in SCREENS],
             readouts=[readout("keyboards", str(DEVICES)), readout("lines astray", "none"), readout("desk covered", f"{desk_cm2(DEVICES):,.0f} cm²")]),
    ])


def _answer(changes: int, share: float, notice: int):
    forgotten = int(changes * share)
    wrong = stray(changes, forgotten, notice)
    if not changes:
        return book(LINES, 0), "With one computer in use there is nothing to forget, and all 30 lines land where they should.", "good"
    if not wrong:
        times = "time" if changes == 1 else "times"
        return book(LINES, 0), f"The key is remembered all {changes} {times}, and all 30 lines land where they should.", "good"
    lines, minutes = "line lands" if wrong == 1 else "lines land", "minute" if wrong * MINUTES_PER_LINE == 1 else "minutes"
    said = f"{wrong} {lines} on the wrong screen. At a minute each that is about {wrong * MINUTES_PER_LINE} {minutes} to put right."
    return book(LINES - wrong, wrong), said, "off" if wrong <= 3 else "warn"


WHAT_IF = what_if(
    "Plan your own morning",
    L(novice="Choose how often you move to another computer, how often you forget the key, and how many lines you type before you look up. Forgetting can't be helped, so try the last "
             "one: a person who looks up after one line loses very little.",
      standard="Thirty lines, shared evenly between the stretches. Nobody remembers the key every time. What decides the damage is how soon you look at the screen.",
      expert="Stray lines = forgotten changes × min(lines before noticing, lines per stretch)."),
    [("changes", "Moves to another computer", [("none", 0), ("2", 2), ("4", 4), ("14", 14)], 1),
     ("forgotten", "The key is forgotten", [("never", 0.0), ("half the time", 0.5), ("every time", 1.0)], 1),
     ("notice", "Lines typed before you look up", [("1", 1), ("3", 3), ("6", 6), ("10", 10)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Where the text goes",
    second="Where the eyes are, and the three links",
    good="On the screen that was meant, or a free desk",
    warn="On the wrong screen, or a full desk",
    ledger={"On the screen that was meant": "good", "On another screen": "warn", "Still to be typed": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert LINES_EACH * DEVICES == LINES
