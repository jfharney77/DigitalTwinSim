"""One headset, two radios and one door: which of an evening's twenty sounds reach the player.

The ledger sorts the sounds into those heard from the game, those heard from the
telephone and those missed. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CALLS, GAME, LOST_A_TURN, SOUNDS
from .leveling import L

ACT_PHASE = "door"
ACT_TITLE = "Play one evening four ways, and count what you don't hear"
INTRO = L(
    novice="This headset is made for playing games. It can also talk to a telephone. That sounds as if you could hear both, but it listens to only one of them at a time. It is also very good at taking away noise, and the buzzing "
           "of a telephone on the table is a noise. Watch what happens to three calls during an evening of play.",
    standard="The headset has two radios and uses one at a time: the dongle for the game, or Bluetooth for the telephone. Its noise cancelling takes away low sounds, and a telephone buzzing on the table is one. Together the two make "
             "you miss calls, until everything comes in through one door.",
    expert="2.4 GHz or Bluetooth, never both, no multipoint. Add ANC and a phone on the desk is gone; route it through the PC.")


def evening(quiet: bool, phone: str, turns: int) -> tuple[int, int, int]:
    """Sounds heard from the game, from the telephone, and missed.

    ``phone`` is ``"table"`` (connected to nothing), ``"headset"`` (paired by
    Bluetooth), ``"pc"`` or ``"both"`` (a headset with two radios on at once).
    ``turns`` is how many calls the headset is turned to Bluetooth for.
    """
    game = GAME - LOST_A_TURN * turns
    waiting = CALLS - turns                       # calls that come while the dongle is on
    through_the_air = 0 if quiet else 1           # a buzz on the table, heard through the cushions
    if phone == "both":
        return GAME, CALLS, 0
    if phone == "pc":
        calls = waiting + turns * through_the_air  # turned away from the PC, only the buzz is left
    else:
        calls = waiting * through_the_air + (turns if phone == "headset" else turns * through_the_air)
    return game, calls, SOUNDS - game - calls


def book(game: int, calls: int, missed: int):
    return ledger("The evening's twenty sounds that matter", "sounds", [("Heard from the game", game), ("Heard from the telephone", calls), ("Missed", missed)], "Every sound of the evening", "arithmetic")


def _step(label: str, when: str, heard: tuple[int, int, int], prose: dict[str, str], *, quiet: bool = True, turned: bool = False, linked: bool = False, both: bool = False, console: bool = False,
          hold: int = 3) -> dict:
    game, calls, missed = heard
    fast = both or not turned
    blue = both or turned
    by_air = not quiet and not turned
    looks = [
        look("source", "the game" if not linked else "game and calls", "on" if fast else "off"),
        look("phone", "a call"  if turned or both or linked else ("buzzing" if by_air else "unheard"), "second" if calls else "warn"),
        look("link", "calls go to the PC" if linked else ("not on a console" if console else "not set up"), "second" if linked else "off"),
        look("fast-radio", "on" if fast else "off", "on" if fast else "off"),
        look("blue-radio", "on" if blue else "off", "second" if blue else "off"),
        look("door", "open to both" if both else ("open to the phone" if turned else "open to the game"), "good" if both else ("second" if turned else "on")),
        look("ears", f"{game + calls} of {SOUNDS}", "warn" if missed else "good"),
        look("quiet", "on" if quiet else "off", "good" if quiet else "off"),
        look("table", "a low buzz", "second" if by_air else ("warn" if not calls else "off")),
        look("count", f"{game} game, {calls} phone, {missed} missed", "warn" if missed else "good", cells=[("on", game), ("second", calls), ("warn", missed)]),
    ]
    lines = []
    if fast:
        lines += [line("source", "fast-radio", weight=0.5), line("fast-radio", "door", weight=0.4)]
    if blue:
        lines += [line("phone", "blue-radio", tone="second", weight=0.4), line("blue-radio", "door", tone="second", weight=0.3)]
    if linked:
        lines += [line("phone", "link", tone="second", weight=0.3), line("link", "source", tone="second", weight=0.3)]
    lines.append(line("door", "ears", tone="second" if turned else "on", weight=0.5))
    if not turned and not both and not linked:
        lines.append(line("phone", "table", tone="second" if by_air else "warn", weight=0.2))
        lines.append(line("table", "quiet", tone="second" if by_air else "warn", weight=0.2))
        if by_air:
            lines.append(line("quiet", "ears", tone="second", weight=0.2))
    lit = ["door", "ears", "count", *(["source", "fast-radio"] if fast else []), *(["blue-radio"] if blue else []), "phone", *(["link"] if linked else []),
           *(["table", "quiet"] if not (turned or both or linked) else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(game, calls, missed),
                readouts=[readout("the telephone gets through", "through the cushions" if by_air and calls else ("not at all" if not calls else ("by the PC" if linked else "by Bluetooth"))),
                          readout("missed", str(missed))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A headset with two radios", dict(
            novice="In the middle is the headset. It has two radios. One talks to a small plug in the PC, called a dongle, and is fast, so a shot is heard when it is fired. The other is Bluetooth, which a telephone understands.",
            standard="The headset has two radios: 2.4 GHz to a dongle in the PC, for sound without delay, and Bluetooth 5.3 for a telephone.",
            expert="2.4 GHz dongle plus Bluetooth 5.3."),
             when="unpacking", lit=["fast-radio", "blue-radio", "source", "phone"],
             looks=[look("fast-radio", "2.4 GHz", "on"), look("blue-radio", "for phones", "second"), look("source", "the game", "on"), look("phone", "calls", "second")]),
        step(L, SETUP, "One door behind both", dict(
            novice="Behind the two radios is one door. If it is open to the PC, it is shut to the telephone, and the other way round. A button on the right ear cup turns it. Whether the headset says anything "
                   "when something waits on the shut side, we could not find out.",
            standard="Only one of the radios is ever in use. A button on the right ear cup changes over. Whether the headset says anything when a call comes in on the other side, no page that was read tells.",
            expert="Exclusive source select by button. Behaviour on an incoming call over the idle radio: unknown."),
             when="unpacking", lit=["door"], looks=[look("door", "one side only", "on"), look("fast-radio", "one", "on"), look("blue-radio", "or the other", "second")],
             lines=[line("fast-radio", "door", weight=0.4), line("blue-radio", "door", tone="second", weight=0.4, moving=False)]),
        _step("The telephone buzzes on the table", "Friday, 20:00", evening(False, "table", 0), dict(
            novice=f"An evening of play. {GAME} sounds in the game matter, a step behind you or a door, and three times somebody calls. The headset plays the game. The telephone lies on the table and buzzes, and the low hum comes "
                   "through the cushions. Nothing is missed.",
            standard=f"The dongle is on and noise cancelling is off. All {GAME} sounds of the game are heard, and the telephone's buzzing on the table comes through the cushions. In this story it does; nobody has measured it.",
            expert=f"Dongle, ANC off: {GAME} + {CALLS}, calls leak in acoustically. Assumed."), quiet=False),
        _step("Noise cancelling is turned on", "Friday, 20:40", evening(True, "table", 0), dict(
            novice="The fan is loud, so noise cancelling is turned on. It is best at low sounds. The fan is gone, the street is gone, and the buzzing on the table is gone as well. Three people call, and nobody answers. The headset did just "
                   "what it was bought for.",
            standard=f"Noise cancelling takes away low sounds by up to 25 dB. The fan goes, and so does the buzz. The game still has its {GAME} sounds. All {CALLS} calls are missed, and nothing says so.",
            expert=f"ANC on, up to 25 dB at the low end: the desk buzz is masked. {CALLS} calls missed."), hold=4),
        _step("The door is turned for one call", "Friday, 21:15", evening(True, "headset", 1), dict(
            novice=f"One call is expected at a quarter past nine. The telephone is paired by Bluetooth, and the button turns the door to it. The call is heard. Meanwhile the game goes on without sound, and {LOST_A_TURN} things that mattered pass "
                   "unheard. The two other calls come while the door is turned to the game. Six are missed now, twice as many as before.",
            standard=f"The headset is turned to Bluetooth for one call. That call is heard, and {LOST_A_TURN} of the game's sounds are lost while it lasts. The other two calls find the door shut. Six are missed instead of three.",
            expert=f"One switch to Bluetooth: +1 call, -{LOST_A_TURN} game cues. Net six missed."), turned=True, hold=4),
        _step("The telephone is connected to the PC", "Friday, 21:40", evening(True, "pc", 0), dict(
            novice="Now the telephone is connected to the PC and not to the headset. Windows has a program for this. When somebody calls, the call sounds in the PC, together with the game, and the PC sends both through the dongle. The door "
                   "hasn't moved and is still open to one side only. But now everything stands on that side.",
            standard="The telephone is connected to the PC with Windows' own Phone Link. Calls and game are mixed there and arrive together by the dongle. The door still opens to one side only, and nothing is missed, with noise cancelling on.",
            expert="Phone to PC over Bluetooth via Phone Link; one mixed stream over 2.4 GHz. Nothing missed, ANC on."), linked=True, hold=5),
        _step("The same evening at a console", "Saturday, 20:00", evening(True, "table", 0), dict(
            novice="On Saturday the dongle is plugged into a game console. The headset works there too. But the program that takes the telephone's calls is a Windows program, and a console doesn't have it. The way round is gone, and three "
                   "calls are missed again. The same goes for a PC without Bluetooth.",
            standard="The dongle works in a PlayStation as well, but Phone Link is a program for Windows. At a console the way round doesn't exist, and with noise cancelling on the three calls are missed again.",
            expert="On a console there is no Phone Link: back to three missed."), console=True),
        _step("A headset that keeps both radios on", "in the shop", evening(True, "both", 0), dict(
            novice="There are other headsets whose door opens to both sides at once. They mix the telephone into the game without help from a PC. Whoever plays at a console and must be reachable should buy one of those. Even there you "
                   "can speak to only one side at a time.",
            standard="Some headsets keep both radios on and mix them, with no PC in between. For a player at a console who has to be reachable, that is the one to buy. Its microphone still serves one side at a time.",
            expert="Dual-active headset, e.g. Arctis Nova 7: both mixed on the headset, single mic path."), both=True, console=True, hold=4),
    ])


def _calls(n: int) -> str:
    return "1 call" if n == 1 else f"{n} calls"


def _answer(quiet: bool, phone: str, turns: int):
    game, calls, missed = evening(quiet, phone, turns)
    if not missed:
        said, tone = ("Everything is heard, because the PC mixes the calls into the game." if phone == "pc" else "Everything is heard, as long as the buzzing really does come through the cushions."), "good"
    elif not turns:
        said, tone = f"The game is complete and {_calls(missed)} went unheard. The telephone buzzed on the table.", "warn"
    else:
        said, tone = f"{game} sounds of the game and {_calls(calls)} are heard. {missed} of the {SOUNDS} are missed, {GAME - game} of them in the game while the button was turned to Bluetooth.", "warn"
    return book(game, calls, missed), said, tone


WHAT_IF = what_if(
    "Play your own evening",
    L(novice="Choose whether noise cancelling is on, what the telephone is connected to, and for how many of the three calls you press the button. Look for the choice that misses nothing although noise cancelling is on.",
      standard="Choose noise cancelling, the telephone's connection, and for how many of the three calls you turn the headset to Bluetooth. With noise cancelling on, only one connection misses nothing.",
      expert="ANC × phone routing × source switches. Only the PC route is immune to ANC."),
    [("quiet", "Noise cancelling", [("Off", False), ("On", True)], 1),
     ("phone", "The telephone is connected to", [("Nothing", "table"), ("The headset", "headset"), ("The PC", "pc")], 1),
     ("turns", "Calls you press the button for", [(str(n), n) for n in range(CALLS + 1)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The game, its radio and its sounds",
    second="The telephone, its radio and its calls",
    good="Nothing missed, or quiet switched on",
    warn="Missed",
    off="Switched off, not set up, or of no matter",
    ledger={"Heard from the game": "on", "Heard from the telephone": "second", "Missed": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
