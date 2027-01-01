"""100 devices are plugged in, and a switch that asks each one who it is.

The ledger splits them into those let in, those still waiting and those kept out.
Laptops answer for themselves, silent devices are looked up when the wait is over,
and nobody gets in without the sign-in server.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DEVICES, LAPTOPS, QUICK_SECONDS, SHORT_WAIT, SILENT, SLOW_LAPTOPS, SLOW_SECONDS, STRANGERS, WAIT_SECONDS
from .leveling import L

ACT_PHASE = "who-is-there"
ACT_TITLE = "Plug in 100 devices, and see who may speak"
INTRO = L(
    novice="In most offices a network socket in the wall works for anybody who plugs something in. A switch, the box behind all the sockets, can be told to ask first: who are you? A company laptop can answer. A "
           "printer can't. Watch how long the switch waits for it, and what happens when the computer that knows all the right answers is down.",
    standard="With 802.1X a PowerSwitch lets nothing through a socket until the device has signed in. Laptops answer at once. Printers and cameras can't, and the switch waits, 90 seconds on the model read about, "
             "before it goes by their address instead.",
    expert="802.1X with MAB fallback: the guest-vlan-period decides how long silent hosts stay dark, and RADIUS reachability decides whether anyone gets in.")


def groups(seconds: int, wait: int, server: bool) -> dict[str, tuple[int, int, int]]:
    """For each kind of device: let in, still waiting, kept out, ``seconds`` after the cables went in."""
    over = seconds >= wait
    if not server:
        return {"laptops": (0, 0, LAPTOPS) if over else (0, LAPTOPS, 0),
                "silent": (0, 0, SILENT) if over else (0, SILENT, 0), "strangers": (0, 0, STRANGERS) if over else (0, STRANGERS, 0)}
    answered = (LAPTOPS - SLOW_LAPTOPS if seconds >= QUICK_SECONDS else 0) + (SLOW_LAPTOPS if SLOW_SECONDS <= min(seconds, wait) else 0)
    rest = LAPTOPS - answered
    return {"laptops": (answered, 0, rest) if over else (answered, rest, 0),
            "silent": (SILENT, 0, 0) if over else (0, SILENT, 0),
            "strangers": (0, 0, STRANGERS) if over else (0, STRANGERS, 0)}


def total(found: dict[str, tuple[int, int, int]]) -> tuple[int, int, int]:
    return tuple(sum(g[i] for g in found.values()) for i in range(3))


def book(parts: tuple[int, int, int]):
    return ledger("The 100 devices", "devices", [("Let in", parts[0]), ("Still waiting", parts[1]), ("Kept out", parts[2])], "All devices plugged in", "arithmetic")


def _door(name: str, parts: tuple[int, int, int]):
    inside, waiting, out = parts
    if out:
        return look(f"door-{name}", f"{out} stay shut" if inside else "stays shut", tone="warn")
    if waiting:
        return look(f"door-{name}", f"{waiting} shut" if inside else "shut", tone="second")
    return look(f"door-{name}", "all open", tone="good")


def _step(label: str, when: str, seconds: int, prose: dict[str, str], *, wait: int = WAIT_SECONDS, server: bool = True, hold: int = 3) -> dict:
    found = groups(seconds, wait, server)
    parts = total(found)
    over = seconds >= wait
    looks = [look("server", "answers" if server else "no answer", tone="good" if server else "warn"),
             look("question", "given up" if over else "who are you?", tone="off" if over else "on"),
             look("wait", f"{seconds} s", tone="on", fill=max(seconds, 1) / WAIT_SECONDS)]
    lit = ["server", "question", "wait", "switch"]
    lines = []
    for name, (inside, waiting, out) in found.items():
        label_of = {"laptops": f"{inside} in", "silent": "silent", "strangers": "silent"}[name]
        tone = "warn" if out else "second" if waiting else "good"
        looks.append(look(name, f"{inside} in" if inside else ("waiting" if waiting else "outside") if name == "laptops" else label_of, tone=tone, cells=[("good", inside), ("second", waiting), ("warn", out)]))
        looks.append(_door(name, found[name]))
        lit += [name, f"door-{name}"]
        lines.append(line(name, f"door-{name}", tone="good" if inside else "warn" if out else "second", weight=0.5, moving=bool(inside)))
    if seconds >= QUICK_SECONDS:
        lines.append(line("switch", "server", tone="on" if server else "warn", weight=0.5, moving=server))
    if over and server:
        looks.append(look("addresses", f"{SILENT} found", tone="on"))
        lines.append(line("switch", "addresses", tone="on", weight=0.5))
        lit.append("addresses")
    elif over:
        looks.append(look("second-server", "there is none", tone="off"))
        lit.append("second-server")
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("seconds since the cables went in", str(seconds)), readout("the switch waits", f"{wait} seconds")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A socket that is open to anybody", dict(
            novice="A switch is the box that all the network sockets in an office lead to. Normally whoever plugs in a cable is on the network, be it a laptop, a printer or something a visitor brought along. Here "
                   f"are {DEVICES} devices in one building, one square for each.",
            standard=f"All the sockets of an office lead to a switch, and normally whatever is plugged in is on the network. In this building there are {DEVICES} devices: {LAPTOPS} laptops, {SILENT} printers and cameras, and {STRANGERS} that "
                     "nobody knows.",
            expert=f"{DEVICES} access ports: {LAPTOPS} supplicants, {SILENT} headless hosts, {STRANGERS} unknown."),
             when="the day before", lit=["laptops", "silent", "strangers", "switch", "door-laptops", "door-silent", "door-strangers"],
             looks=[look("door-laptops", "open", tone="good"), look("door-silent", "open", tone="good"), look("door-strangers", "open", tone="good")]),
        step(L, SETUP, "The rule is turned round", dict(
            novice="Now every socket gets a barrier, and it is down. The switch asks each newcomer who it is. It doesn't know the right answers itself. It passes them on to one computer in the cellar, the sign-in server, "
                   "and that one says yes or no. The method is called 802.1X.",
            standard="With 802.1X every socket starts shut. The switch asks each device who it is and passes the answer on to a sign-in server, called RADIUS, which says yes or no. Until then nothing else gets through.",
            expert="802.1X enabled: EAPOL to the host, EAP over RADIUS to the server, port unauthorized until accept."),
             when="the evening before", lit=["switch", "door-laptops", "door-silent", "door-strangers", "question", "server"],
             looks=[*[look(f"door-{n}", "shut", tone="off") for n in ("laptops", "silent", "strangers")], look("question", "who are you?"), look("server", "knows who", tone="good")],
             lines=[line("switch", "server", moving=False)]),
        _step("Everything is plugged in", "08:00:00", 0, dict(
            novice="All 100 cables go in at the same moment. Every barrier is down, and the switch asks: who are you? Blue means waiting.",
            standard="All 100 devices are plugged in at once. Every socket is shut, and the switch asks each one who it is. Blue is waiting.",
            expert="t = 0: 100 ports unauthorized, EAP identity requests out.")),
        _step("The laptops answer", "08:00:02", QUICK_SECONDS, dict(
            novice=f"A company laptop has a small program that knows this question. It shows a certificate, a kind of digital identity card, and the server says yes. After two seconds {LAPTOPS - SLOW_LAPTOPS} laptops are in, in green. Eight "
                   "others are still starting. The printers and cameras don't understand the question and say nothing.",
            standard=f"{LAPTOPS - SLOW_LAPTOPS} laptops show their certificate, and the server says yes. Eight more are still starting up. The {SILENT} printers and cameras have no program for this, and the {STRANGERS} strangers don't answer either.",
            expert=f"{LAPTOPS - SLOW_LAPTOPS} EAP-TLS accepts. 8 slow supplicants, {SILENT + STRANGERS} ports with no EAPOL response.")),
        _step("The switch gives up asking", "08:01:30", WAIT_SECONDS, dict(
            novice="The switch can't know whether a printer is dumb or only slow. So it waits for a minute and a half. Then it stops asking and looks at the address, a number that every network device carries. It asks the server "
                   f"whether this number is on the list. All {SILENT} printers and cameras are, and their barriers go up. The {STRANGERS} strangers aren't.",
            standard=f"The switch can't tell a dumb device from a slow one, so it waits, here {WAIT_SECONDS} seconds. Then it goes by the device's address and has the server look it up. The {SILENT} printers and cameras are on the list and get in. The "
                     f"{STRANGERS} strangers aren't and stay out. The slow laptops signed in meanwhile, after {SLOW_SECONDS} seconds.",
            expert=f"guest-vlan-period expires at {WAIT_SECONDS} s, MAB runs: {SILENT} accepts, {STRANGERS} rejects."), hold=5),
        _step("A shorter wait, and eight laptops outside", "another day, 08:00:10", SHORT_WAIT, dict(
            novice=f"Nobody likes a printer that is dead for a minute and a half each morning. So somebody makes the wait {SHORT_WAIT} seconds. Now the printers are quick. But eight laptops needed {SLOW_SECONDS} seconds to start. After ten the switch has "
                   "taken them for printers, and their numbers aren't on the list of printers.",
            standard=f"With a wait of {SHORT_WAIT} seconds the printers are in after ten. But eight laptops need {SLOW_SECONDS} seconds until their program runs. The switch takes them for silent devices, finds no such address on the list, and at this moment "
                     "they are outside. Whether they get in later isn't said on the pages that were read.",
            expert=f"guest-vlan-period {SHORT_WAIT}: MAB at 10 s, before 8 slow supplicants have started. 13 rejects at that point."), wait=SHORT_WAIT, hold=4),
        _step("The server in the cellar is down", "one Monday, 08:01:30", WAIT_SECONDS, dict(
            novice="One Monday the computer in the cellar is off. The laptops answer as they always do, but nobody can say whether the answer is right. Nor can anybody look up the printers. The switch keeps every barrier down. This is the "
                   "price: a rule that asks one computer about everybody makes that computer the most important one in the house. A second server takes over, if somebody has set one up.",
            standard="One Monday the sign-in server is down, and everything is plugged in anew. The laptops answer, and nobody can check it. Nobody can look up an address either. All 100 stay out. On the model read about there was no command "
                     "to let them in all the same. A second server would have answered, and nobody had set one up.",
            expert="RADIUS unreachable: no accepts for dot1x or MAB, and no server-dead action on the N3048P. Configure a second server."), server=False, hold=4),
    ])


MOMENTS = {"start": "As they are plugged in", "two": "After 2 seconds", "over": "When the wait is over"}


def _answer(wait: int, moment: str, server: str):
    works = server != "down"
    seconds = {"start": 0, "two": QUICK_SECONDS, "over": wait}[moment]
    parts = total(groups(seconds, wait, works))
    inside, waiting, out = parts
    if moment == "start":
        said, tone = "Every socket is shut, and the switch has just asked.", "second"
    elif waiting:
        said, tone = (f"{inside} laptops are in, and {waiting} devices wait." if inside else "The laptops have answered, but nobody can check it. All 100 wait."), "second" if inside else "warn"
    elif not works:
        said, tone = f"After {wait} seconds nobody is in: without the server no answer and no address can be checked.", "warn"
    elif out > STRANGERS:
        said, tone = f"After {wait} seconds the printers are in, but {out - STRANGERS} slow laptops have been taken for printers and stand outside.", "warn"
    else:
        said, tone = f"After {wait} seconds {inside} are in, and only the {out} strangers are outside. The printers waited {wait} seconds for it.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Make the wait shorter, or pull the server's plug",
    L(novice=f"Choose how long the switch waits for an answer, when you look, and whether the server in the cellar works. The slowest laptops need {SLOW_SECONDS} seconds to start. Look for the shortest wait that leaves none of them outside.",
      standard=f"Choose the wait, the moment and the state of the server. The slowest laptops answer after {SLOW_SECONDS} seconds, so a wait shorter than that locks them out, and a longer one only keeps the printers waiting.",
      expert=f"guest-vlan-period against the slowest supplicant ({SLOW_SECONDS} s), and RADIUS availability."),
    [("wait", "The switch waits for an answer", [(f"{n} seconds", n) for n in (SHORT_WAIT, 30, 45, 60, WAIT_SECONDS)], 4),
     ("moment", "You look", [(name, key) for key, name in MOMENTS.items()], 2),
     ("server", "The sign-in server", [("Answers", "up"), ("Is down", "down"), ("Is down, and a second one answers", "second")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The switch asks, waits or looks something up",
    second="Waiting in front of a shut socket",
    good="Let in, and the server that says yes",
    warn="Kept out, or a server that is down",
    off="Not asked, or not there",
    ledger={"Let in": "good", "Still waiting": "second", "Kept out": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert DEVICES == 100
