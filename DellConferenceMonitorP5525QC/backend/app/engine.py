"""Seven leads in a meeting room, and where each runs once the computer moves into the screen.

The ledger splits the seven into leads that reach the wall, leads behind the screen and
leads that cross the room. Leads move; none vanishes.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BEHIND, LEADS, ROOM, USB_C_W, WALL
from .leveling import L

ACT_PHASE = "leads"
ACT_TITLE = "Move the computer into the screen, and count the leads"
INTRO = L(
    novice="A meeting room needs a big screen, a computer to run it and a cable for guests. All of them need leads, and leads get pulled, kicked and unplugged. This screen has a "
           "place in its back for the computer, and a socket there to power it. Watch where the seven leads of the room go, and what depends on the one that is left.",
    standard="The P5525QC carries a small Dell computer in a holder in its back and powers it from an outlet inside. Of seven leads in the example room three move behind the "
             "screen, and one mains lead feeds the room where there were two.",
    expert="Micro PC bay plus internal AC outlet: 2 mains leads become 1, 3 of 7 leads go behind the panel. Single point of failure for both.")


def place(lead: str, in_holder: bool) -> str:
    return LEADS[lead][1 if in_holder else 0]


def count(in_holder: bool, leads=tuple(LEADS)) -> tuple[int, int, int]:
    """Leads at the wall, behind the screen and across the room."""
    where = [place(n, in_holder) for n in leads]
    return where.count(WALL), where.count(BEHIND), where.count(ROOM)


def mains_at_the_wall(in_holder: bool) -> int:
    return sum(place(n, in_holder) == WALL for n in ("screen-mains", "computer-mains"))


def running(in_holder: bool, fault: str) -> tuple[bool, bool]:
    """Whether the screen and the computer still run after ``fault``."""
    screen = fault != "screen-mains"
    computer = fault not in ("computer-mains", "computer") and not (in_holder and not screen)
    return screen, computer


def book(in_holder: bool, leads=tuple(LEADS)):
    wall, behind, room = count(in_holder, leads)
    return ledger("Where the room's leads run", "leads", [("To the wall", wall), ("Behind the screen", behind), ("Across the room", room)], "All the leads in the room", "illustrative")


_ENDS = {
    "screen-mains": ("mains-1", "inlet"), "screen-network": ("net-1", "net-port"), "visitor": ("visitor-laptop", "usb-c"),
}
_COMPUTER_ENDS = {
    "computer-mains": (("mains-2", "shelf"), ("outlet", "holder")), "computer-network": (("net-2", "shelf"), ("net-2", "holder")),
    "picture": (("shelf", "picture-in"), ("holder", "picture-in")), "usb": (("shelf", "usb-hub"), ("holder", "usb-hub")),
}


def _lines(in_holder: bool, still: set[str], cut: str = ""):
    out = []
    for lead in LEADS:
        a, b = _ENDS.get(lead) or _COMPUTER_ENDS[lead][1 if in_holder else 0]
        tone = "warn" if lead == cut else "on" if lead.endswith("mains") else "second"
        out.append(line(a, b, tone=tone, moving=lead not in still and lead != cut, weight=0.35 if lead.endswith("mains") else 0.2))
    return out


def _step(label: str, when: str, in_holder: bool, prose: dict[str, str], *, visitor: bool = False, fault: str = "", hold: int = 3) -> dict:
    screen, computer = running(in_holder, fault)
    behind, mains = count(in_holder)[1], mains_at_the_wall(in_holder)
    home, other = ("holder", "shelf") if in_holder else ("shelf", "holder")
    said = "running" if computer else "failed" if fault == "computer" else "off"
    lit = ["screen", "mains-1", "net-1", "net-2", "inlet", "net-port", "picture-in", "usb-hub", "usb-c", home, "mains-count", "hidden-count"]
    lit += ["outlet"] if in_holder else ["mains-2"]
    looks = [
        look("screen", tone="on" if screen else "warn"),
        look(home, f"computer {said}", tone="good" if computer else "warn"),
        look(other, "empty", tone="off"),
        look("mains-1", "in use" if screen else "pulled", tone="on" if screen else "warn"),
        look("mains-2", "free" if in_holder else "in use", tone="off" if in_holder else "on"),
        look("net-1", "plugged in", tone="second"), look("net-2", "plugged in", tone="second"),
        look("mains-count", str(mains), tone="warn" if not screen else "on"),
        look("hidden-count", f"{behind} of {len(LEADS)}", tone="good" if behind else "off"),
        look("visitor-laptop", ("no picture" if not screen else f"+{USB_C_W} W") if visitor else "not here yet", tone="off" if not visitor else "second" if screen else "warn"),
    ]
    if in_holder:
        looks.append(look("outlet", "live" if screen else "dead", tone="on" if screen else "warn"))
    if not screen:
        looks += [look(r, tone="off") for r in ("inlet", "net-port", "picture-in", "usb-hub", "usb-c")]
    if visitor:
        lit.append("visitor-laptop")
    if fault == "computer":
        lit.append("lock-slot")
    still = set() if visitor and screen else {"visitor"}
    if not computer:
        still |= {"computer-mains", "computer-network", "picture", "usb"}
    if not screen:
        still |= {"screen-network"}
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=_lines(in_holder, still, "screen-mains" if not screen else ""), hold=hold, book=book(in_holder),
                readouts=[readout("mains leads at the wall", str(mains)), readout("screen", "on" if screen else "off"), readout("computer", said)])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "The back of a very large screen", dict(
            novice="This is the screen of a meeting room, seen from behind. It measures 55 inches from corner to corner and weighs 22.4 kg. Its sockets and a covered space for a small "
                   "computer are on this side, where nobody in the meeting can see them.",
            standard="The large block is the P5525QC from behind: 55 inches, 22.4 kg without its stand. The sockets are here, and so is a holder that slides out and takes a small desktop computer.",
            expert="P5525QC, rear view. 55-inch 4K, 22.4 kg, slide-out Micro PC holder."),
             when="before the first meeting", lit=["screen", "holder", "outlet", "inlet", "picture-in", "usb-hub", "usb-c", "net-port", "lock-slot"]),
        step(L, SETUP, "Seven leads to place", dict(
            novice="Count the leads that such a room needs. The screen wants electricity and so does the computer: two. Each wants a network cable, because the screen can be looked after from another office: four. The computer sends its picture and its "
                   "USB connection to the screen: six. And there is one cable on the table for a guest: seven.",
            standard="The example room has seven leads: mains for the screen and for the computer, a network lead for each, picture and USB between the two, and one USB-C lead on the table for a visitor. On this map yellow lines are mains leads and blue ones carry data.",
            expert="7 leads: 2 mains, 2 Ethernet, video, USB upstream, visitor USB-C. Yellow mains, blue data."),
             when="on paper", lit=["mains-1", "mains-2", "net-1", "net-2", "shelf", "visitor-laptop", "picture-in", "usb-hub"],
             looks=[look("mains-1", "for screen"), look("mains-2", "for computer"), look("net-1", "for screen", tone="second"), look("net-2", "for computer", tone="second")]),
        _step("The usual room", "last year", False, dict(
            novice="The computer lies on a shelf under the table. Four leads run to the wall and three cross the room, and all seven are where a foot can catch them. If the computer's lead comes out, the screen stays bright and shows nothing, and somebody has to crawl under the table.",
            standard="The computer is on a shelf under the table. Four leads reach the wall, two of them mains leads, and three cross the room. None is out of reach of a foot or a vacuum cleaner.",
            expert="PC on a shelf: 4 wall leads, 2 of them mains, 3 across the room, none concealed.")),
        _step("The computer moves into the screen", "Monday morning", True, dict(
            novice="The holder is pulled out of the screen's back, the computer and its power block are laid in, and it is pushed in again. A socket inside the screen now powers the computer. Three leads have gone behind the screen, and only one electricity lead runs to the wall for the whole room.",
            standard="The computer and its adapter go into the holder and plug into the outlet in the screen's back. Its mains lead, its picture lead and its USB lead are now behind the screen. The room has one mains lead where it had two.",
            expert="PC and adapter in the bay, fed from the internal outlet. 3 of 7 leads concealed, mains drops from 2 to 1."), hold=5),
        _step("A visitor plugs in one cable", "Tuesday, 14:00", True, dict(
            novice="A guest puts the cable from the table into a laptop. The picture appears on the big screen, and the laptop is charged through the same cable. The computer in the back carries on and is not disturbed.",
            standard="One USB-C lead brings the visitor's picture to the screen and gives the laptop up to 90 W. This lead stays in the room, because it is there to be used.",
            expert="Visitor USB-C: DP Alt Mode in, up to 90 W PD out. Stays across the room by design."), visitor=True),
        _step("The computer has to be mended", "Thursday, 09:10", True, dict(
            novice="The computer stops working. Someone from the IT department has to reach behind a screen of 22 kilograms, undo the lock and slide the holder out. Under the table it would have been easier to get at. Until then a guest's laptop can still use the screen.",
            standard="The computer fails, and the repair begins behind the screen: undo the cable lock, slide the holder out, change the machine. The screen works on, so a visitor's laptop can stand in.",
            expert="PC fault: service access is behind the panel, past the cable lock. Panel stays usable from USB-C or HDMI."), visitor=True, fault="computer"),
        _step("The one lead is pulled out", "Friday, 18:30", True, dict(
            novice="A cleaner needs a socket and pulls out the only electricity lead. Screen and computer go off together, the computer without being shut down. In the old room only one of them would have stopped. One lead is tidy, and everything hangs on it.",
            standard="The single mains lead is pulled. The screen goes dark, the outlet in its back dies, and the computer stops with it, in the middle of whatever it was doing. In the usual room the computer would have run on.",
            expert="Mains lead out: panel, outlet and PC drop together, unclean shutdown. With separate feeds only one would."), visitor=True, fault="screen-mains", hold=4),
    ])


_SAID = {"none": "Nothing has gone wrong", "screen-mains": "The screen's mains lead is pulled", "computer-mains": "The computer's power lead comes loose", "computer": "The computer breaks down"}


def _answer(in_holder: bool, remote: bool, fault: str):
    leads = tuple(n for n in LEADS if remote or n != "screen-network")
    wall, behind, room = count(in_holder, leads)
    screen, computer = running(in_holder, fault)
    state = {(True, True): "screen and computer both run", (True, False): "the screen runs and the computer does not", (False, True): "the computer runs and the screen does not",
             (False, False): "screen and computer are both off"}[(screen, computer)]
    mains = mains_at_the_wall(in_holder)
    tone = "good" if screen and computer else "warn" if not screen and not computer else "on"
    return book(in_holder, leads), f"{_SAID[fault]}: {state}. {wall + room} of {len(leads)} leads are in the open, and {mains} of them {'is a mains lead' if mains == 1 else 'are mains leads'}.", tone


WHAT_IF = what_if(
    "Your room, and what goes wrong in it",
    L(novice="Choose where the computer is, whether the screen is looked after over the network, and what goes wrong. Look for the one accident that is worse with the tidy room.",
      standard="Choose the computer's place, the screen's own network lead and a fault. The holder hides three leads in every case. It loses only when the screen's mains lead is pulled.",
      expert="Placement, remote management, fault. The bay loses only on loss of the shared feed."),
    [("place", "The computer is", [("On a shelf under the table", False), ("In the holder", True)], 1),
     ("remote", "The screen's own network lead", [("Connected, for remote control", True), ("Left out", False)], 0),
     ("fault", "What goes wrong", [("Nothing", "none"), ("The screen's mains lead is pulled", "screen-mains"), ("The computer's power lead comes loose", "computer-mains"),
                                   ("The computer breaks", "computer")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Mains power",
    second="Network, picture and the visitor's cable",
    good="Where the computer runs",
    warn="Failed, pulled out or dark",
    ledger={"To the wall": "on", "Behind the screen": "good", "Across the room": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
