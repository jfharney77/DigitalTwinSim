"""60 devices on 48 sockets: who gets in when a socket knows only so many names.

The switch counts addresses. It can't see a person, a phone or a thief, and the
ledger shows what follows from that.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPIED, PHONES, SOCKETS, STRANGERS, SWAPPED
from .leveling import L

ACT_PHASE = "one-name-a-socket"
ACT_TITLE = "Sixty devices, and a list at every socket"

INTRO = L(
    novice="An office has many network sockets in its walls, and whoever plugs something in is on the network. Dell's switches can put a list at each socket: only this device, and nobody else. They know a device by its address, "
           "a number that it says at every word. Watch who is shut out by this, and then watch somebody who simply says a different number.",
    standard="Port security lets a switch learn a fixed number of device addresses on each port and drop everybody else. One address a port shuts out the strangers, and the computers behind telephones too. Set with care, it is "
             "right for everybody, except for a stranger who uses an address that is already on the list.",
    expert="Port security by MAC count: false positives behind IP phones, station moves, and MAC spoofing, over 48 ports.")


def admitted(rule: str, phones: int = PHONES, copied: int = 0, swapped: int = 0) -> tuple[int, int, int, int]:
    """Rightful in, rightful out, strangers in, strangers out.

    ``rule`` is "off", "one" (one name everywhere), "phones" (two where a phone is) or
    "proof" (every device has to prove who it is). A stranger who copies an address
    pulls out the plug of the device it belongs to.
    """
    rightful = SOCKETS + phones
    if rule == "off":
        return rightful, 0, STRANGERS, 0
    if rule == "proof":
        return rightful, 0, 0, STRANGERS
    out = (phones if rule == "one" else 0) + copied + swapped
    return rightful - out, out, copied, STRANGERS - copied


def names(rule: str, phones: int = PHONES) -> int:
    """Addresses the switch has on its lists."""
    return {"off": SOCKETS + phones + STRANGERS, "one": SOCKETS}.get(rule, SOCKETS + phones)


def book(parts: tuple[int, int, int, int]):
    return ledger("All devices on the floor", "devices", list(zip(("Ours, and in", "Ours, and shut out", "Strangers who are in", "Strangers kept out"), parts)), "Devices in all", "arithmetic")


RULES = {"off": "no list", "one": "one name everywhere", "phones": "two where a phone is", "proof": "prove who you are"}


def _step(label: str, when: str, rule: str, prose: dict[str, str], *, copied: int = 0, swapped: int = 0, log: str, log_tone: str, hold: int = 3) -> dict:
    parts = admitted(rule, copied=copied, swapped=swapped)
    ours_in, ours_out, alien_in, alien_out = parts
    single = SOCKETS - PHONES
    away = copied + swapped
    behind = PHONES if rule == "one" else 0
    lines = [line("desks", "sockets", tone="good", weight=0.7),
             line("phones", "sockets", tone="good", weight=0.35),
             line("strangers", "sockets", tone="warn" if alien_in else "off", weight=0.3 if alien_in else 0.2, moving=bool(alien_in)),
             line("sockets", "network", tone="good", weight=0.7)]
    if log_tone == "on":
        lines.append(line("sockets", "log", tone="on", weight=0.25))
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(parts), lines=lines, lit=["desks", "phones", "strangers", "sockets", "rule", "network", "known", "log"],
                looks=[look("desks", f"{single - away} in, {away} shut out" if away else f"all {single} in", tone="second" if away else "good", cells=[("good", single - away), ("second", away)]),
                       look("phones", f"{PHONES} phones in, {behind} computers out" if behind else "all 16 in", tone="second" if behind else "good", cells=[("good", 2 * PHONES - behind), ("second", behind)]),
                       look("strangers", f"all {STRANGERS} in" if alien_in == STRANGERS else f"{alien_in} in, {alien_out} kept out" if alien_in else f"all {STRANGERS} kept out", tone="warn" if alien_in else "off",
                            cells=[("warn", alien_in), ("off", alien_out)]),
                       look("sockets", {"off": "open to all", "proof": "a check at each"}.get(rule, "a list at each"), tone="off" if rule == "off" else "on", cells=[("off" if rule == "off" else "on", SOCKETS)]),
                       look("rule", RULES[rule], tone="off" if rule == "off" else "on"),
                       look("network", f"{ours_in + alien_in} devices", tone="warn" if alien_in else "good"),
                       look("known", str(names(rule)), tone="off" if rule == "off" else "on"), look("log", log, tone=log_tone)],
                readouts=[readout("ours, shut out", str(ours_out)), readout("strangers on the network", str(alien_in))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Every socket leads into the network", dict(
            novice="This is one floor of an office with 48 sockets in the walls. All of them lead to one switch, a box that connects computers. 40 sockets have one computer. At the other eight a telephone is plugged in, and the "
                   "computer is plugged into the telephone. That makes 56 devices that belong here.",
            standard="One floor with 48 sockets, all in use. Forty have a computer. Eight have a phone with a computer plugged in behind it, two devices on one socket. That makes 56.",
            expert="48 access ports: 40 with one host, 8 with IP phone plus daisy-chained PC. 56 legitimate MACs."),
             when="an ordinary Monday", lit=["desks", "phones", "sockets", "network"],
             looks=[look("desks", "40 computers", tone="good", cells=[("good", 40)]), look("phones", "8 phones, 8 computers", tone="good", cells=[("good", 16)])],
             lines=[line("desks", "sockets", tone="good", weight=0.7), line("phones", "sockets", tone="good", weight=0.35), line("sockets", "network", tone="good", weight=0.7)]),
        step(L, SETUP, "Each device says its number", dict(
            novice="Every network device has an address from the factory, a long number. It puts it on everything it sends, so the switch hears it with the first word. Meanwhile somebody has put a small box under a desk and "
                   "plugged four devices into it that nobody here knows.",
            standard="Every device puts its own address, the MAC address, on all it sends, so the switch knows it from the first packet. Under one desk somebody has put a small box with four strange devices on it.",
            expert="Source MACs are learned per port. An unmanaged switch under a desk adds four unknown hosts to an occupied port."),
             when="the same day", lit=["strangers", "sockets", "known"], looks=[look("strangers", "on a box under a desk", tone="warn", cells=[("warn", STRANGERS)]), look("known", "counts them", tone="on")],
             lines=[line("strangers", "sockets", tone="warn", weight=0.3)]),
        _step("Nobody watches", "Tuesday", "off", dict(
            novice="As the switch comes from the factory, it doesn't ask anybody anything. All 60 devices are in, the four strange ones too. The switch has written down all their numbers, but only to know where to send things.",
            standard="Port security is off as delivered. All 60 devices get in, strangers included. The switch knows their addresses, but uses them only to deliver.",
            expert="Disabled by default: 60 MACs learned, 60 forwarding."), log="empty", log_tone="off"),
        _step("One name for each socket", "Wednesday", "one", dict(
            novice="Now there is a list at every socket with room for one name, and the first to speak is written down. The four strangers stay outside, because the computer at that socket had spoken first. But eight of our own stay "
                   "outside as well. At their sockets the phone spoke first, and the computer behind it is the second. People can call the help desk, and they do.",
            standard="Port security is on with Dell's default, one address a port. The first address heard is learned, and the rest are dropped. That stops the four strangers, and also the eight computers behind phones, because the "
                     "phone was heard first.",
            expert="Maximum 1, protect mode: 4 rogue hosts dropped, and 8 PCs behind phones with them."), log="12 refused", log_tone="on"),
        _step("Two names where there is a phone", "Wednesday afternoon", "phones", dict(
            novice="Somebody writes a two in place of the one at the eight sockets with a phone. Now everybody who belongs here is in, and the four strangers are out. It took two small numbers. If the floor always stayed like this, "
                   "the story would be over.",
            standard="The limit on the eight phone ports goes up to two. All 56 rightful devices are in, and all four strangers are out.",
            expert="Maximum 2 on the 8 phone ports: 56 in, 4 out, no false positives."), log="4 refused", log_tone="on"),
        _step("Two colleagues swap desks", "Thursday", "phones", dict(
            novice="Two people change places and take their computers along. At each of the two sockets the other one's name is still on the list. So both are refused, though they have worked here for years. Somebody has to come and "
                   "clear the two lists. The switch doesn't know people. It knows numbers and sockets.",
            standard="Two colleagues swap desks with their computers. Each address is still on the list of the old port and not on that of the new one, so both are dropped until somebody clears the two entries.",
            expert="Station move between secured ports: violation on both until the learned MACs are cleared."), swapped=SWAPPED, log="6 refused", log_tone="on"),
        _step("A stranger says our number", "Friday evening", "phones", dict(
            novice="The lists are in order again. In the evening a stranger reads the number on a sticker under a computer, pulls its plug, and tells their own laptop to use that number. One short command is enough. The switch "
                   "hears the right number at the right socket and lets it in. All 56 names are on the lists, and nothing new is in the log. One of the names isn't who it says.",
            standard="The two entries have been cleared. A stranger unplugs a computer and gives their own laptop its address. To the switch it is the same address on the same port. The laptop is in, 56 names are on the lists as "
                     "before, and nothing is logged, because nothing looks wrong.",
            expert="MAC spoofing on the legitimate port with the owner unplugged: no violation, no move, no log."), copied=COPIED, log="nothing new", log_tone="off", hold=5),
        _step("Ask for a proof and not for a name", "a month later", "proof", dict(
            novice="The office wants more, and turns on another check called 802.1X. Each device now has to prove who it is, with a password or something like a signed pass. Knowing its number doesn't help any more. All four strangers are "
                   "out again. The price is work: every computer and every phone needs its proof, and a server has to be there to check it, day and night.",
            standard="With 802.1X a device has to prove its identity to a server before the port carries anything. A copied address is worth nothing then. The price is a proof on every device, phones and printers included, and a "
                     "server that must always answer.",
            expert="802.1X with RADIUS: MAC spoofing alone no longer admits. Costs: supplicants, credentials, server availability."), log="4 refused", log_tone="on", hold=4),
    ])


def _answer(rule: str, phones: int, copied: int):
    parts = admitted(rule, phones, copied)
    _, out, alien, _ = parts
    if rule == "off":
        said, tone = f"Everybody is in, and so are all {alien} strangers. Nobody had to copy anything.", "warn"
    elif alien:
        said = (f"{alien} {'stranger is' if alien == 1 else 'strangers are'} in under {'a name' if alien == 1 else 'names'} from the list, and the switch has written nothing about {'it' if alien == 1 else 'them'}."
                + (f" {out} of our own devices {'is' if out == 1 else 'are'} out."))
        tone = "warn"
    elif out:
        said, tone = f"The strangers are out, and so are {out} of our own computers, because the phone in front of each was heard first.", "second"
    elif rule == "proof":
        said, tone = "Everybody who can prove it is in, and nobody else. A copied address doesn't help.", "good"
    else:
        said, tone = f"All {parts[0]} devices that belong here are in, and no stranger is.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Set the lists yourself",
    L(novice="Choose the rule, how many sockets have a phone with a computer behind it, and how many of the four strangers copy the address of a computer after pulling its plug. Look for the rule that a copied address can't get past.",
      standard="Choose the rule, the number of phone ports and how many of the four strangers use a copied address. Each of these has pulled the plug of the device it belongs to.",
      expert="Policy × phone ports × spoofing hosts. Each spoofer displaces the legitimate owner."),
    [("rule", "The rule", [("none", "off"), ("one name everywhere", "one"), ("two names where a phone is", "phones"), ("a proof of identity", "proof")], 1),
     ("phones", "Sockets with a phone", [(str(n), n) for n in (0, 4, 8, 16)], 2),
     ("copied", "Strangers who copy an address", [(str(n), n) for n in (0, 1, 2, 4)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The lists, and what the switch knows",
    second="Ours, and shut out",
    good="Ours, and in",
    warn="A stranger on the network",
    off="Kept out, or nobody is watching",
    ledger={"Ours, and in": "good", "Ours, and shut out": "second", "Strangers who are in": "warn", "Strangers kept out": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
