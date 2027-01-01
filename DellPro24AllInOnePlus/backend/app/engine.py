"""One screen, two computers, ten hours: who has the picture.

The ledger splits the working day into hours the screen shows its own computer,
hours it shows a guest's laptop, and hours it is dark. Only one of the two can
have it at a time, so the three always add to the day.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DAY_H, GUEST_H, OWN_H, PANEL_W, SUPPLY_W
from .leveling import L

ACT_PHASE = "lend"
ACT_TITLE = "Lend the screen to a visitor's laptop for an afternoon"
INTRO = L(
    novice="An all-in-one is a computer and its screen in one body. The usual complaint is that nobody else can use that screen. This one has a socket on its back that takes a picture in, and a "
           "small button underneath. Press it, and the screen shows somebody else's laptop. Watch what crosses over, and what stays behind.",
    standard="The QB24250 is a computer built into its screen, with a picture input on the back and a button that switches between the two. Follow a reception desk through one day, and see how "
             "much of the machine a visitor really gets.",
    expert="QB24250: HDMI-in 1.4 at 1080p with a source button. What the loan covers, and what it does not.")


def day(own: float, wanted: float, has_input: bool = True, computer_runs: bool = True) -> tuple[float, float, float]:
    """Hours the screen shows its own computer, shows a guest, and is dark.

    The computer inside comes first, and a guest gets what is left of the day. When the computer
    will not start, the twin plans for a dark screen: no page says that the input works without it."""
    if not computer_runs:
        return 0, 0, DAY_H
    guest = min(wanted, DAY_H - own) if has_input else 0
    return own, guest, DAY_H - own - guest


def book(own: float, guest: float, dark: float):
    return ledger("Who has the screen in a ten-hour day", "hours", [("Its own computer", own), ("The visitor's laptop", guest), ("Nobody, the screen is dark", dark)],
                  "The working day", "illustrative")


def _screen(shows: str):
    return {"own": look("screen", "its own computer", tone="on"), "guest": look("screen", "the laptop", tone="second"), "dark": look("screen", "dark", tone="off")}[shows]


def _step(label: str, when: str, state: tuple[float, float, float], shows: str, prose: dict[str, str], lit: list[str], looks: list, lines: list, hold: int = 3) -> dict:
    own, guest, dark = state
    strip = look("day", f"{own} own, {guest} visitor, {dark} dark", tone="on" if own else "off", cells=[("on", own), ("second", guest), ("off", dark)])
    return step(L, ACT_PHASE, label, prose, when=when, lit=["day", "screen", *lit], looks=[strip, _screen(shows), *looks], lines=lines, hold=hold, book=book(*state),
                readouts=[readout("the screen shows", {"own": "its own computer", "guest": "the visitor's laptop", "dark": "nothing"}[shows]),
                          readout("hours in use", f"{own + guest} of {DAY_H}")])


_KEYS = [line("own-keyboard", "usb-ports", tone="on", weight=0.3), line("usb-ports", "computer", tone="on", weight=0.3)]
_OWN_PICTURE = [line("computer", "switch", tone="on", weight=0.6), line("switch", "screen", tone="on", weight=0.6)]
_GUEST_PICTURE = [line("laptop", "hdmi-in", tone="second", weight=0.6), line("hdmi-in", "switch", tone="second", weight=0.6), line("switch", "screen", tone="second", weight=0.6)]


def simulate() -> list[IdeaState]:
    alone, shared, broken = day(OWN_H, GUEST_H, has_input=False), day(OWN_H, GUEST_H), day(OWN_H, GUEST_H, computer_runs=False)
    return number([
        step(L, SETUP, "A computer inside its own screen", dict(
            novice="The large frame is an all-in-one. It looks like a monitor on a stand, and the whole computer is built in behind the glass. The keyboard and mouse plug into its back.",
            standard="The QB24250 is a 24-inch screen with a desktop computer behind it: processor, power supply, camera and speakers in one body. Keyboard and mouse go into the USB ports.",
            expert="QB24250: 23.8-inch 1080p panel, desktop board and PSU behind it."),
             when="08:00", lit=["aio", "screen", "computer", "camera", "speakers", "supply", "usb-ports", "own-keyboard"],
             looks=[look("computer", "running"), look("supply", f"{SUPPLY_W} W"), look("screen", "1,920 x 1,080")]),
        step(L, SETUP, "One port that lets a picture in", dict(
            novice="Most sockets for screens send a picture out. One on this machine takes a picture in. It is called HDMI-in. Beside the screen's lower edge is a small button, and it decides "
                   "whose picture is shown.",
            standard="The picture ports on the back point outwards, except the first, HDMI-in, which accepts one of up to 1,920 x 1,080. A button on the bottom edge switches the screen between "
                     "that port and the computer inside.",
            expert="HDMI-in 1.4, 1080p, HDCP 1.4. Source toggle on the bottom edge."),
             when="on the back and underneath", lit=["hdmi-in", "video-out", "button", "switch"],
             looks=[look("hdmi-in", "in", tone="second"), look("video-out", "out", tone="on"), look("button", "press"), look("switch", "picks one")]),
        _step("The morning belongs to its own computer", "Tuesday, 09:00", alone, "own", dict(
            novice="A reception desk. From eight until one, the receptionist works on this machine and the screen shows its own computer. The strip at the top is the ten-hour day, an hour to a "
                   "square, with those five hours in yellow. For the afternoon nothing is planned.",
            standard="A reception desk with a ten-hour day. In the morning the computer inside has the screen for five hours, in yellow. In the afternoon the desk is empty and the screen would be dark.",
            expert="5 h local use, 5 h idle."),
              ["computer", "switch", "own-keyboard", "usb-ports"],
              [look("computer", "running"), look("switch", "own picture"), look("own-keyboard", "typing")], [*_KEYS, *_OWN_PICTURE]),
        _step("An afternoon beside a dark screen", "Tuesday, 14:00", alone, "dark", dict(
            novice="At two a visiting colleague sits down with a small laptop. On most all-in-ones the story ends here. The big screen belongs to the computer inside, so the colleague works for four "
                   "hours on the small one, next to a dark glass.",
            standard="A visitor needs four hours at the desk. With an all-in-one that has no input, the visitor works on the laptop's own small screen beside a large dark one. This is the same "
                     "machine drawn without its port.",
            expert="Counterfactual, no HDMI-in: guest on the laptop panel, 5 h dark."),
              ["laptop-screen", "hdmi-in"],
              [look("laptop-screen", "all there is", tone="warn"), look("hdmi-in", "no port", tone="off"), look("laptop", "working", tone="second")],
              [line("laptop", "laptop-screen", tone="second", weight=0.5)]),
        _step("One cable, one press", "Tuesday, 14:05", shared, "guest", dict(
            novice="Now with the port. The visitor runs one cable from the laptop to the back of the machine and presses the button under the screen. The laptop's picture fills the big screen. Four "
                   "of the five empty hours are used, and nothing was moved or bought.",
            standard="One HDMI cable from the laptop to HDMI-in, and one press of the button. The large screen shows the laptop, and four of the five dark hours turn blue.",
            expert="HDMI cable, one press: 4 of 5 idle hours recovered at 1080p."),
              ["laptop", "hdmi-in", "switch", "button", "computer"],
              [look("laptop", "sends", tone="second"), look("hdmi-in", "picture in", tone="second"), look("switch", "laptop", tone="second"), look("button", "pressed"),
               look("computer", "still on")],
              [*_GUEST_PICTURE, *_KEYS], hold=5),
        _step("The keyboard stays where it was", "Tuesday, 14:06", shared, "guest", dict(
            novice="The visitor puts both hands on the big keyboard and types. Nothing happens on the picture. The letters go to the computer inside, which is still running behind it. Only the picture "
                   "was lent. The visitor has to use the laptop's own keys. And the computer inside has to stay on, to look after a screen that uses about 15 watts.",
            standard="Typing on the machine's keyboard does nothing to the picture on show: the keys still belong to the computer inside. The HDMI cable carries a picture one way, and brings no "
                     "keyboard, mouse, touch or camera across. The computer also stays on all afternoon, a machine with a 160 W supply, to light a panel of about 15 W.",
            expert="No USB upstream: local HID, touch and webcam stay with the local PC, which stays powered for a 15 W panel."),
              ["own-keyboard", "usb-ports", "computer", "laptop-keys", "laptop", "hdmi-in", "switch", "power-share"],
              [look("own-keyboard", "typing", tone="warn"), look("computer", "gets the letters"), look("laptop-keys", "use these", tone="good"), look("switch", "laptop", tone="second"),
               look("laptop", "sends", tone="second"), look("hdmi-in", "picture in", tone="second"), look("power-share", "15 W", fill=PANEL_W / SUPPLY_W)],
              [*_KEYS, *_GUEST_PICTURE, line("laptop-keys", "laptop", tone="good", weight=0.4)], hold=4),
        _step("If its computer fails, plan for dark", "some day in a later year", broken, "dark", dict(
            novice="What if the computer inside breaks one day? It would be good to go on using the glass. Dell's manual doesn't say that this works. The owner of an older Dell machine of this kind found that "
                   "the button did nothing once the computer could not start. So count on a dark screen until you have tried it. A separate monitor doesn't have this worry.",
            standard="Dell's pages do not say whether the input works while the computer inside is off or can't start. On an older model an owner found that the button then did nothing. Until someone tries it "
                     "on this one, plan for a dark screen. A separate monitor never depends on a computer in this way.",
            expert="HDMI-in with the host down: undocumented here, reported dead on a 7460. Assume dark until tested."),
              ["computer", "switch", "button", "hdmi-in", "laptop"],
              [look("computer", "won't start", tone="warn"), look("switch", "not known", tone="off"), look("button", "try it", tone="warn"), look("laptop", "sends", tone="second")],
              [line("laptop", "hdmi-in", tone="second", weight=0.6), line("hdmi-in", "switch", tone="off", weight=0.3, moving=False)], hold=4),
    ])


def _hours(n: float) -> str:
    return "1 hour" if n == 1 else f"{n} hours"


def _answer(own: float, wanted: float, state: str):
    has_input, runs = state != "none", state != "broken"
    own_h, guest, dark = day(own, wanted, has_input, runs)
    if not runs:
        said, tone = "Plan for ten dark hours: no page says that the visitor's picture gets through when the computer inside can't start.", "off"
    elif not has_input:
        said, tone = f"The visitor gets none of the screen, and it is dark for {_hours(dark)}.", "warn"
    elif guest < wanted:
        said, tone = f"The visitor wanted {_hours(wanted)} and gets {guest}: the screen shows one computer at a time.", "warn"
    else:
        said, tone = f"The visitor gets all {_hours(wanted)}, and the screen is dark for {dark}.", "good"
    return book(own_h, guest, dark), said, tone


WHAT_IF = what_if(
    "Share your own desk",
    L(novice="Choose how long the desk's own user and a visitor need the screen. When the two add to more than ten hours, someone has to wait, because the screen shows one of them at a time.",
      standard="Set the hours for the desk's own user and for a visitor. Past ten hours in all they collide, since the screen has one picture at a time.",
      expert="Time-sharing one panel between two sources over a 10 h day."),
    [("own", "Hours for its own computer", [(str(n), n) for n in (2, 4, 5, 7, 9)], 2),
     ("guest", "Hours the visitor wants", [(str(n), n) for n in (1, 2, 4, 6, 8)], 2),
     ("machine", "The machine", [("With its input, as it is", "ok"), ("Without an input", "none"), ("Computer inside won't start", "broken")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Its own computer",
    second="The visitor's laptop",
    good="The keys that reach the laptop",
    warn="No help here, or won't start",
    ledger={"Its own computer": "on", "The visitor's laptop": "second", "Nobody, the screen is dark": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert PANEL_W < SUPPLY_W
