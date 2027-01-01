"""Sixteen servers, one screen: who is being watched, from where, and who isn't.

The ledger splits the servers into those on the screen at the rack, those watched over
the network and those that nobody watches. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FAR_PICKS, FAR_PLACES, MINUTES_EACH, RACK_PLACES, SERVERS, SILENT
from .leveling import L

ACT_PHASE = "look"
ACT_TITLE = "Look at one server, and count the others"
INTRO = L(
    novice="Servers are computers without a screen. Most days nobody misses one. When a server hangs and doesn't answer, somebody has to go and look. For that there is a drawer in the "
           "rack: pull it out and there is a screen and a keyboard, for sixteen servers. One at a time.",
    standard="The FPM185 is a screen, a keyboard and a touchpad in a drawer one rack unit high. With a switch behind it, it serves sixteen servers without a network, and it shows "
             "one of them at a time.",
    expert="1U KMM console plus 16-port KVM: one local session, two over IP, no dependence on the LAN.")


def watch(servers: int, at_rack: int, far_people: int, far_places: int, network: bool) -> tuple[int, int, int]:
    """Servers on the screen at the rack, servers watched from afar, servers watched by nobody."""
    rack = min(at_rack, RACK_PLACES, servers)
    far = min(far_people, far_places, servers - rack) if network else 0
    return rack, far, servers - rack - far


def waiting(far_people: int, far: int) -> int:
    return far_people - far


def book(servers: int, seen: tuple[int, int, int]):
    return ledger("Who is watching the servers", "servers",
                  [("On the screen at the rack", seen[0]), ("Watched from afar", seen[1]), ("Watched by nobody", seen[2])],
                  "Servers in the rack", "arithmetic")


def _cells(rack: int, far: int) -> list[tuple[str, int]]:
    tones = {SILENT: "on"} if rack else {}
    tones.update({n: "second" for n in FAR_PICKS[:far]})
    return [(tones.get(n, "off"), 1) for n in range(1, SERVERS + 1)]


def _step(label: str, when: str, at_rack: int, people: int, network: bool, prose: dict[str, str], hold: int = 3) -> dict:
    seen = watch(SERVERS, at_rack, people, FAR_PLACES, network)
    rack, far, nobody = seen
    wait = waiting(people, far)
    folk = []
    for i in range(3):
        if i >= people:
            folk.append(look(f"colleague-{i + 1}", "busy", tone="off"))
        elif i < far:
            folk.append(look(f"colleague-{i + 1}", f"server {FAR_PICKS[i]}", tone="second"))
        else:
            folk.append(look(f"colleague-{i + 1}", "no picture" if not network else "no place", tone="warn"))
    lines = []
    if rack:
        lines += [line("servers", "switch", tone="on", weight=0.5), line("rack-place", "drawer", tone="on", weight=0.5)]
    if far:
        lines += [line("servers", "switch", tone="second", weight=0.25 * far), line("far-places", "network", tone="second", weight=0.25 * far),
                  *(line("network", f"colleague-{i + 1}", tone="second", weight=0.25) for i in range(far))]
    if network and wait:
        lines += [line("network", f"colleague-{i + 1}", tone="warn", weight=0.25, moving=False) for i in range(far, people)]
    return step(
        L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(SERVERS, seen),
        lit=["servers", *(["switch", "rack-place", "drawer", "screen", "keys"] if rack else []), *(["far-places", "network"] if people else []),
             *(f"colleague-{i + 1}" for i in range(people))],
        looks=[look("servers", f"{nobody} unseen", tone="on" if rack else "off", cells=_cells(rack, far)),
               look("screen", f"server {SILENT}" if rack else "shut", tone="on" if rack else "off"),
               look("keys", "in use" if rack else "folded away", tone="on" if rack else "off"),
               look("rack-place", "taken" if rack else "free", tone="on" if rack else "off"),
               look("far-places", f"{far} of {FAR_PLACES}", tone="second" if far else "off", cells=[("second", far), ("off", FAR_PLACES - far)]),
               look("network", "works" if network else "down", tone="warn" if not network else "second" if people else "off"), *folk],
        lines=lines,
        readouts=[readout("servers nobody watches", f"{nobody} of {SERVERS}"), readout("people waiting", str(wait))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Sixteen computers and no screen", dict(
            novice="On the left is a rack, a metal cupboard for computers, with sixteen servers one above the other. A server does work for people elsewhere, so it has no screen and no "
                   "keyboard. A screen for each would fill a second rack.",
            standard="Sixteen flat servers in a rack, each one unit high, none with a screen. A console for each would take sixteen more units.",
            expert="16 x 1U, headless. A console apiece would need another 16U."),
             when="an ordinary week", lit=["servers"], looks=[look("servers", "no screens", tone="good", cells=[("good", SERVERS)])]),
        step(L, SETUP, "One drawer for all of them", dict(
            novice="So there is a drawer, no higher than one server. Pull it out, fold up the lid, and there is a screen of 18.5 inches with a keyboard. Behind it sits a switch, a box with "
                   "a cable from every server. It joins the drawer to whichever server is chosen.",
            standard="The console is a drawer one unit high with an 18.5-inch screen, a keyboard and a touchpad. A switch in the same unit behind it has a cable from each server "
                     "and connects the drawer to one of them.",
            expert="FPM185 with the KVM mounted behind it in the same U. Adapter and cable per server."),
             when="an ordinary week", lit=["drawer", "screen", "keys", "switch"], looks=[look("screen", "18.5 inches")],
             lines=[line("servers", "switch", tone="on", weight=0.3, moving=False), line("rack-place", "drawer", tone="on", weight=0.3, moving=False)]),
        _step("All is well, and the drawer is shut", "Tuesday, 14:00", 0, 0, True, dict(
            novice="Everything works. The drawer is pushed in and nobody looks at any server. Sixteen of sixteen are unseen, and that is quite normal. Then one of them stops "
                   "answering.",
            standard="All servers run and the drawer is shut. Nobody watches any of the 16, and nobody needs to. Then server 7 stops answering.",
            expert="Steady state: no sessions, 16 unwatched. Server 7 drops off.")),
        _step("One server on the screen, fifteen unseen", "Tuesday, 14:10", 1, 0, True, dict(
            novice="Someone goes to the rack, pulls out the drawer and presses the key for server 7. Its last message is on the screen, in yellow. The other fifteen may be saying something "
                   "too. Nobody reads it. The drawer is joined to sixteen servers and shows one.",
            standard="Someone pulls out the drawer and picks server 7. Its messages are on the screen. Whatever the other 15 are saying at this moment, nobody reads it: it is one screen, "
                     "sixteen times in turn.",
            expert="Local session on server 7; 15 unwatched. A KVM multiplexes, it doesn't aggregate."), hold=5),
        _step("Two colleagues look from their desks", "Tuesday, 14:20", 1, 2, True, dict(
            novice="This switch also has two places for people far away. Two colleagues use the network to look at servers 3 and 12, in blue. Three servers are being watched now, and thirteen "
                   "are not.",
            standard="The switch also lets two people in over the network. They pick servers 3 and 12, in blue. That makes three watched and 13 not.",
            expert="Two IP sessions, servers 3 and 12. Three of 16 watched.")),
        _step("A third colleague finds no place", "Tuesday, 14:25", 1, 3, True, dict(
            novice="A third colleague tries as well. Both places are taken, so there is no picture. They can wait, or ask one of the others to leave. More people don't help, because it is the "
                   "places that count.",
            standard="A third colleague wants in, and both places over the network are taken. Someone has to leave first. The number of places is the limit, not the number of servers.",
            expert="Third IP user blocked: two concurrent digital sessions.")),
        _step("The network fails, and the drawer doesn't", "Tuesday, 15:00", 1, 3, False, dict(
            novice="Now the network itself breaks. All three colleagues are left without a picture. The person at the rack notices nothing: the drawer is joined to the servers by "
                   "plain cables. It is the slowest way to look, because one has to walk there. Today it is the only one.",
            standard="The network goes down, and the colleagues lose their pictures. The drawer keeps its own, because it only needs power, the switch and a cable. That is why it is still "
                     "there: the slowest way in, and today the only one.",
            expert="LAN down: IP sessions gone, local session unaffected. Out-of-band by cable."), hold=5),
    ])


def _answer(model: tuple[int, int], people: int, network: bool):
    servers, places = model
    seen = watch(servers, 1, people, places, network)
    wait = waiting(people, seen[1])
    all_of_them = servers * MINUTES_EACH
    if not network and people:
        said, tone = f"Without the network only the drawer works: 1 of {servers} servers is watched, and {people} " + ("person waits." if people == 1 else "people wait."), "warn"
    elif wait:
        said, tone = (f"{seen[2]} of {servers} servers are unseen, and {wait} " + ("person finds" if wait == 1 else "people find") + " no place."), "warn"
    else:
        said, tone = f"{seen[2]} of {servers} servers are unseen. One person at the drawer needs {all_of_them} minutes to give each {MINUTES_EACH}.", "good"
    return book(servers, seen), said, tone


WHAT_IF = what_if(
    "Who gets to look?",
    L(novice="One person stands at the drawer. Choose the switch behind it, how many others want to look from afar, and whether the network works.",
      standard="One person is at the drawer. Choose the switch, the people who want in over the network, and whether it works. See how few servers are ever watched.",
      expert="Local session plus IP sessions, by switch model and LAN state."),
    [("model", "The switch", [("8 servers, nobody from afar", (8, 0)), ("16 servers, 2 from afar", (16, 2)), ("32 servers, 4 from afar", (32, 4))], 1),
     ("people", "People who want to look from afar", [(str(n), n) for n in (0, 1, 2, 3, 4, 6)], 2),
     ("network", "The network", [("works", True), ("is down", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="At the rack: the drawer and its one server",
    second="Watched from afar, over the network",
    good="Sixteen servers at work",
    warn="No place left, or no network",
    off="Watched by nobody, or not in use",
    ledger={"On the screen at the rack": "on", "Watched from afar": "second", "Watched by nobody": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
