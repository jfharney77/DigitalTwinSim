"""Four keys, two meeting programs, and the gates a press has to pass.

The engine is given gates, open or shut, and works out what each of the 8 pairs
does. A gate that is gone for good outranks one that is only shut today.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import KEYS, PAIRS, PROGRAMMABLE, PROGRAMS, SHORTCUTS, TEAMS_LAST_DAY
from .leveling import L

ACT_PHASE = "press"
ACT_TITLE = "Press a key, and see who has to agree"
INTRO = L(
    novice="This keyboard has four extra keys for online meetings: microphone, camera, share and chat. They look like switches. In truth each press is a request that travels through two "
           "programs, and neither belongs to the keyboard. Follow a press from left to right and see which gates are open.",
    standard="The KB525C has four touch keys for meetings. A press goes to Dell's program on the PC, on to Zoom or Teams, and only the meeting acts on it. Count the 8 pairs of key and "
             "program as the gates open and shut, and as one of them goes for good.",
    expert="Touch controls are API calls through DDPM. Track 4 keys × 2 clients as gates change, and Teams' third-party API is retired.")

WORKS, WAITS, ENDED = "works", "waits", "ended"


def pair(program: str, day: str, software: bool, desktop: bool) -> str:
    """What one key does in one meeting program: every gate on its way has to be open."""
    if program == "Teams" and day > TEAMS_LAST_DAY:
        return ENDED
    return WORKS if software and desktop else WAITS


def pairs(day: str, software: bool, desktop: bool) -> list[str]:
    """All 8 pairs, the four keys in Zoom first, then the four in Teams."""
    return [pair(p, day, software, desktop) for p in PROGRAMS for _ in KEYS]


def types(day: str, software: bool, desktop: bool) -> bool:
    """Letters and numbers go straight to the PC, with no gate on the way."""
    return True


def shortcuts_work(software: bool, desktop: bool, teams_in_front: bool) -> int:
    """How many of the four keys a Teams shortcut stands in for at this moment."""
    return len(SHORTCUTS) if software and desktop and teams_in_front else 0


def book(states: list[str]):
    return ledger("Eight pairs of a key and a meeting program", "",
                  [("Work", states.count(WORKS)), ("Wait for something on this PC", states.count(WAITS)), ("Ended for good", states.count(ENDED))],
                  "Pairs the keyboard was made for", "arithmetic")


_CELL = {WORKS: "good", WAITS: "off", ENDED: "warn"}


def _step(label: str, when: str, day: str, software: bool, desktop: bool, meeting: str, prose: dict[str, str], *, shortcut: bool = False, hold: int = 4,
          device: tuple[str, str] = ("", "off")) -> dict:
    states = pairs(day, software, desktop)
    in_zoom, in_teams = states[0], states[-1]
    now = in_zoom if meeting == "Zoom" else in_teams
    lit_keys = now == WORKS
    gone = in_teams == ENDED
    looks = [
        look("letters", "types", tone="good"),
        *[look(f"key-{k}", "lit" if lit_keys else "dark", tone="on" if lit_keys else "off") for k in KEYS],
        look("dell-program", "running" if software else "not installed", tone="good" if software else "warn"),
        look("zoom-door", "open" if software and desktop else "shut", tone="good" if software and desktop else "off"),
        look("teams-door", "gone for good" if gone else ("open" if software and desktop else "shut"),
             tone="warn" if gone else ("good" if software and desktop else "off")),
        look("zoom-meeting", _room("Zoom", meeting, desktop), tone="second" if meeting == "Zoom" else "off"),
        look("teams-meeting", _room("Teams", meeting, desktop), tone="second" if meeting == "Teams" else "off"),
        look("pairs", f"{states.count(WORKS)} of {PAIRS} work", tone="good" if states.count(WORKS) == PAIRS else ("warn" if gone else "off"),
             cells=[(_CELL[s], 1) for s in states]),
    ]
    if device[0]:
        looks.append(look("devices", device[0], tone=device[1]))
    lit = ["letters", "pairs", "dell-program", *(f"key-{k}" for k in KEYS)]
    lines = []
    if software:
        lines += [line(f"key-{k}", "dell-program", tone="on" if lit_keys else "off", weight=0.15, moving=lit_keys) for k in KEYS]
    if meeting:
        door, room = f"{meeting.lower()}-door", f"{meeting.lower()}-meeting"
        lit += [door, room, "devices"]
        if software:
            lines.append(line("dell-program", door, tone="on" if lit_keys else "warn", weight=0.3, moving=lit_keys))
        if lit_keys:
            lines += [line(door, room, tone="on", weight=0.3), line(room, "devices", tone="on", weight=0.3)]
    if shortcut:
        looks += [look("programmable", f"{len(SHORTCUTS)} shortcuts", tone="on", cells=[("on", len(SHORTCUTS)), ("off", PROGRAMMABLE - len(SHORTCUTS))]),
                  look("front-window", "Teams is in front", tone="on")]
        lit += ["programmable", "front-window"]
        lines += [line("programmable", "dell-program", tone="second", weight=0.2), line("dell-program", "front-window", tone="second", weight=0.2),
                  line("front-window", "teams-meeting", tone="second", weight=0.2), line("teams-meeting", "devices", tone="second", weight=0.2)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=list(dict.fromkeys(lit)), looks=looks, lines=lines, hold=hold, book=book(states),
                readouts=[readout("touch keys lit in this meeting", f"{len(KEYS) if lit_keys else 0} of {len(KEYS)}" if meeting else "no meeting"),
                          readout("a shortcut stands in for", str(len(SHORTCUTS)) if shortcut else "none")])


def _room(program: str, meeting: str, desktop: bool) -> str:
    if program != meeting:
        return "no meeting"
    return "in the program" if desktop else "in the browser"


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One cable, and it types", dict(
            novice="The keyboard has one cable. Plug it into the PC and every letter works at once. A letter goes straight into the PC, and nobody has to agree to it.",
            standard="One USB cable and no driver. Letters, numbers and the quiet keys work on any PC from the first second.",
            expert="USB HID, no driver for typing."),
             when="Monday, 9:00", lit=["keyboard", "letters", "programmable"], looks=[look("letters", "types", tone="good")]),
        step(L, SETUP, "Four keys that look like switches", dict(
            novice="Above the letters are four keys you only touch: microphone, camera, share and chat. A light switch cuts the current by itself. These don't. They have no wire to the "
                   "microphone or the camera, which are parts of the PC or the headset. All a key can do is pass on a wish.",
            standard="The four touch keys are wired to nothing but the USB cable. The microphone and the camera belong to the PC or a headset. A press is a message, and everything to the right "
                     "of the keyboard on this map has to pass it on.",
            expert="Touch controls send events only. Mute, camera, share and chat are executed by the client app."),
             when="Monday, 9:05", lit=["devices", "dell-program", "zoom-door", "teams-door", *(f"key-{k}" for k in KEYS)],
             looks=[*[look(f"key-{k}", "a wish", tone="on") for k in KEYS], look("devices", "not wired to it", tone="off")]),
        _step("Nothing installed yet", "Monday, 9:10", "2026-02-02", False, True, "Teams", dict(
            novice="The first meeting starts and the four keys stay dark. The first gate is a program from Dell that has to run on the PC, and nobody has installed it. The keyboard types as "
                   "well as before.",
            standard="Dell's program, Display and Peripheral Manager, is not on this PC. No press gets past the first gate, so all 8 pairs wait. Typing is not affected.",
            expert="No DDPM: 0 of 8. HID typing unaffected."), device=("take no orders", "off")),
        _step("Every gate open", "March 2026", "2026-03-10", True, True, "Teams", dict(
            novice="Now Dell's program runs, and Teams has been told once to listen to it. Someone joins a meeting and all four keys light up. A touch on the first one, and the microphone goes "
                   "quiet, because Teams has done what it was asked. In a Zoom meeting it works the same way.",
            standard="Dell's program runs, the link is allowed in Teams, and the meeting is in the desktop program. The four keys light up and all 8 pairs work, one meeting program at a time.",
            expert="DDPM up, API allowed, desktop clients: 8 of 8."), device=("obey", "good")),
        _step("Joined in the browser", "April 2026", "2026-04-14", True, False, "Zoom", dict(
            novice="A customer sends a link, and it opens in the web browser. The meeting looks the same as always. The keys stay dark. A web page can't be reached by Dell's program, neither "
                   "for Zoom nor for Teams. Whoever touches the key without looking is still heard by everyone.",
            standard="This meeting runs in the browser. Dell's program can't reach a web page, in Zoom or in Teams, so the keys stay dark. The danger is the habit: a touch on a dark key, and the "
                     "microphone is still open.",
            expert="Web clients expose no control API: 0 of 8."), device=("still open", "warn")),
        _step("The way in to Teams is taken away", "July 2026", "2026-07-07", True, True, "Teams", dict(
            novice="On 30 June 2026 Microsoft closed the way in that other makers' keys had used in Teams. Nothing in the keyboard broke, and Dell's program runs. In a Teams meeting the four keys "
                   "are dark now and stay dark, whatever is installed on this PC. A touch on the microphone key does nothing. In Zoom all four work as before.",
            standard="Since 30 June 2026 Teams takes no orders from outside programs, and newer versions of Dell's program no longer try. Four of the 8 pairs have ended, and nothing on this PC can "
                     "bring them back. The four in Zoom go on. A press in a Teams meeting changes nothing, and the microphone stays open.",
            expert="Teams third-party API retired 2026-06-30; DDPM 2.3.0.x drops it too. 4 of 8 left, Zoom only."), device=("still open", "warn"), hold=6),
        _step("Three shortcuts on other keys", "a week later", "2026-07-14", True, True, "Teams", dict(
            novice="Dell's advice is to teach three other keys a Teams shortcut: camera, microphone and share. That works, drawn in blue, as long as the Teams window is the one in front. While you "
                   "write in another window the same key does nothing in the meeting, or something else in the window you are in. For chat there is no shortcut in Dell's list. The four touch "
                   "keys stay dark.",
            standard="Three of the 15 programmable keys get Teams shortcuts, drawn in blue. They go to the window in front, so they mute only while Teams is that window. Chat has none. The ledger "
                     "doesn't change: the four touch keys have not come back.",
            expert="Ctrl+Shift+M, O and E on programmable keys; focus-bound. No chat. Still 4 of 8."), shortcut=True, device=("obey", "good")),
    ])


_SETUPS = {"ready": (True, True), "browser": (True, False), "bare": (False, True)}


def _answer(meeting: str, day: str, setup: str):
    software, desktop = _SETUPS[setup]
    states = pairs(day, software, desktop)
    now = pair(meeting, day, software, desktop)
    if now == WORKS:
        said, tone = f"The four keys light up in your {meeting} meeting, and the microphone key mutes you.", "good"
    elif now == ENDED:
        said, tone = "Nothing happens. Teams stopped listening to such keys on 30 June 2026, and no program on this PC changes that.", "warn"
    else:
        why = "Dell's program is not running" if not software else "a meeting in the browser can't be reached"
        said, tone = f"Nothing happens in your {meeting} meeting, because {why}. This can be put right.", "off"
    return book(states), said, tone


WHAT_IF = what_if(
    "Touch the microphone key",
    L(novice="Choose the meeting program, the time and how the PC is set up. Look for the case that nobody at this desk can put right.",
      standard="Choose the program, the time and the PC. Shut gates can be opened again by the person at the desk. One can't.",
      expert="Client, date and PC state against the 8 pairs."),
    [("meeting", "You meet in", [(p, p) for p in PROGRAMS], 1),
     ("day", "The meeting is", [("In spring 2026", "2026-04-01"), ("In August 2026", "2026-08-01")], 0),
     ("pc", "The PC", [("Dell's program runs, meeting in the desktop program", "ready"), ("Dell's program runs, meeting in the browser", "browser"),
                       ("Dell's program is not installed", "bare")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A lit key, or its wish on the way",
    second="The meeting programs",
    good="Open, and it works",
    warn="Not obeyed, or gone for good",
    ledger={"Work": "good", "Wait for something on this PC": "off", "Ended for good": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
