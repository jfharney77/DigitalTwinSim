"""Twenty taps on one sheet of glass, and which computer feels them.

The ledger counts the taps: felt by the computer you see, by another one, or by nobody.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CHARGE_W, FINGERS, TAPS
from .leveling import L

ACT_PHASE = "touch"
ACT_TITLE = "Tap twenty times, and ask each time who felt it"
INTRO = L(
    novice="You can use this monitor with your finger, like a big telephone. You see a button and you press it. It feels like one thing, but the picture comes from a computer by one road and your finger goes to a computer by another. The two roads can end at different computers. Then you press a button here, and something "
           "happens over there.",
    standard="The P2424HT is a 24-inch touch monitor. Its picture comes in by HDMI, DisplayPort or USB-C. Touch goes out only by the USB-C port, like the clicks of a mouse. As long as one USB-C cable does both, nobody has to know.",
    expert="Touch is USB HID on the single upstream port, independent of the selected video input. HDMI or DP plus a different USB host splits picture from touch.")


def felt(seen: str, usb: str | None, system: str = "windows") -> tuple[int, int, int]:
    """Taps felt by the computer you see, by another one, and by nobody.

    ``seen`` is the computer in the picture and ``usb`` the one at the other end of the USB-C port."""
    if usb is None or system not in FINGERS:
        return 0, 0, TAPS
    return (TAPS, 0, 0) if usb == seen else (0, TAPS, 0)


def book(split: tuple[int, int, int]):
    return ledger("Twenty taps on the glass", "taps", [("Felt by the one you see", split[0]), ("Felt by the other one", split[1]), ("Felt by nobody", split[2])], "All the taps", "arithmetic")


def _computer(region: str, name: str, *, seen: bool, taps: int) -> object:
    """A computer's block: its border says whether you see it, its cells how many taps it felt."""
    tone = "good" if seen and taps else "on" if seen else "warn" if taps else "off"
    return look(region, name, tone=tone, cells=[("good" if seen else "warn", taps), ("off", TAPS - taps)])


