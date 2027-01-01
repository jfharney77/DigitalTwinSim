"""Ten minutes with one keyboard and two computers, passed on by a program at each end.

The ledger is 600 seconds: the shared keyboard reaches the second computer, it
does not, or they are still to come.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import LINK_BACK, LOADING, QUESTION, TOTAL, WORK_AFTER, WORK_BEFORE
from .leveling import L

ACT_PHASE = "type"
ACT_TITLE = "Type on the second computer while it works, and while it restarts"
INTRO = L(
    novice="Two computers stand on one desk, and there is one keyboard. A free program lets you type on both: it sends your key presses through the office network, and a copy of the "
           "same program types them at the other end. Watch what happens when the other computer restarts and has a question.",
    standard="Dell Display and Peripheral Manager can pass one keyboard and mouse to up to three more computers over the network. There is no box and no cable. At the other end a "
             "program has to be running, and during a restart it isn't.",
    expert="DDPM Network KVM: software KVM over the LAN. No agent, no input, so nothing before the OS is up.")

#: One square of the strip at the top.
SQUARE = 10


def arrives(sender: bool, receiver: bool, same_network: bool) -> bool:
    """A key press gets across only if both programs run and both computers share a network."""
    return sender and receiver and same_network


def reached(t: int) -> tuple[int, int, int]:
    """Seconds of the first ``t`` in which the shared keyboard reached the second computer, in which it didn't, and still to come."""
    away = QUESTION + LOADING + LINK_BACK
    missed = min(max(0, t - WORK_BEFORE), away)
    return t - missed, missed, TOTAL - t


def book(yes: int, no: int, later: int):
    return ledger("Ten minutes at the desk", "seconds",
                  [("The keyboard reaches it", yes), ("It does not", no), ("Still to come", later)], "Ten minutes", "arithmetic")


