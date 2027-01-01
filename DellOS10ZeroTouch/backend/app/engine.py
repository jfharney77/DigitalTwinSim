"""Forty switches that ask the network what to do: set up as planned, still asking, or not as planned.

A switch does what the answer it accepts says. It is right only if the answer
came from the company's own server, named a script, and the file was right.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import GIVE_UP_MINUTES, MINUTES_BY_HAND, PREPARE_MINUTES, SWITCHES
from .leveling import L

ACT_PHASE = "ask"
ACT_TITLE = "Plug them in and let them ask"
INTRO = L(
    novice="A network switch is a box that computers are plugged into so that they can talk to each other. A new one knows nothing and has to be given its settings. Usually "
           "somebody walks up to it with a laptop and a cable and types. This page shows forty switches that ask for their settings themselves, and what they do when the "
           "answer is wrong or comes from a stranger.",
    standard="A new switch with Dell's OS10 asks the network for a script when it starts for the first time, and sets itself up from it. Forty can do that at once with nobody there. "
             "They do whatever the answer says, also when it holds a wrong digit or comes from somebody else.",
    expert="OS10 ZTD: DHCP option 240 to provisioning script. Scales to n switches, and so does every error in it. No server authentication documented.")


def outcome(n: int, named: bool, right: bool, strangers: int = 0) -> tuple[int, int]:
    """Switches set up as planned and not as planned, once the asking is over."""
    planned = n - strangers if named and right else 0
    return planned, n - planned


def hours(minutes: int) -> str:
    whole, rest = divmod(minutes, 60)
    parts = ([f"{whole} hour{'' if whole == 1 else 's'}"] if whole else []) + ([f"{rest} minutes"] if rest else [])
    return " and ".join(parts)


def every(n: int) -> str:
    return "Both" if n == 2 else f"All {n}"


def book(planned: int, asking: int, wrong: int):
    return ledger("How the switches stand", "switches",
                  [("Set up as planned", planned), ("Still asking", asking), ("Not as planned", wrong)], "All the new switches", "arithmetic")


def _step(label: str, when: str, rows: tuple[int, int, int], prose: dict[str, str], *, lit: list[str], cells: list, text: str, tone: str, looks: list, lines: list,
          hold: int = 3) -> dict:
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, hold=hold, lines=lines, book=book(*rows),
                looks=[look("switches", text, tone=tone, cells=cells), look("person", "nobody there", tone="off"), *looks],
                readouts=[readout("typed at a switch", "nothing"), readout("typing it all would take", hours(SWITCHES * MINUTES_BY_HAND))])


def simulate() -> list[IdeaState]:
    asks = [line("switches", "network", weight=0.7), line("network", "address-server", weight=0.5)]
    answers = [line("address-server", "network", tone="second", weight=0.5), line("file-server", "network", tone="second", weight=0.5),
               line("network", "switches", tone="good", weight=0.7)]
    planned, wrong = outcome(SWITCHES, True, True)
    p1, w1 = outcome(SWITCHES, True, True, strangers=1)
    return number([
        step(L, SETUP, "Forty switches that know nothing", dict(
            novice="Forty new switches have been screwed into their racks. Each square is one. They have power and cables, and that is all. None knows its name, its address or what its "
                   "sockets are for. By hand it takes a person with a laptop and a cable a quarter of an hour for each, ten hours in all.",
            standard="Forty new switches, one to a square, with power and cables and no settings. Typing them in takes somebody with a cable 15 minutes a switch, 10 hours in all.",
            expert="40 unconfigured OS10 switches. Console work: 40 × 15 min = 10 h."),
             when="Monday, 08:00", lit=["switches", "person"],
             looks=[look("switches", "40 new", tone="second", cells=[("second", SWITCHES)]), look("person", "10 hours", tone="second")]),
        step(L, SETUP, "The answer is written beforehand", dict(
            novice="Instead of going round, the network's keeper writes one sheet of instructions and puts it on a server, together with the settings. A second server, which hands out "
                   "addresses to everything that is plugged in, gets one extra line. It says where the sheet is.",
            standard="Two servers are prepared. One holds a script and the files it names: a system, the settings and a last program. The other hands out addresses, and it gets one extra "
                     "line, option 240, which says where the script is.",
            expert="HTTP server with provisioning script, image, CLI batch file, post-script. DHCP option 240 points to the script."),
             when="Monday, 10:00", lit=["address-server", "file-server"],
             looks=[look("switches", "40 new", tone="second", cells=[("second", SWITCHES)]), look("address-server", "option 240 added"),
                    look("system-file", "ready"), look("settings-file", "ready"), look("last-program", "ready")]),
        _step("All plugged in, all asking", "Monday, 10:05", (0, SWITCHES, 0), dict(
            novice="All forty are switched on. Each calls into the network through every one of its sockets: who am I, and what shall I do? Nobody has told them to. A new switch does this "
                   "by itself the first time it starts.",
            standard="All forty start for the first time and ask on all their ports for an address and a script. That is built in and on from the factory. Nobody can type settings while "
                     "it runs.",
            expert="First boot, ZTD active, DHCP client on every port, CLI locked."),
              lit=["switches", "network", "address-server"], cells=[("on", SWITCHES)], text="40 asking", tone="on",
              looks=[look("network", "", tone="on"), look("address-server", "is asked"), look("five-minutes", "just begun", fill=0.05)], lines=asks),
        _step("If the extra line is missing", "Monday, 10:10, without option 240", (0, 0, SWITCHES), dict(
            novice="Suppose the keeper had forgotten that one extra line. The switches get an address and no word about a sheet of instructions. They wait five minutes, give up, and stand "
                   "there as empty as before. Then somebody does have to go round with the cable, for ten hours.",
            standard="Suppose option 240 had been forgotten. The switches get an address and no script. After five minutes all forty give up and wait for a person with a cable, which is "
                     "10 hours of work after all.",
            expert="No option 240: ZTD exits after 5 min on all 40. Back to the console."),
              lit=["address-server", "five-minutes", "switches"], cells=[("warn", SWITCHES)], text="40 gave up", tone="warn",
              looks=[look("address-server", "no option 240", tone="warn"), look("five-minutes", "over", tone="warn", fill=1), look("system-file", "not asked", tone="off"),
                     look("settings-file", "not asked", tone="off"), look("last-program", "not asked", tone="off")],
              lines=[line("address-server", "network", tone="second", weight=0.3), line("network", "switches", tone="second", weight=0.3)]),
        _step("With the line there, nobody was needed", "Monday, 10:30, with option 240", (planned, 0, wrong), dict(
            novice="With the line in its place each switch is told where the sheet is. It fetches it, loads its settings, starts once more and is ready. All forty do so at the same time. "
                   "Nobody has stood in front of any of them, and all are set up alike.",
            standard="Each switch gets the address of the script, fetches the files it names, restarts once and is ready. All forty do it side by side. No one has typed anything at any of them.",
            expert="Option 240, script, files, one reboot. 40 of 40 done in parallel, zero console sessions."),
              lit=["switches", "network", "address-server", "file-server"], cells=[("good", SWITCHES)], text="40 as planned", tone="good", hold=5,
              looks=[look("network", "", tone="second"), look("address-server", "option 240", tone="second"), look("five-minutes", "in time", tone="good", fill=0.4),
                     look("system-file", "right", tone="good"), look("settings-file", "right", tone="good"), look("last-program", "right", tone="good")], lines=answers),
        _step("One wrong digit, forty times", "four months later", (0, 0, SWITCHES), dict(
            novice="The settings are to change. The keeper edits the one file and types a wrong digit, then gives all forty the order to throw their old settings away and ask again. They do. "
                   "By hand the slip would have been in one switch. Now it is in forty, and nobody was standing there to notice.",
            standard="The file is changed, with one wrong digit in it, and all forty are ordered to delete their settings and ask again. All forty come back with the same mistake. Typed at a "
                     "switch it would have been in one.",
            expert="Bad batch file plus reload ztd fleet-wide: 40 of 40 misconfigured identically."),
              lit=["settings-file", "file-server", "switches"], cells=[("warn", SWITCHES)], text="40 wrong", tone="warn", hold=4,
              looks=[look("network", "", tone="second"), look("address-server", "option 240", tone="second"), look("five-minutes", "in time", tone="good", fill=0.4),
                     look("system-file", "right", tone="good"), look("settings-file", "1 wrong digit", tone="warn"), look("last-program", "right", tone="good")],
              lines=[line("address-server", "network", tone="second", weight=0.5), line("file-server", "network", tone="warn", weight=0.5),
                     line("network", "switches", tone="warn", weight=0.7)]),
        _step("A stranger answers one of them", "the next evening", (p1, 0, w1), dict(
            novice="The digit is put right and everybody asks once more. But somebody has plugged a laptop into the network, and the laptop answers questions too. For one switch its answer "
                   "comes first. That switch now does what the laptop told it. A new switch has no way of knowing whom it is talking to.",
            standard="The file is right again and all ask once more. This time a laptop on the same network also gives answers, and one switch takes them. Dell's pages, as far as they were "
                     "read, name no check of who is answering. American government rules therefore want the feature off once a network is in use.",
            expert="Rogue DHCP wins the race for one switch. No documented server or script authentication; STIG V-269885 wants ZTD disabled in operation."),
              lit=["laptop", "network", "switches"], cells=[("good", SWITCHES - 1), ("warn", 1)], text="1 obeys a stranger", tone="warn", hold=4,
              looks=[look("network", "", tone="second"), look("address-server", "option 240", tone="second"), look("five-minutes", "in time", tone="good", fill=0.4),
                     look("system-file", "right", tone="good"), look("settings-file", "right", tone="good"), look("last-program", "right", tone="good"),
                     look("laptop", "answers too", tone="warn")],
              lines=[line("address-server", "network", tone="second", weight=0.5), line("file-server", "network", tone="second", weight=0.5),
                     line("laptop", "network", tone="warn", weight=0.3), line("network", "switches", tone="good", weight=0.7)]),
    ])


_SELF, _FORGOT, _HAND = "self", "forgot", "hand"
_NOTHING, _DIGIT, _STRANGER = "nothing", "digit", "stranger"


def _answer(way: str, slip: str, n: int):
    by_hand = n * MINUTES_BY_HAND
    if way == _HAND:
        bad = 1 if slip == _DIGIT else 0
        rows = (n - bad, 0, bad)
        said = f"It takes {hours(by_hand)} with a cable. "
        said += {"nothing": f"{every(n)} are right.", "digit": "The wrong digit is in 1 switch, the one it was typed into.",
                 "stranger": "The laptop's answer changes nothing, because no switch is asking."}[slip]
        return book(*rows), said, "warn" if bad else "good" if by_hand <= PREPARE_MINUTES else "second"
    if way == _FORGOT:
        told = 1 if slip == _STRANGER else 0
        said = f"No switch is set up as planned, and {hours(PREPARE_MINUTES)} of preparation are followed by {hours(by_hand)} with a cable."
        if told:
            said = f"1 switch does what the laptop says. The other {n - 1} give up after {GIVE_UP_MINUTES} minutes." if n > 2 else f"1 switch does what the laptop says. The other gives up after {GIVE_UP_MINUTES} minutes."
        return book(0, 0, n), said, "warn"
    planned, wrong = outcome(n, True, slip != _DIGIT, 1 if slip == _STRANGER else 0)
    if slip == _DIGIT:
        return book(planned, 0, wrong), f"{every(n)} switches have the same wrong digit, because they all read the same file.", "warn"
    if slip == _STRANGER:
        return book(planned, 0, wrong), f"{planned} of {n} are as planned, and 1 does what the laptop told it.", "warn"
    saved = by_hand - PREPARE_MINUTES
    if saved > 0:
        said = f"{every(n)} are right after {hours(PREPARE_MINUTES)} of preparation. By hand it would have taken {hours(by_hand)}."
    elif saved == 0:
        said = f"{every(n)} are right, and the preparation took just as long as typing would have, {hours(by_hand)}."
    else:
        said = f"{every(n)} are right, but the preparation took {hours(PREPARE_MINUTES)} and typing would have taken only {hours(by_hand)}."
    return book(planned, 0, wrong), said, "good" if saved > 0 else "second"


WHAT_IF = what_if(
    "Ask, or walk round with a cable?",
    L(novice="Choose how the switches get their settings, what goes wrong, and how many there are. Look for the number at which preparing the servers takes as long as typing.",
      standard="Choose the way, the slip and the number of switches. Preparing the servers takes 2 hours in this story and typing 15 minutes a switch, so they are equal at 8.",
      expert="ZTD against console, by failure mode and fleet size. Break-even at 8 with 2 h of prep."),
    [("way", "How they are set up", [("they ask, and the line is there", _SELF), ("they ask, and the line is missing", _FORGOT), ("by hand with a cable", _HAND)], 0),
     ("slip", "What goes wrong", [("nothing", _NOTHING), ("one wrong digit", _DIGIT), ("a laptop answers one switch", _STRANGER)], 0),
     ("count", "Switches", [(str(n), n) for n in (2, 4, 8, 20, SWITCHES, 100)], 4)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Asking, or ready to be asked",
    second="Before the start, and answers on their way",
    good="Set up as planned, or a right answer",
    warn="Not as planned, or the cause of it",
    off="Nobody there, or not asked",
    ledger={"Set up as planned": "good", "Still asking": "on", "Not as planned": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