def _step(label: str, when: str, prose: dict[str, str], *, seen: str, usb: str | None, system: str = "windows", pc: str, right: str, hold: int = 3) -> dict:
    split = felt(seen, usb, system)
    reached = split[0] + split[1]
    by_usb = seen != "pc"
    shows = {"pc": "shows the PC", "laptop": "shows the laptop", "tablet": "shows the tablet"}[seen]
    looks = [
        look("panel", shows, tone="on"),
        look("glass", "feels every tap", tone="second"),
        look("finger", f"{TAPS} taps", tone="second"),
        look("hdmi", "picture in" if seen == "pc" else "empty", tone="on" if seen == "pc" else "off"),
        look("displayport", "empty", tone="off"),
        look("usb-c", "nothing plugged in" if usb is None else "picture in, touch out" if by_usb else "touch out", tone="off" if usb is None else "second"),
        look("cable", "from the port to the PC" if usb == "pc" else "still in the box" if usb is None else "not needed" if by_usb else "no port left for it", tone="second" if usb == "pc" else "off"),
        look("hub", {None: "asleep", "pc": "for the PC", "laptop": "for the laptop", "tablet": "same port"}[usb], tone="off" if usb is None else "second"),
        _computer("pc", pc, seen=seen == "pc", taps=split[0] if seen == "pc" else 0),
        _computer("right", right, seen=by_usb, taps=reached if usb in ("laptop", "tablet") else 0),
        look("nobody", f"{split[2]} taps" if split[2] else "none", tone="warn" if split[2] else "off", cells=[("warn", split[2])]),
    ]
    lines = [line("finger", "glass", tone="second", weight=0.5)]
    if seen == "pc":
        lines += [line("pc", "hdmi", tone="on", weight=0.5), line("hdmi", "panel", tone="on", weight=0.5)]
    else:
        lines += [line("right", "usb-c", tone="on", weight=0.5), line("usb-c", "panel", tone="on", weight=0.5)]
    if usb:
        lines.append(line("glass", "usb-c", tone="second", weight=0.5))
        if usb == "pc":
            lines += [line("usb-c", "cable", tone="second", weight=0.5), line("cable", "pc", tone="second", weight=0.5)]
        else:
            lines.append(line("usb-c", "right", tone="second", weight=0.5, moving=bool(reached)))
    lit = ["panel", "glass", "finger", *(["pc", "hdmi"] if seen == "pc" else ["right"]), *(["usb-c"] if usb else []), *(["cable"] if usb == "pc" else ["right"] if usb and seen == "pc" else []), *(["nobody"] if split[2] else [])]
    who = "the one you see" if split[0] else "the other one" if split[1] else "nobody"
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(split),
                readouts=[readout("you see", {"pc": "the PC", "laptop": "the laptop", "tablet": "the tablet"}[seen]), readout("your finger reaches", who), readout("USB-C port", {None: "empty", "pc": "the PC"}.get(usb, f"the {usb}"))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Two sheets behind one glass", dict(
            novice="What looks like one screen is two things on top of each other. The back sheet makes the picture. The front sheet feels where your finger is. The back one knows nothing of fingers, and the front one has no idea what the picture shows.",
            standard="The monitor is drawn with its two layers side by side. One makes the picture and the other one feels the finger. They don't talk to each other, and only a computer puts the two together.", expert="LCD panel and touch digitiser, separate paths. The host correlates them."),
             when="on the desk", lit=["panel", "glass"], looks=[look("panel", "makes the picture"), look("glass", "feels the finger", tone="second")]),
        step(L, SETUP, "Three ways in", dict(
            novice="Under the monitor are the sockets. Three of them can bring in a picture: HDMI, DisplayPort and USB-C. On the left stands a desktop computer, and on the right there is room for a laptop or a tablet. Yellow is the road of the picture, and blue will be the road of the finger.",
            standard="A picture can come in by HDMI, DisplayPort or USB-C. A desktop PC stands on the left, and on the right is a place for a laptop or a tablet. From here on yellow is the picture and blue the finger.", expert="Video in: HDMI 1.4, DP 1.2, USB-C with DP Alt Mode. Yellow: video. Blue: touch."),
             when="on the desk", lit=["hdmi", "displayport", "usb-c", "panel"], looks=[look("hdmi", "in"), look("displayport", "in"), look("usb-c", "in"), look("panel", "")], lines=[line("hdmi", "panel"), line("displayport", "panel"), line("usb-c", "panel")]),
        _step("The PC on HDMI alone", "Monday, first try", dict(
            novice="The desktop computer is connected with an HDMI cable, the kind you know from a television. The picture is perfect. You tap a button, and nothing happens. You tap twenty times. The glass feels every tap and has no road to tell anybody.",
            standard="The PC is on HDMI and the picture is perfect. None of the twenty taps arrives, because HDMI brings a picture in and takes nothing out. The monitor isn't broken.", expert="HDMI only: no USB path, 0 of 20."),
              seen="pc", usb=None, pc="0 taps felt", right="not here"),
        _step("A second cable from the same PC", "Monday, ten minutes later", dict(
            novice="In the box lies another cable, for USB. One end goes into the monitor's USB-C port and the other into the same computer. The picture is exactly as before, and now every tap arrives. The picture comes in by one cable and your finger goes out by the other.",
            standard="A USB cable from the monitor's USB-C port to the same PC, and all twenty taps arrive. Nothing about the picture has changed. The cable was in the box all along.", expert="Upstream USB to the video host: 20 of 20."),
              seen="pc", usb="pc", pc="20 taps felt", right="not here"),
        _step("A laptop on one cable", "Tuesday", dict(
            novice="Today a laptop stands there. It needs one USB-C cable. The picture comes in, the finger goes out and the laptop is charged, all in the same cable. With one cable the two roads can't come apart, and so most people never learn that there are two.",
            standard=f"A laptop on a single USB-C cable. It sends the picture, receives the taps and is charged with up to {CHARGE_W} W. Both roads run in one cable, so they always end at the same computer.", expert=f"USB-C Alt Mode plus USB data plus {CHARGE_W} W PD: 20 of 20."),
              seen="laptop", usb="laptop", pc="not connected", right="20 taps felt"),
        _step("The PC shows and the laptop charges", "Wednesday", dict(
            novice="Now both are connected. The PC shows its picture by HDMI, and the laptop is on the USB-C port, only to be charged. You see a button of the PC and tap on it. The PC feels nothing. All twenty taps go to the laptop, because the only road out of the glass ends there. What the laptop does with them can't be seen on this "
                   "screen.",
            standard="The PC shows by HDMI, and a laptop hangs on the USB-C port to be charged. The monitor has a single port that leads out to a computer, and the laptop has it. So the PC is on the screen and the laptop feels the finger. This is worked out from the ports. Dell doesn't describe the case, so try it before you rely on it.",
            expert="Video from HDMI host, USB upstream to the laptop: 20 of 20 to the wrong host. Inferred from the single upstream port, not documented."),
              seen="pc", usb="laptop", pc="0 taps felt", right="20 taps felt", hold=5),
        _step("An Android tablet on the good cable", "Thursday", dict(
            novice="Somebody plugs in an Android tablet, which is made for fingers. Suppose it can send a picture through its USB-C socket. The picture appears, the cable is the right one, and still nothing reacts. Dell lists Windows, macOS and Linux for touch, and says that Android and iPads are not supported.",
            standard="A tablet with Android, if it can send a picture by USB-C at all. The cable has both roads, and nobody at the far end listens. Dell names Windows, macOS and Linux, and rules out Android, iOS and iPadOS. With Linux three fingers count, and with Windows ten.",
            expert="Android, iOS and iPadOS unsupported: 0 of 20 on a complete cable. Linux 3-point, Windows and macOS 10-point."),
              seen="tablet", usb="tablet", system="android", pc="not connected", right="tablet: 0 felt", hold=4),
    ])


