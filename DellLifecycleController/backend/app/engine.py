"""A new card made to behave like the dead one: which of its settings come back, and which firmware it ends with.

The ledger counts the 40 settings of two parts by who set them last: somebody long
ago, the factory, or nobody yet. The rule for one swap is ``replace``; the
act and the reader's panel both use it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CARD_NEWER, CARD_NOTED, CARD_OLDER, CARD_SETTINGS, RAID_BY_HAND, RAID_NEWER, RAID_NOTED, RAID_SETTINGS
from .leveling import L

ACT_PHASE = "swap"
ACT_TITLE = "Replace a card, restart, and see what it has become"
ALL = CARD_SETTINGS + RAID_SETTINGS
INTRO = L(
    novice="When a card in a server dies, putting in a new one is the easy part. The old card had settings that somebody chose years ago, and nobody remembers them. A small program on the server's "
           "mainboard does remember. Watch it turn a new card into the old one, and watch what gets lost on the way.",
    standard="The Lifecycle Controller keeps notes on the parts of a server and how they were set. After a swap it gives the new part the old settings at the next start. As Dell ships it, it also puts "
             "the old firmware on, even when the new part came with a newer one.",
    expert="Part Replacement: config and firmware of the old device re-applied at the next boot. Default is match firmware, so a newer spare gets downgraded.")


def replace(noted: float, arrives: float, firmware: str = "match", settings: str = "always", stock: bool = True) -> tuple[float, bool]:
    """The firmware the new part ends with, and whether the machine gave it the old settings."""
    if not stock:
        return arrives, False
    runs = {"off": arrives, "up": max(noted, arrives), "match": noted}[firmware]
    return runs, settings == "always" or (settings == "matching" and runs == noted)


def book(before: int, factory: int, hand: int):
    return ledger("Who set the 40 settings last", "", [("As somebody chose them", before), ("As they left the factory", factory), ("Waiting for a person", hand)], "Settings on the two parts", "illustrative")


def _step(label: str, when: str, prose: dict[str, str], *, card: tuple[int, int], raid: tuple[int, int, int], card_fw: float, box: str = "", box_tone: str = "off", copies: str = "", person: int = 0,
          state: str = "running", hold: int = 3) -> dict:
    """``card`` is settings as before and from the factory; ``raid`` adds those waiting for a person."""
    before, factory, hand = card[0] + raid[0], card[1] + raid[1], raid[2]
    ours = card_fw == CARD_NOTED
    looks = [
        look("noted-card", f"{CARD_SETTINGS} noted", tone="good", cells=[("good", CARD_SETTINGS)]),
        look("noted-card-version", f"{CARD_NOTED}", tone="good"),
        look("noted-raid", f"{RAID_SETTINGS} noted", tone="good", cells=[("good", RAID_SETTINGS)]),
        look("noted-raid-version", f"{RAID_NOTED}", tone="good"),
        look("card-settings", "as before" if not card[1] else "factory", tone="warn" if card[1] else "good", cells=[("good", card[0]), ("warn", card[1])]),
        look("card-version", f"back to {card_fw}" if copies == "card" else f"{card_fw}", tone="good" if ours and copies != "card" else "on"),
        look("raid-settings", f"{hand} left" if hand else "as before", tone="second" if hand else "good", cells=[("good", raid[0]), ("warn", raid[1]), ("second", hand)]),
        look("raid-version", f"{RAID_NOTED}", tone="good"),
        look("spare-box", box or "no spare yet", tone=box_tone),
        look("server", state, tone="good" if state == "running" else "off" if state == "switched off" else "on"),
        look("person", f"sets the last {person}" if person else f"{hand} to do" if hand else "nothing to do", tone="second" if person or hand else "off"),
        look("disks", "waiting" if hand else "in use" if state == "running" else "at rest", tone="second" if hand else "good" if state == "running" else "off",
             cells=[("second" if hand else "good" if state == "running" else "off", 8)]),
    ]
    lines = []
    if copies == "card":
        lines += [line("noted-card", "card-settings", f"{CARD_SETTINGS} settings", tone="on", weight=0.6), line("noted-card", "card-settings", f"version {CARD_NOTED}", tone="on", weight=0.3)]
    if copies == "raid":
        lines.append(line("noted-raid", "raid-settings", f"{RAID_SETTINGS - RAID_BY_HAND} settings", tone="on", weight=0.4))
    if person:
        lines.append(line("person", "raid", tone="second", weight=0.3))
    lit = ["index", "card", "raid", "noted-card", "noted-raid", "card-settings", "raid-settings", "card-version", "raid-version", "server", *(["spare-box"] if box_tone != "off" else []),
           *(["person", "disks"] if hand or person else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(before, factory, hand),
                readouts=[readout("firmware on the network card", f"{card_fw}"), readout("typed by a person", str(person))])


def simulate() -> list[IdeaState]:
    runs, copied = replace(CARD_NOTED, CARD_NEWER)
    assert copied
    done = RAID_SETTINGS - RAID_BY_HAND
    return number([
        step(L, SETUP, "A server with two cards", dict(
            novice="This is a server, a computer that works for many people, with its lid off. Two of its parts matter here. The network card joins it to the others. The RAID controller looks after its "
                   "eight disks. Each has a page of settings that somebody filled in when the server was new.",
            standard="An open server with a network card, a RAID controller and eight disks. The two cards were set up by hand three years ago: 24 settings on one, 16 on the other.",
            expert="PowerEdge with a NIC (24 attributes set) and a PERC (16), 8 drives."),
             when="three years ago", lit=["card", "card-settings", "raid", "raid-settings", "disks"],
             looks=[look("card-settings", "24 chosen", tone="good", cells=[("good", CARD_SETTINGS)]), look("raid-settings", "16 chosen", tone="good", cells=[("good", RAID_SETTINGS)]),
                    look("card-version", f"{CARD_NOTED}", tone="good"), look("raid-version", f"{RAID_NOTED}", tone="good"), look("disks", "in use", tone="good", cells=[("good", 8)]),
                    look("server", "running", tone="good")]),
        step(L, SETUP, "Someone takes notes", dict(
            novice="On the mainboard sits a small program called the Lifecycle Controller. At every start it goes round the server and writes down what is in it, how each part is set, and which "
                   "version of its built-in program, the firmware, each part runs.",
            standard="The Lifecycle Controller on the mainboard takes stock at every start. It notes each part, its settings and its firmware version. If the stock-taking is switched off, the notes get old.",
            expert="Lifecycle Controller, CSIOR enabled: inventory, attributes and firmware levels cached per device."),
             when="at every start", lit=["index", "noted-card", "noted-card-version", "noted-raid", "noted-raid-version", "server"],
             looks=[look("noted-card", "24 noted", tone="good", cells=[("good", CARD_SETTINGS)]), look("noted-raid", "16 noted", tone="good", cells=[("good", RAID_SETTINGS)]),
                    look("noted-card-version", f"{CARD_NOTED}", tone="good"), look("noted-raid-version", f"{RAID_NOTED}", tone="good"), look("server", "starting")],
             lines=[line("card-settings", "noted-card", tone="on"), line("raid-settings", "noted-raid", tone="on")]),
        _step("Everything as it was set", "a quiet Monday", dict(
            novice="The server runs. All 40 settings are as somebody chose them, and the notes on the left say the same as the cards on the right. Nobody in the building could recite them.",
            standard="The server runs with all 40 settings as they were chosen, and the notes match the parts.", expert="Steady state: 40 of 40 as configured, inventory current."),
              card=(CARD_SETTINGS, 0), raid=(RAID_SETTINGS, 0, 0), card_fw=CARD_NOTED),
        _step("The network card dies, a new one goes in", "Tuesday, 15:00", dict(
            novice="The network card has died. A technician switches the server off and puts in a new one from its box. It is the same model, but it is set as it left the factory, drawn in orange. It "
                   "also has a newer version of its firmware, 3.4, perhaps with a mistake put right.",
            standard="The new card is the same model with factory settings, so 24 settings are gone from the server. It came with firmware 3.4, and the dead one ran 3.1.",
            expert="NIC swapped. 24 attributes at factory default, firmware 3.4 against 3.1 noted."),
              card=(0, CARD_SETTINGS), raid=(RAID_SETTINGS, 0, 0), card_fw=CARD_NEWER, box=f"came with {CARD_NEWER}", box_tone="on", state="switched off", hold=4),
        _step("One restart, and the new card is the old one", "Tuesday, 15:20", dict(
            novice="The server is switched on. The Lifecycle Controller goes round, sees another card in the slot and looks up its notes. It copies all 24 settings to the new card. It also puts the old "
                   "firmware on, 3.1. Nobody typed anything, and the card behaves like the one that died. The newer version from the box is gone. Nobody was asked, and no lamp shows it.",
            standard="At the start the Lifecycle Controller finds the new card and gives it all 24 settings from its notes, with nobody at the keyboard. By default it also puts back firmware 3.1, "
                     "because the server is known to run with it. The newer 3.4 is gone, and only the server's log tells of it.",
            expert="CSIOR detects the swap: 24 attributes applied, firmware 3.4 downgraded to 3.1 (default: match). Logged, not prompted."),
              card=(CARD_SETTINGS, 0), raid=(RAID_SETTINGS, 0, 0), card_fw=runs, box=f"{CARD_NEWER} is gone", box_tone="on", copies="card", state="starting", hold=5),
        _step("The RAID controller is replaced", "months later", dict(
            novice="Now the RAID controller is replaced, the card that looks after the disks. After the restart twelve of its settings are back. Four are left alone, drawn in blue: they decide how the disks "
                   "belong together, and a wrong guess there could cost the data. The machine leaves those to a person.",
            standard="The RAID controller is swapped and the server restarted. Twelve settings return by themselves. Four don't: resetting the controller, making its volumes again, its key and its mode. All four "
                     "touch the data, so they wait for a person.",
            expert="PERC swapped: 12 attributes restored. Reset config, VD recreation, key and mode are out of scope."),
              card=(CARD_SETTINGS, 0), raid=(done, 0, RAID_BY_HAND), card_fw=runs, box="thrown away", copies="raid", state="starting"),
        _step("A person does the last four", "an hour later", dict(
            novice="Somebody who knows how these disks were arranged puts the last four right. All 40 are as before. So write those four down while the server is well, because the machine won't do them for "
                   "you.",
            standard="Somebody who knows the disks sets the last four, and all 40 are as before. The machine did 36 of them over the two repairs. These four belong on paper before the controller fails.",
            expert="4 RAID items done manually. 40 of 40. Document VD layout, key and mode in advance."),
              card=(CARD_SETTINGS, 0), raid=(RAID_SETTINGS, 0, 0), card_fw=runs, box="thrown away", person=RAID_BY_HAND),
    ])


def _answer(firmware: str, settings: str, swap: tuple[str, float, bool]):
    part, arrives, stock = swap
    noted = CARD_NOTED if part == "card" else RAID_NOTED
    runs, copied = replace(noted, arrives, firmware, settings, stock)
    if part == "card":
        made = book(ALL, 0, 0) if copied else book(RAID_SETTINGS, CARD_SETTINGS, 0)
        name, count = "network card", CARD_SETTINGS
    else:
        by_machine = RAID_SETTINGS - RAID_BY_HAND
        made = book(CARD_SETTINGS + by_machine, 0, RAID_BY_HAND) if copied else book(CARD_SETTINGS, by_machine, RAID_BY_HAND)
        name, count = "controller", by_machine
    if not stock:
        return made, f"Nothing happens until somebody presses F10. The {name} keeps {arrives} and its {count} factory settings.", "warn"
    if runs == arrives:
        fw = f"keeps the {arrives} it came with"
    elif runs < arrives:
        fw = f"goes back from {arrives} to {runs}"
    else:
        fw = f"goes up from {arrives} to {runs}"
    got = f"gets its {count} old settings" if copied else f"stays with {count} factory settings"
    hand = f" {RAID_BY_HAND} more wait for a person." if part == "raid" else ""
    return made, f"The {name} {fw} and {got}.{hand}", "good" if copied and runs >= arrives else "on" if copied else "warn"


WHAT_IF = what_if(
    "Set it before the card breaks",
    L(novice="Choose the two options in the Lifecycle Controller, and which part comes out of the box. Find the pair of options that brings the settings back and keeps newer firmware.",
      standard="Choose both options and the spare part. \"Only upwards\" with \"always\" keeps a newer version and still restores the settings.",
      expert="Firmware and configuration policy against the spare's level. Upgrade-only plus apply-always avoids the downgrade."),
    [("firmware", "Firmware of the old part", [("leave it off", "off"), ("only upwards", "up"), ("the same as before (as shipped)", "match")], 2),
     ("settings", "Settings of the old part", [("leave them off", "off"), ("only if the firmware matches", "matching"), ("always (as shipped)", "always")], 2),
     ("swap", "What is replaced", [(f"a network card, newer: {CARD_NEWER}", ("card", CARD_NEWER, True)), (f"a network card, older: {CARD_OLDER}", ("card", CARD_OLDER, True)),
                                   (f"a RAID controller, newer: {RAID_NEWER}", ("raid", RAID_NEWER, True)),
                                   ("a newer network card, no stock-taking", ("card", CARD_NEWER, False))], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Changing right now",
    second="Waiting for a person",
    good="As somebody chose it",
    warn="As it left the factory",
    ledger={"As somebody chose them": "good", "As they left the factory": "warn", "Waiting for a person": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