def _strip(t: int) -> list[tuple[str, int]]:
    """Upper row: the program. Lower row: a switch box, which reaches a computer whatever runs on it."""
    before = min(t, WORK_BEFORE)
    _, no, later = reached(t)
    after = t - before - no
    return [("good", before // SQUARE), ("warn", no // SQUARE), ("good", after // SQUARE), ("off", later // SQUARE), ("good", t // SQUARE), ("off", later // SQUARE)]


def _step(label: str, when: str, t: int, other: str, prose: dict[str, str], hold: int = 3, old: bool = False, note: str = "", box: bool = False) -> dict:
    """``other`` is what runs on the second computer: "Windows", "asks for a key" or "loading"."""
    up = other == "Windows"
    yes, no, later = reached(t)
    link = arrives(True, up, True)
    looks = [
        look("ten-minutes", f"{t // 60} of 10 minutes", tone="on", cells=_strip(t)),
        look("shared-keys", "in use" if t else "ready"),
        look("sender", "reads the keys"), look("receiver", "types them" if up else "not running", tone="good" if up else "off"),
        look("first-system", "Windows runs", tone="good"), look("second-system", "Windows runs" if up else other, tone="good" if up else "warn"),
        look("network", note or "keys", tone="on" if link else "warn"),
        look("old-keys", "in use" if old else "in the drawer", tone="second" if old else "off"),
        look("switch-box", "would reach it" if box else "not on this desk", tone="second" if box else "off"),
    ]
    lines = [line("shared-keys", "first-system", weight=0.3), line("sender", "network", weight=0.3),
             line("network", "receiver", tone="good" if link else "warn", weight=0.3, moving=link)]
    if old:
        lines.append(line("old-keys", "second-system", tone="second", weight=0.3))
    if box:
        lines += [line("shared-keys", "switch-box", tone="second", weight=0.2, moving=False), line("switch-box", "second-pc", tone="second", weight=0.2, moving=False)]
    lit = ["ten-minutes", "shared-keys", "sender", "network", "second-system", *(["receiver"] if up else []), *(["old-keys"] if old else []), *(["switch-box"] if box else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(yes, no, later),
                readouts=[readout("A key on the shared keyboard", "arrives" if link else "gets lost"), readout("Over a switch box", "arrives")])


def simulate() -> list[IdeaState]:
    a = WORK_BEFORE
    b = a + QUESTION
    c = b + LOADING + LINK_BACK
    return number([
        step(L, SETUP, "Two computers, one keyboard", dict(
            novice="On the left is the computer you sit at, with your keyboard plugged in. On the right is a second one that you also need. You could put a second keyboard on the desk, or "
                   "buy a small box with a switch and cables to both. Or you let a program do it.",
            standard="A keyboard and mouse are plugged into the first computer. The second one needs them too now and then. The usual answer is a switch box with cables to both, "
                     "drawn here for comparison.",
            expert="One keyboard and mouse, two PCs. The classic answer is a hardware KVM switch."),
             when="Wednesday, 09:50", lit=["first-pc", "second-pc", "shared-keys", "switch-box"],
             looks=[look("shared-keys", "one keyboard"), look("switch-box", "the usual way", tone="second"), look("old-keys", "in the drawer", tone="off")],
             lines=[line("shared-keys", "switch-box", tone="second", weight=0.2, moving=False), line("switch-box", "second-pc", tone="second", weight=0.2, moving=False)]),
        step(L, SETUP, "The same program on both", dict(
            novice="A free program from Dell is put on both computers. On the left it reads what you type. On the right its copy types the same thing. In between, the keys travel "
                   "through the office network, like any other message.",
            standard="Display and Peripheral Manager is installed on both. The two copies find each other on the network and are introduced with a PIN. From then on one reads the "
                     "keys and the other types them.",
            expert="DDPM with the Network KVM option on both ends, paired by PIN over SSH, ports 5566 and 5567."),
             when="Wednesday, 09:55", lit=["sender", "network", "receiver"],
             looks=[look("sender", "reads the keys"), look("network", "PIN agreed"), look("receiver", "types them", tone="good"), look("old-keys", "in the drawer", tone="off"),
                    look("switch-box", "not on this desk", tone="off")],
             lines=[line("sender", "network", weight=0.3), line("network", "receiver", tone="good", weight=0.3)]),
        _step("The group is ready", "Wednesday, 10:00", 0, "Windows", dict(
            novice="Both computers are on, and both copies of the program are running. The strip at the top will count ten minutes. Its upper row is this program, and its lower row "
                   "is what a switch box would have done.",
            standard="Both programs run, and both computers are on the same network. The strip at the top counts ten minutes: this program above, a switch box below for comparison.",
            expert="Both agents up, same LAN. t = 0.")),
        _step("Typing across", "10:05", a, "Windows", dict(
            novice="You move the mouse over the side of your screen, and it appears on the other computer. What you type now lands there. A file goes the same way. For five minutes "
                   "it feels like one large computer.",
            standard="Moving the pointer across changes computers. Keys, mouse and a file travel over the network, encrypted. Five minutes pass without a missed key.",
            expert="Pointer crossing, encrypted keys, SFTP for the file. 300 s, nothing lost."), note="keys, a file"),
        _step("Nobody there to type", "10:07", b, "asks for a key", dict(
            novice="An update restarts the second computer. On a black screen it asks: press any key to go on. You press one, and nothing happens. The message goes out, but the copy of "
                   "the program over there isn't running yet, so nobody takes it. After two minutes you fetch the old keyboard with a cable.",
            standard="An update restarts the second computer, and before Windows loads it stops with a question. The program at that end doesn't run yet, so the shared keyboard can't "
                     "answer. It takes two minutes and an old keyboard. A switch box would have reached the black screen, because to the computer it is simply a keyboard.",
            expert="Pre-boot prompt: no agent, no input. A hardware KVM presents USB HID and works at POST."), hold=5, box=True, note="keys get lost"),
        _step("Back, with the old keyboard", "10:08", c, "Windows", dict(
            novice="One key on the old keyboard, and the computer carries on. You also sign in with the old keyboard, because this page assumes that the sharing doesn't work there "
                   "yet. Then the program starts, and after a while the two copies find each other again. Three minutes are gone.",
            standard="The old keyboard answers the question and signs in. Dell's pages don't say whether the shared one would work on the sign-in screen, and the twin assumes that it doesn't. "
                     "Then 25 seconds pass until the link is back. In all, 180 seconds were missed.",
            expert="Local keyboard for prompt and logon (logon support undocumented), then about 25 s of reconnect. 180 s lost."), old=True),
        _step("Typing across again", "10:10", TOTAL, "Windows", dict(
            novice="Everything works as before, and the old keyboard goes back into the drawer. Don't throw it away. The program saved you a box and its cables, and the price is that you "
                   "need another way in on the days when the second computer isn't well.",
            standard="Over ten minutes the shared keyboard reached the second computer for 420 seconds and missed it for 180. A switch box would have missed none. In exchange it costs "
                     "money, needs a cable to each computer and takes room on the desk.",
            expert="420 of 600 s. A hardware KVM: 600 of 600, for a box, cables and desk space."), hold=4, box=True),
    ])


#: Seconds without the shared keyboard, for what may happen to the second computer.
EVENTS = {
    "nothing": 0,
    "it restarts and asks nothing": LOADING + LINK_BACK,
    "it restarts and asks, old keyboard at hand": QUESTION + LOADING + LINK_BACK,
    "it restarts and asks, no other keyboard": TOTAL - WORK_BEFORE,
}


def misses(box: bool, same_network: bool, event: str) -> int:
    if box:
        return 0
    return EVENTS[event] if same_network else TOTAL


def _answer(box: bool, same_network: bool, event: str):
    no = misses(box, same_network, event)
    if box:
        said, tone = "The switch box reaches the second computer all the time. It asks for a cable to it, and no network.", "good"
    elif not same_network:
        said, tone = "The two copies of the program never meet, so no key gets across at all.", "warn"
    elif not no:
        said, tone = "Every key gets across, without a box or a cable.", "good"
    elif event.endswith("no other keyboard"):
        said, tone = "The computer stands at its question until somebody brings a keyboard. The other five minutes are lost.", "warn"
    else:
        said, tone = f"The shared keyboard misses the second computer for {no} of {TOTAL} seconds, and its own keyboard has to help.", "warn"
    return book(TOTAL - no, no, 0), said, tone


WHAT_IF = what_if(
    "Program, or box",
    L(novice="Choose how the keyboard is shared, where the second computer is, and what happens to it. Look for the case in which the free program is as good as the box.",
      standard="Choose the way of sharing, the second computer's network, and what happens after five minutes. The program equals the box only while both ends run on one network.",
      expert="Software against hardware KVM, by network and by boot state."),
    [("way", "Shared by", [("this program", False), ("a switch box with cables", True)], 0),
     ("place", "The second computer is on", [("the same network", True), ("the guest network", False)], 0),
     ("event", "After five minutes", [(n, n) for n in EVENTS], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The shared keyboard and the program",
    second="Another way in: a switch box, an old keyboard",
    good="A key gets there, or Windows runs",
    warn="A key gets lost, or the computer asks",
    off="Not in use, or still to come",
    ledger={"The keyboard reaches it": "good", "It does not": "warn", "Still to come": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
