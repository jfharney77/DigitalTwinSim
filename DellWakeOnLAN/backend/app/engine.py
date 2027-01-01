"""500 computers that are off, a call at two in the morning, and who hears it.

The ledger splits them into awake, called and deaf, and never called. To hear the
call a computer needs power, permission to wake, and a network port that hasn't
been put to sleep with the rest.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COMPUTERS, CONDITIONS, EACH_RIGHT, NETWORK_A, NETWORK_B, REPLACED, UNPLUGGED
from .leveling import L

ACT_PHASE = "two-in-the-morning"
ACT_TITLE = "Call 500 computers that are off"

INTRO = L(
    novice="At night 500 computers are to get an update, and all of them are off. A computer that is off isn't quite off. A small part of it can stay awake and listen for its own number. Then it presses the power button from the inside. See what happens "
           "when another setting, a few lines further down in the same menu, puts that small part to sleep too.",
    standard="Wake-on-LAN starts a computer with a message over the network, because its network port keeps listening while everything else is off. A second setting, deep sleep, saves a little power by switching that port off too. Both can be on, and then the "
             "computer has been told to listen and can't.",
    expert="WoL needs a powered NIC in S5. Deep Sleep Control removes it, and both BIOS options can be enabled together.")


def hears(*, power: bool, wake_allowed: bool, deep_sleep: bool, fast_start: bool = False) -> bool:
    """Would this computer, switched off, hear a call with its number in it?"""
    return power and wake_allowed and not deep_sleep and not fast_start


def socket_light(*, power: bool, deep_sleep: bool) -> bool:
    """The light at the network socket of a computer that is off."""
    return power and not deep_sleep


def night(deep: int, both_networks: bool, others: int = 0) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """For each network: awake, called and deaf, never called.

    ``deep`` computers sleep deeply, counted from the first network on. ``others`` are deaf
    for another reason; they are found in the second network first and aren't deep sleepers.
    """
    deep_a = min(deep, NETWORK_A)
    deep_b = deep - deep_a
    other_b = min(others, NETWORK_B - deep_b)
    other_a = min(others - other_b, NETWORK_A - deep_a)
    deaf_a, deaf_b = deep_a + other_a, deep_b + other_b
    first = (NETWORK_A - deaf_a, deaf_a, 0)
    return first, ((NETWORK_B - deaf_b, deaf_b, 0) if both_networks else (0, 0, NETWORK_B))


def all_right(share: float = EACH_RIGHT, conditions: int = CONDITIONS, computers: int = COMPUTERS) -> int:
    """How many wake if each condition holds on this share of them, independently."""
    return round(computers * share ** conditions)


def book(parts):
    awake, deaf, never = (sum(p) for p in zip(*parts))
    return ledger("The 500 computers", "computers", [("Awake", awake), ("Called and deaf", deaf), ("Never called", never)], "All computers", "arithmetic")


#: How the computer drawn large stands: (deep sleep, mains power).
_SEEN = {"both on": (True, True), "right": (False, True), "replaced": (True, True), "unplugged": (False, False)}


def _close(which: str) -> tuple[list, list]:
    """The computer seen close: its looks and the lines inside it."""
    deep, power = _SEEN[which]
    ear = hears(power=power, wake_allowed=True, deep_sleep=deep)
    lit = socket_light(power=power, deep_sleep=deep)
    looks = [look("wake-setting", "on", tone="good"), look("deep-sleep", "on" if deep else "off", tone="warn" if deep else "good"),
             look("ear", "listens" if ear else "asleep" if power else "no power", tone="good" if ear else "warn"),
             look("light", "lit" if lit else "dark", tone="good" if lit else "warn"),
             look("mains", "plugged in" if power else "pulled out", tone="good" if power else "warn"), look("fast-start", "off", tone="good")]
    lines = [line("mains", "ear", tone="good", weight=0.4)] if lit else []
    if lit:
        lines.append(line("ear", "light", tone="good", weight=0.4))
    return looks, lines


def _step(label: str, when: str, deep: int, both: bool, others: int, seen: str, prose: dict[str, str], hold: int = 3) -> dict:
    a, b = parts = night(deep, both, others)
    awake, deaf, never = (sum(p) for p in zip(*parts))
    lights = COMPUTERS - deep - others
    close, inner = _close(seen)
    looks = [
        look("caller", "to both networks" if both else "to the first network", tone="on"),
        look("door", "lets the call pass" if both else "nothing comes here", tone="on" if both else "second"),
        look("network-a", f"{a[0]} of {NETWORK_A} awake" if a[0] else "nobody wakes", tone="warn" if a[1] else "on", cells=[("on", a[0]), ("warn", a[1])]),
        look("network-b", "never called" if b[2] else f"{b[0]} of {NETWORK_B} awake", tone="second" if b[2] else "warn" if b[1] else "on", cells=[("on", b[0]), ("warn", b[1]), ("second", b[2])]),
        *close,
    ]
    lines = [line("caller", "network-a", tone="on", weight=0.6), *inner]
    if both:
        lines += [line("caller", "door", tone="on", weight=0.6), line("door", "network-b", tone="on", weight=0.6)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["caller", "door", "network-a", "network-b", "wake-setting", "deep-sleep", "ear", "light", "mains", "fast-start"], looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("lights at the sockets, the evening before", f"{lights} of {COMPUTERS}"), readout("still dark", str(deaf + never))])


def simulate() -> list[IdeaState]:
    asleep = [look("network-a", "all off", tone="off", cells=[("off", NETWORK_A)]), look("network-b", "all off", tone="off", cells=[("off", NETWORK_B)])]
    return number([
        step(L, SETUP, "500 computers, and all of them are off", dict(
            novice="Every small square is a computer in an office, and everybody has gone home. At two in the morning they should all start, take an update and go off again. Nobody wants to walk past 500 desks and press buttons. So the program on the left "
                   "calls them over the network. There are two networks, 300 computers in one and 200 in the other, with a door between them.",
            standard="500 office desktops in two networks, all switched off for the night. At two in the morning a program wants to start them for an update, with a call over the network. Between the two networks is a router, drawn as a door.",
            expert="500 desktops in S5, two subnets of 300 and 200, one management host."),
             when="Monday evening", lit=["caller", "network-a", "network-b", "door"], looks=asleep),
        step(L, SETUP, "Off isn't quite off", dict(
            novice="On the right is one of the 500, seen close. Its screen is dark and its fans stand still. But as long as it is plugged in, its network port can stay awake, with a little power from the wall. It listens for one thing only, a message with its "
                   "own number in it. When that comes, it starts the computer. Above it are two settings from the same menu. One allows this waking. The other, deep sleep, lets the computer use even less power while it is off.",
            standard="One computer seen close. With mains power its network port can go on listening while the rest is off. A message with its own number in it makes it start the computer. Two settings in the same menu matter here: one allows waking, and the other, "
                     "deep sleep, cuts the power used while it is off.",
            expert="NIC on auxiliary power awaiting a magic packet. Wake-on-LAN and Deep Sleep Control sit in the same BIOS setup."),
             when="Monday evening", lit=["mains", "ear", "wake-setting", "deep-sleep"], looks=[look("mains", "plugged in", tone="good")], lines=[line("mains", "ear", tone="good")]),
        _step("Told to listen, and deaf", "Tuesday, 02:00", COMPUTERS, False, 0, "both on", dict(
            novice="On all 500 somebody has switched on \"wake by network\". Deep sleep was on already, as the makers had left it. At two in the morning the call goes out to the first network, and nothing happens. Not one computer wakes. Each has been told to listen, "
                   "and each has had its ears stopped. And the light at the network socket, which nobody looked at, was dark on every one of them.",
            standard="Waking by network is allowed on all 500, and deep sleep is on as well. The call reaches the 300 in the first network, and none of them wakes, because deep sleep has switched off the very port that should listen. The light at the socket was "
                     "dark on all of them the evening before.",
            expert="WoL enabled, Deep Sleep enabled: 0 / 300 / 200. NIC unpowered in S5, link LED off."), hold=6),
        _step("Deep sleep is switched off", "Wednesday, 02:00", 0, False, 0, "right", dict(
            novice="On Tuesday deep sleep is switched off on all 500. That night the first network lights up, all 300 of them. They use a little more power from now on, every night. The other 200 could hear now, but nobody called them. The call wasn't passed on at the door.",
            standard="With deep sleep off everywhere, all 300 in the first network wake. The price is a little more power each night. The other 200 could hear, but the call stays in the first network.",
            expert="Deep Sleep disabled: 300 / 0 / 200. Broadcast doesn't cross the router."), hold=4),
        _step("The call goes to both networks", "Thursday, 02:00", 0, True, 0, "right", dict(
            novice="Now the call goes to everybody in both networks, and the door has been told to let it through. All 500 wake, take their update and go off again. It works, and the matter is soon forgotten.",
            standard="The call is now sent to everybody in both networks, and the router lets it through. All 500 wake.",
            expert="Subnet-directed broadcast to both: 500 / 0 / 0.")),
        _step("100 are replaced, and nobody thinks of it", "in spring, 02:00", REPLACED, True, 0, "replaced", dict(
            novice="In spring 100 computers are replaced, and on these deep sleep is on when they come out of the box. The setting lives inside each machine, so it left with the old ones. The next call wakes 400. The 100 stay dark, and nothing says so, except the "
                   "light at their sockets.",
            standard="100 computers are replaced by others on which deep sleep is on as delivered. The setting was in the old machines and left with them. 400 wake, and 100 are deaf again.",
            expert="100 swaps with Deep Sleep on by default: 400 / 100 / 0. Settings are per box."), hold=4),
        _step("Over the weekend, 40 plugs are pulled", "a Monday, 02:00", REPLACED, True, UNPLUGGED, "unplugged", dict(
            novice="On Friday somebody meant well and pulled 40 plugs to save power. A computer without mains power hears nothing, whatever its settings are. 360 wake. Somebody who had walked past the sockets on Friday evening would have counted 360 lights.",
            standard="40 of the others were unplugged on Friday. Without mains power no setting helps. 360 wake, as many as there were lights at the sockets the evening before.",
            expert="40 without AC: 360 / 140 / 0. Link LEDs predicted it.")),
    ])


def _answer(deep: int, both: bool, other: tuple[str, int]):
    why, others = other
    parts = night(deep, both, others)
    awake, deaf, never = (sum(p) for p in zip(*parts))
    if awake == COMPUTERS:
        return book(parts), "All 500 wake, take their update and go off again.", "good"
    said = [f"{awake} wake." if awake else "Nobody wakes."]
    if deaf:
        reasons = [*(["deep sleep is on"] if deep else []), *([why] if others and both else [])]
        said.append(f"{deaf} were called and didn't hear it, because {' or '.join(reasons)}.")
    if never:
        said.append(f"{never} were never called.")
    return book(parts), " ".join(said), "warn" if deaf else "second"


WHAT_IF = what_if(
    "Call them yourself",
    L(novice="Choose on how many computers deep sleep is on, how far the call goes, and what else is wrong. \"Wake by network\" is on everywhere, unless you choose otherwise. Look for the only way to reach all 500.",
      standard="Choose how many sleep deeply, how far the call reaches and what else is wrong. Only one combination wakes all 500.",
      expert="Deep Sleep count, broadcast scope and a second fault on 40 units."),
    [("deep", "Deep sleep is on", [("on none", 0), ("on 100 in the first network", REPLACED), ("on 250 in the first network", 250), ("on all 500", COMPUTERS)], 3),
     ("both", "The call goes to", [("the first network", False), ("both networks", True)], 0),
     ("other", "And on 40 computers of the second network", [("nothing else is wrong", ("", 0)), ("the plug is pulled", ("the plug is pulled", UNPLUGGED)), ("waking isn't allowed", ("waking isn't allowed", UNPLUGGED)),
                                     ("Windows's fast start is on", ("Windows's fast start is on", UNPLUGGED))], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Awake, and the call on its way",
    second="Never called",
    good="Set right, and able to hear",
    warn="Called and deaf, or what makes it so",
    off="Switched off, and not called yet",
    ledger={"Awake": "on", "Called and deaf": "warn", "Never called": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
