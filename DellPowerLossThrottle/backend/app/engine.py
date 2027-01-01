"""1,000 watts wanted, two supplies, and a brake that has to be told when it may let go.

While one supply is missing, the brake holds back what the other can't give. When
the supply is back, the brake lets go only if somebody takes the alarm back.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, bar, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FIXED, SUPPLY_W, WANTS_W
from .leveling import L

ACT_PHASE = "brake"
ACT_TITLE = "Pull a cord, put it back, and see what the server gets"
INTRO = L(
    novice="A large server has two power supplies. If one loses its cord, the other may be too small to carry everything, so an alarm slows the processors at once. That saves the server. But somebody also has to say when the danger is "
           "over. In one early version of the firmware nobody did, and servers went on braking with both cords in.",
    standard="When a PowerEdge loses one of two power supplies, an alarm throttles the processors so that the other supply can carry the rest. With an early iDRAC10 firmware the alarm was not taken back when the supply returned, and the "
             "server stayed slow with both supplies in order.",
    expert="17G PSU loss asserts an SMB alert that throttles the CPUs; iDRAC10 before 1.10.17.00 failed to clear it.")


def feed(b_in: bool, alarm: bool, supply_w: int = SUPPLY_W) -> tuple[float, float, float]:
    """Watts from supply A, from supply B, and held back by the brake."""
    missing = max(0, WANTS_W - supply_w)
    held = missing if alarm else 0
    runs = WANTS_W - held
    return (runs / 2, runs / 2, held) if b_in else (runs, 0, held)


def alarm_after(moment: str, fixed: bool) -> bool:
    """Whether the alarm is up: always while the cord is out, and afterwards only if nobody takes it back."""
    return moment == "out" or (moment == "back" and not fixed)


def book(parts: tuple[float, float, float]):
    return ledger("What the server would like to have", "W", [("From supply A", parts[0]), ("From supply B", parts[1]), ("Held back by the brake", parts[2])], "What it wants", "arithmetic")


def w(v: float) -> str:
    return f"{v:,.0f} W"


def _server(parts: tuple[float, float, float]):
    a, b, held = parts
    return bar("server", 1100, [("on", a, f"{w(a)} from A"), ("second", b, f"{w(b)} from B")],
               marks=[(WANTS_W, "wants 1,000 W"), *([(SUPPLY_W, "one: 800 W")] if held else [])], outlines=[(a + b, held, f"{w(held)} held back")] if held else [])


def _step(label: str, when: str, prose: dict[str, str], *, b_in: bool, alarm: bool, firmware: str, idrac: str, cleared: bool = False, hold: int = 3) -> dict:
    parts = a, b, held = feed(b_in, alarm)
    share = (a + b) / WANTS_W
    looks = [
        look("outlet-a", "cord in", tone="on"), look("outlet-b", "cord in" if b_in else "cord out", tone="second" if b_in else "warn"),
        look("supply-a", w(a), tone="on", fill=a / SUPPLY_W), look("supply-b", w(b) if b_in else "no power", tone="second" if b_in else "off", fill=b / SUPPLY_W),
        look("light-a", "green", tone="good"), look("light-b", "green" if b_in else "dark", tone="good" if b_in else "warn"),
        look("alarm", "raised" if alarm else "taken back" if cleared else "quiet", tone="warn" if alarm else "good" if cleared else "off"),
        look("brake", "on" if alarm else "off", tone="warn" if alarm else "off"),
        look("idrac", idrac, tone="good" if cleared else "off"),
        look("firmware", firmware, tone="good" if firmware == FIXED else "warn" if alarm and b_in else "off"),
        look("work", f"{share:.0%}", tone="warn" if held else "good", fill=share),
    ]
    lines = [line("outlet-a", "supply-a", weight=a / WANTS_W), line("supply-a", "server", weight=a / WANTS_W)]
    if b_in:
        lines += [line("outlet-b", "supply-b", tone="second", weight=b / WANTS_W), line("supply-b", "server", tone="second", weight=b / WANTS_W)]
    else:
        lines += [line("outlet-b", "supply-b", tone="warn", moving=False), line("supply-b", "alarm", tone="warn")]
    if alarm:
        lines += [line("alarm", "brake", tone="warn"), line("brake", "server", tone="warn")]
    if cleared:
        lines.append(line("idrac", "alarm", tone="good"))
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, looks=looks, lines=lines, bars=[_server(parts)], book=book(parts),
                lit=["outlet-a", "outlet-b", "supply-a", "supply-b", "server", "light-a", "light-b", "alarm", "brake", "idrac", "firmware", "work"],
                readouts=[readout("lights on the supplies", "both green" if b_in else "one dark"), readout("work getting done", f"{share:.0%}")])


def simulate() -> list[IdeaState]:
    early = "an earlier one"
    return number([
        step(L, SETUP, "Two supplies, each with a cord of its own", dict(
            novice="A power supply turns the electricity from the outlet into what a computer needs. This server has two, and each hangs on a circuit of its own, so that one tripped fuse doesn't stop it. Each can give 800 watts. The server would "
                   "like 1,000, about as much as a small electric heater. Together that is easy. One alone is too small.",
            standard="Two supplies of 800 W on two circuits feed a server that wants 1,000 W. Both together have plenty to spare. One alone is 200 W short, which Dell allows: after a loss the server stays up and may get slower.",
            expert="Two 800 W PSUs, A/B grid, 1,000 W demand: fault tolerant, not fully redundant."),
             when="when it was bought", lit=["outlet-a", "outlet-b", "supply-a", "supply-b", "server"],
             looks=[look("outlet-b", "", tone="second"), look("supply-a", "up to 800 W"), look("supply-b", "up to 800 W", tone="second")],
             lines=[line("outlet-a", "supply-a"), line("outlet-b", "supply-b", tone="second"), line("supply-a", "server"), line("supply-b", "server", tone="second")]),
        step(L, SETUP, "A wire that can only call brake", dict(
            novice="If one supply goes, the other has to carry everything from one moment to the next. That is too quick for any program. So there is a wire for an alarm. When it is raised, the processors slow down at once, as if somebody had "
                   "pulled a brake. A small computer in the server, called iDRAC, looks after such things. Its job is also to say when the alarm is over.",
            standard="Losing a supply raises an alarm on a wire, and the processors slow down at once, before any program could react. iDRAC, the small management computer in the server, is the one that should take the alarm back.",
            expert="PSU loss asserts an SMB alert, and the CPUs throttle in hardware. iDRAC is responsible for clearing it."),
             when="how it works", lit=["alarm", "brake", "idrac", "firmware"], looks=[look("alarm", "quiet", tone="off"), look("brake", "off", tone="off")],
             lines=[line("alarm", "brake", tone="warn", moving=False), line("idrac", "alarm", tone="good", moving=False)]),
        _step("An ordinary day", "Tuesday, 10:00", dict(
            novice="Both cords are in. Each supply gives 500 watts, and the server has all of the 1,000 it wants. Both lights are green.",
            standard="Each supply carries 500 W. Nothing is held back, and both lights are green.",
            expert="500 + 500 W, no throttle."), b_in=True, alarm=False, firmware=early, idrac="watching"),
        _step("Cord B is out", "Tuesday, 10:14", dict(
            novice="Somebody pulls the wrong cord. Supply B has no power, and its light goes dark. The alarm is raised, and the brake is on before anybody has looked round. Supply A gives its 800 watts, and the 200 that are missing are held "
                   "back. The server runs on, a fifth slower. That is how it should be.",
            standard="Supply B loses its cord. The alarm slows the processors at once, and the server gets by on the 800 W of supply A. 200 W are held back. Dell calls a loss of speed at this point expected.",
            expert="B lost: alert, throttle, 800 W on A, 200 W shed. Working as designed."), b_in=False, alarm=True, firmware=early, idrac="watching"),
        _step("The cord is back, and the alarm is taken back", "Tuesday, 10:15, newer firmware", dict(
            novice="A minute later the cord is back. On a server with the newer firmware, iDRAC sees that both supplies are there and takes the alarm back. The brake lets go, and everything is as it was before. Nobody needs to know that "
                   "anything happened.",
            standard="The cord is back. With iDRAC10 firmware 1.10.17.00 the alarm is cleared, the brake lets go, and the server has its 1,000 W again.",
            expert="1.10.17.00: alert cleared on PSU return, full speed."), b_in=True, alarm=False, firmware=FIXED, idrac="all clear", cleared=True),
        _step("The cord is back, and the alarm stays", "Tuesday, 10:15, earlier firmware", dict(
            novice="The same minute on a server with the earlier firmware. The cord is back, and both lights are green. But nobody takes the alarm back, and so the brake stays on. Each supply gives 400 watts and could give twice that. The "
                   "server is a fifth slower, today and tomorrow and next month, and the two lights say the same as on an ordinary day.",
            standard="With the earlier firmware the alarm isn't cleared. Both supplies are back and both lights are green, and the processors stay throttled: 400 W from each, and 200 held back with 600 to spare. Nothing ends this by itself.",
            expert="Pre-1.10.17.00: SMB alert latched. Both PSUs present, CPUs still throttled, 800 of 1,000 W."), b_in=True, alarm=True, firmware=early, idrac="no all clear", hold=5),
        _step("Off the mains once", "Saturday night", dict(
            novice="To get rid of the alarm without new firmware, the server has to lose all power once. Somebody pulls both cords, or has the same done by command, and starts it again. Then the alarm is gone. The price is a stop for a machine "
                   "that was never meant to stop. The better cure is the newer firmware, before the next cord is pulled.",
            standard="Without the update only a full loss of power clears the alarm: both cords out, or a virtual AC cycle by command. The server has to stop for it. After that, 1,000 W again. Updating iDRAC10 to 1.10.17.00 keeps it from "
                     "coming back.",
            expert="AC cycle or virtual AC cycle clears the latch, at the cost of downtime. Then update iDRAC10."), b_in=True, alarm=False, firmware=early, idrac="restarted", hold=4),
    ])


def _answer(supply: int, moment: str, fixed: bool):
    alarm = alarm_after(moment, fixed)
    parts = a, b, held = feed(moment != "out", alarm, supply)
    if moment == "in":
        said, tone = f"Each supply gives {w(a)}, and nobody would notice which firmware is installed.", "good"
    elif not held and moment == "out":
        said, tone = f"Supply A carries all {w(a)} alone, so nothing has to be held back.", "good"
    elif moment == "out":
        said, tone = f"Supply A gives {w(a)}, and {w(held)} are held back until the cord is in again.", "on"
    elif held:
        said, tone = f"Both lights are green, and {w(held)} are still held back, until the server has been off the mains once.", "warn"
    else:
        said, tone = "Everything is as it was before the cord came out.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Pull the cord yourself",
    L(novice="Choose how large each supply is, what happens to cord B, and which firmware is installed. Look for the one case in which both lights are green and the server is slow all the same.",
      standard="Choose the size of the supplies, the state of cord B and the firmware. Only one combination is slow with both cords in. For supplies that could carry everything alone, the page assumes that no brake is needed.",
      expert="PSU rating, feed state, iDRAC10 build. One latent-throttle case. FR-sized PSUs are assumed unaffected."),
    [("supply", "Each supply gives up to", [(w(n), n) for n in (SUPPLY_W, 1100, 1400)], 0),
     ("moment", "Cord B", [("is in", "in"), ("is out", "out"), ("was out, and is back", "back")], 2),
     ("fixed", "iDRAC10 firmware", [("an earlier one", False), (FIXED, True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Power from supply A",
    second="Power from supply B",
    good="In order, or taken back",
    warn="Cord out, alarm, brake and what they cost",
    ledger={"From supply A": "on", "From supply B": "second", "Held back by the brake": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