#: What can hang on the USB-C port in the panel: (the machine, its system, its name in a sentence).
_ENDS: dict[str, tuple[str | None, str, str]] = {
    "none": (None, "", ""), "pc": ("pc", "windows", "the PC"), "windows": ("laptop", "windows", "the Windows laptop"), "mac": ("laptop", "mac", "the MacBook"),
    "linux": ("laptop", "linux", "the Linux laptop"), "android": ("tablet", "android", "the Android tablet"), "ipad": ("tablet", "ipados", "the iPad"),
}


def _answer(screen: str, end: str):
    usb, system, name = _ENDS[end]
    if screen == "usb" and usb is None:
        return book(felt("nothing", None)), "The screen is dark, because nothing sends it a picture, and nobody feels a tap.", "off"
    seen = usb if screen == "usb" else "pc"
    split = felt(seen, usb, system)
    many = f" It can follow {FINGERS[system]} fingers at once" + (", with an extra driver." if system == "mac" else ".") if system in FINGERS else ""
    if split[0]:
        said, tone = f"You see {name} and {name} feels all {TAPS} taps.{many}", "good"
    elif split[1]:
        said, tone = f"You see the PC, and by our reckoning {name} feels all {TAPS} taps.", "warn"
    elif usb is None:
        said, tone = "You see the PC, and nobody feels a tap. A USB cable is missing.", "off"
    else:
        said, tone = f"Nobody feels a tap, because {name} isn't on Dell's list for touch.", "off"
    return book(split), said, tone


WHAT_IF = what_if(
    "Plug it together yourself",
    L(novice="Choose where the picture comes from and what is plugged into the USB-C port. Then see who feels your finger. Changing only the picture never changes that.",
      standard="Choose the source of the picture and what hangs on the USB-C port. HDMI and DisplayPort always give the same answer, because neither of them carries a tap.", expert="Video source against USB upstream host. Touch follows the latter."),
    [("screen", "The picture comes", [("from the PC, by HDMI", "hdmi"), ("from the PC, by DisplayPort", "dp"), ("by the USB-C port", "usb")], 0),
     ("end", "On the USB-C port", [("nothing", "none"), ("the PC", "pc"), ("a Windows laptop", "windows"), ("a MacBook", "mac"), ("a Linux laptop", "linux"), ("an Android tablet", "android"), ("an iPad", "ipad")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The picture, and the way it comes in",
    second="Your finger, and the way out for touch",
    good="Taps felt by the computer you see",
    warn="Taps felt by the other one, or by nobody",
    off="Nothing plugged in, or nothing felt",
    ledger={"Felt by the one you see": "good", "Felt by the other one": "warn", "Felt by nobody": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
