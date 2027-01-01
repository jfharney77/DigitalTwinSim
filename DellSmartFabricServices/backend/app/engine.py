"""The 500 settings of a rack: made by the switches, typed by a person, or not possible.

One square on the map stands for five settings. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ODD, SELF_PERCENT, SERVERS, SETTINGS
from .leveling import L

ACT_PHASE = "fabric"
ACT_TITLE = "Five hundred settings, and who makes them"
SQUARE = 5     #: settings to a square
INTRO = L(
    novice="Network switches are the boxes that computers are plugged into. Before they work together, somebody has to make hundreds of small settings, and one mistake is enough to cut off a server. These switches can do "
           "it by themselves. Watch what a person still types, and what happens on the day when something is needed that nobody at Dell has thought of.",
    standard="With SmartFabric Services, two Dell switches find each other and the servers on their ports, and make over 99% of a rack's settings themselves. In return most commands no longer work. The twin counts 500 "
             "settings through both sides of that.",
    expert="SFS on OS10: over 99% automated, CLI restricted. 500 settings, by who makes them, including the exit.")


def settings(mode: str, odd: int = 0, own_switch: bool = False, total: int = SETTINGS) -> tuple[int, int, int]:
    """Settings made by the switches, typed by a person, and wanted but not possible."""
    if mode == "ordinary":
        return 0, total, 0
    alone = total * SELF_PERCENT // 100
    odd = min(odd, alone)
    return alone - odd, total - alone + (odd if own_switch else 0), 0 if own_switch else odd


def book(alone: int, typed: int, stuck: int):
    return ledger("The settings of the rack", "settings",
                  [("Made by the switches", alone), ("Typed by a person", typed), ("Wanted, but not possible", stuck)], "Settings the rack needs", "illustrative")


def _act(label: str, when: str, mode: str, prose: dict[str, str], *, today: int, odd: int = 0, own: bool = False, device: bool = False, new_server: bool = False, pulled: bool = False, hold: int = 3) -> dict:
    alone, typed, stuck = settings(mode, odd, own)
    fabric = mode == "fabric"
    s = SQUARE
    looks = [
        look("settings", f"{stuck} not possible" if stuck else f"{alone} made by the switches" if fabric else f"{typed} typed by hand", tone="warn" if stuck or pulled else "on" if fabric else "second",
             cells=[("on", alone // s), ("second", typed // s), ("warn", stuck // s)]),
        look("person", f"{today} typed today", tone="second" if today else "good"),
        look("mode", "automatic" if fabric else "by hand", tone="on" if fabric else "second"),
        look("commands", "a short list" if fabric else "all of them", tone="off" if fabric else "second"),
        look("switch-1", "finds the other" if fabric else "does as told", tone="on" if fabric else "second"),
        look("switch-2", "finds the other" if fabric else "does as told", tone="on" if fabric else "second"),
        look("servers", "one is new" if new_server else "all work", tone="good", cells=[("on", 1), ("good", SERVERS - 1)] if new_server else [("good", SERVERS)]),
    ]
    lit = ["settings", "person", "mode", "switch-1", "switch-2", "servers"]
    lines = [line("switch-1", "servers", tone="good", weight=0.2), line("switch-2", "servers", tone="good", weight=0.2)]
    if fabric:
        lines += [line("switch-1", "settings", tone="on", weight=0.5), line("switch-2", "settings", tone="on", weight=0.5), line("switch-1", "switch-2", tone="on", weight=0.2)]
    if today:
        lines.append(line("person", "settings", tone="second", weight=0.8 if today == SETTINGS else 0.1))
    if pulled:
        lit.append("lever")
        looks.append(look("lever", "pulled", tone="warn"))
    if device:
        lit += ["old-device", "commands"]
        looks.append(look("old-device", "doesn't work" if stuck else "works", tone="warn" if stuck else "good"))
        if own:
            lit.append("own-switch")
            looks.append(look("own-switch", f"{odd} settings", tone="second"))
            lines += [line("old-device", "own-switch", tone="good", weight=0.2), line("own-switch", "switch-2", tone="good", weight=0.2)]
        else:
            looks.append(look("own-switch", "not there", tone="off"))
            lines.append(line("old-device", "switch-2", tone="warn" if stuck else "good", weight=0.2, moving=not stuck))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(alone, typed, stuck),
                readouts=[readout("typed today", str(today)), readout("made by the switches", f"{alone} of {SETTINGS}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Two switches and eight servers", dict(
            novice="This is one rack. It has eight servers, and every one of them has a cable to each of the two switches above. A switch passes data between computers. There are two, so that one may fail.",
            standard="One rack with eight VxRail servers. Each has a cable to both switches, so that either switch can fail.",
            expert="One rack, 8 VxRail nodes, dual-homed to a leaf pair."),
             when="Monday morning", lit=["switch-1", "switch-2", "servers"], looks=[look("servers", "plugged in", tone="second", cells=[("second", SERVERS)])],
             lines=[line("switch-1", "servers", tone="second", weight=0.2), line("switch-2", "servers", tone="second", weight=0.2)]),
        step(L, SETUP, "What has to be set", dict(
            novice="A switch doesn't know which server hangs on which socket, which of them may talk to each other, or that it has a partner. All that has to be set. In this example the rack needs 500 settings. One square "
                   "on the map stands for five of them, and none has been made yet.",
            standard="Ports, networks, the pairing of the two switches: this example counts 500 settings for the rack, five to a square. None has been made.",
            expert="VLANs, port channels, the VLT pair, uplinks: 500 settings assumed, 5 per cell."),
             when="Monday morning", lit=["settings", "person", "mode"], looks=[look("settings", "500 to make", tone="off", cells=[("off", SETTINGS // SQUARE)])]),
        _act("Set up by hand", "Monday, all day", "ordinary", dict(
            novice="First the ordinary way. A person sits at a keyboard and types all 500 settings, in blue. It takes a day. Every command is allowed, and so is every mistake.",
            standard="In ordinary mode a person types all 500 settings. Every command is available, and nothing catches a wrong one.",
            expert="Full Switch mode: 500 typed, full CLI."), today=SETTINGS),
        _act("The same rack sets itself up", "or on Monday, 09:00", "fabric", dict(
            novice="Now the other way. Somebody types one command on each switch, and the switches restart. They find each other, notice which server hangs on which socket and make the settings themselves, in yellow. Of 500, "
                   "495 are done without anybody. Five are left to type, the single blue square.",
            standard="One command on each switch turns on SmartFabric mode, and both restart. They find each other and the servers, and make 495 of the 500 settings. The other five are typed by a person.",
            expert="SFS enabled, one command per switch plus reload: 495 automated, 5 typed."), today=ODD),
        _act("A server is replaced, and nobody types", "in March", "fabric", dict(
            novice="In March one server breaks. A new one is put in its place and plugged in. The switches notice that it is there, see what kind it is, and set its sockets the way the old one had them. Nobody has touched a "
                   "keyboard today.",
            standard="A failed server is swapped for a new VxRail machine. The switches recognise it when it is plugged in and set its ports. Typed today: nothing.",
            expert="Node replacement: discovered over LLDP and onboarded automatically. Zero keystrokes."), today=0, new_server=True, hold=5),
        _act("An old device wants something else", "in May", "fabric", dict(
            novice="In May an old telephone system has to be connected. It needs five settings that are different from what the switches chose. A person would like to type them, but in this mode most commands are switched off. "
                   "The few that work are for names, clocks and passwords. So five settings, the orange square, can't be made at all.",
            standard="A telephone system from 2009 needs five settings of its own. In SmartFabric mode only a short list of commands works, and in this example the five are neither on it nor on the switches' web page. They "
                     "can't be made.",
            expert="Legacy device, 5 settings outside the SFS model: no CLI, no UI. Stuck."), today=0, odd=ODD, device=True, hold=4),
        _act("Back to ordinary mode", "in May, the hard way", "ordinary", dict(
            novice="There is a way out, drawn as a lever. One command on each switch brings all commands back. It also deletes every setting the switches have made. The rack is as empty as on the first day, and for the sake "
                   "of five settings all 500 are typed again.",
            standard="Leaving SmartFabric mode takes one command on each switch. It deletes the configuration and restarts the switch. All commands are back, the old device works, and all 500 settings have been typed by hand.",
            expert="no smartfabric l3fabric: configuration deleted, reload, full CLI. 500 typed for the sake of 5."), today=SETTINGS, device=True, pulled=True, hold=4),
        _act("A small switch of its own", "in May, the easy way", "fabric", dict(
            novice="Here is the cheaper way out. The mode stays on, and the old device gets a small, simple switch to itself. On that one every command works, and the five settings are typed there. The rest of the rack notices "
                   "nothing. It is one more box to buy and look after.",
            standard="The rack stays as it is, and the old device goes behind a small ordinary switch, where its five settings are typed. In all, 490 are made by the switches and ten by hand. The price is one more switch.",
            expert="Keep SFS, park the legacy device behind a small switch in ordinary mode: 5 more typed, one more box."), today=ODD, odd=ODD, own=True, device=True),
    ])


def _answer(way: str, odd: int, racks: int):
    total = SETTINGS * racks
    parts = settings("ordinary" if way == "ordinary" else "fabric", odd, way == "own", total)
    alone, typed, stuck = parts
    if way == "ordinary":
        said, tone = f"A person types all {typed:,} settings, and every wish can be met.", "second"
    elif stuck:
        said, tone = f"The switches make {alone:,} settings and a person types {typed}. The {stuck} odd ones can't be made while the mode is on.", "warn"
    elif odd:
        said, tone = f"The switches make {alone:,} settings and a person types {typed}, {odd} of them on the small switch. Nothing is left out.", "good"
    else:
        said, tone = f"The switches make {alone:,} settings and a person types {typed}. Nothing is left out.", "good"
    return book(*parts), said, tone


WHAT_IF = what_if(
    "Your racks, your odd devices",
    L(novice="Choose who makes the settings, how many of your settings are unusual, and how many racks you have. Find out how many unusual settings it takes before you would rather have the keyboard back.",
      standard="Choose the mode, the number of settings Dell hasn't foreseen, and the racks. With no odd settings the mode wins at once. With many, a small switch beside it still leaves far less to type.",
      expert="Mode, unsupported settings, racks up to the fabric limit of 8."),
    [("way", "Who makes the settings", [("a person", "ordinary"), ("the switches", "fabric"), ("the switches, and a small one for the odd devices", "own")], 1),
     ("odd", "Settings nobody has foreseen", [(str(n), n) for n in (0, 5, 20, 50, 200)], 1),
     ("racks", "Racks", [(str(n), n) for n in (1, 2, 4, 8)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Made by the switches, or something new",
    second="Typed by a person, or done by hand",
    good="Works, or nothing left to type",
    warn="Not possible, or a costly way out",
    off="Not made yet, not there, or cut short",
    ledger={"Made by the switches": "on", "Typed by a person": "second", "Wanted, but not possible": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert settings("fabric") == (495, 5, 0)
