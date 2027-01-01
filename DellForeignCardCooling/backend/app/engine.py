"""A card the server doesn't know: how hard the fans blow, and for whose sake.

The ledger splits all the speed the fans have into what somebody asked for, what
is blown on suspicion and what is not blown. The total never moves. What the
foreign card really needs is kept outside it, because the server can't see it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BUSY_NEED, FULL, IDLE_NEED, KNOWN_NEEDS, LISTED_NEED
from .leveling import L

ACT_PHASE = "stranger"
ACT_TITLE = "Put in a card that the server doesn't know"
INTRO = L(
    novice="A server is a strong computer that stands in a rack and cools itself with fans. Extra cards can be plugged into it, for a network or for graphics. The server knows the cards that Dell "
           "sells and gives each the air it needs. Watch what it does with a card it has never met, and what is lost when somebody makes it stop.",
    standard="A PowerEdge server cools its plug-in cards by what it knows about them. For a card that isn't on Dell's list it knows nothing and has to guess. The guess can be very loud, and switching "
             "it off tells the server nothing new.",
    expert="Third-party PCIe card response: open-loop LFM guess per slot, versus lfmmode disabled or custom.")

#: What can be in slot 4, and what it really needs.
NEEDS = {"none": 0, "listed": LISTED_NEED, "idle": IDLE_NEED, "busy": BUSY_NEED}
FOREIGN = ("idle", "busy")


def plan(card: str, setting: str | int) -> tuple[int, int, int]:
    """Fan speed asked for, blown on suspicion and not blown. ``setting`` is ``auto``, ``off`` or a number for slot 4."""
    asked, guess = max(KNOWN_NEEDS), 0
    if card == "listed":
        asked = max(asked, LISTED_NEED)      # a known card can't be overruled, so the setting is not looked at
    elif card in FOREIGN:
        if setting == "auto":
            guess = FULL - asked
        elif setting != "off":
            asked = max(asked, int(setting))
    return asked, guess, FULL - asked - guess


def short_by(card: str, setting: str | int) -> int:
    """How much air the card in slot 4 lacks. The server never works this out."""
    asked, guess, _ = plan(card, setting)
    return max(0, NEEDS[card] - asked - guess)


def book(asked: int, guess: int, rest: int):
    return ledger("What the fans could give", "% of speed", [("Asked for", asked), ("Blown on suspicion", guess), ("Not blown", rest)], "Full speed", "arithmetic")


_KNOWN = [f"slot-{i + 1}" for i in range(3)]


def _tags():
    return [look(f"tag-{i + 1}", f"{n}%") for i, n in enumerate(KNOWN_NEEDS)]


def _threads():
    return [line(f"slot-{i + 1}", f"tag-{i + 1}", weight=0.12) for i in range(3)]


def _step(label: str, when: str, card: str, setting: str | int, prose: dict[str, str], hold: int = 3) -> dict:
    asked, guess, rest = plan(card, setting)
    speed, lack = asked + guess, short_by(card, setting)
    foreign = card in FOREIGN
    names = {"none": "empty", "listed": "Dell's card", "idle": "foreign, idle", "busy": "foreign, at work"}
    tone = "off" if card == "none" else "warn" if lack else "second" if foreign else "on"
    looks = [
        look("fans", f"{speed}%", tone="second" if guess else "on", cells=[("on", asked), ("second", guess), ("off", rest)]),
        look("slot-4", names[card], tone=tone),
        look("tag-4", {"none": "empty", "listed": f"{LISTED_NEED}%"}.get(card, "?"), tone="off" if card == "none" else "second" if foreign else "on"),
        look("switch-4", {"auto": "guess", "off": "off"}.get(str(setting), f"{setting}%") if foreign else "not needed", tone="second" if foreign and setting == "auto" else "on" if foreign else "off"),
        look("need-4", f"{NEEDS[card]}%" if foreign else "nothing" if card == "none" else f"{LISTED_NEED}%", tone="off" if card == "none" else "warn" if lack else "good", fill=NEEDS[card] / FULL),
        *_tags(),
    ]
    lines = [*_threads(), *([line("fans", "slot-4", tone="second" if guess else "warn" if lack else "on", weight=max(0.12, speed / FULL))] if card != "none" else []),
             *([line("slot-4", "tag-4", weight=0.12)] if card == "listed" else [])]
    lit = ["fans", "tag-1", "tag-2", "tag-3", "slot-4", "tag-4", *(["switch-4"] if foreign else []), *(["need-4"] if card != "none" else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(asked, guess, rest),
                readouts=[readout("fan speed", f"{speed}%"), readout("air that card 4 lacks", f"{lack}% of fan speed" if lack else "none")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Fans in front, cards behind", dict(
            novice="This is a look into a server from the side. On the left are its fans. They blow over the cards in the middle, which are plugged into slots. The hundred squares stand for everything the fans can give.",
            standard="The fans on the left cool the cards in the slots. One square is one percent of their full speed.",
            expert="PCIe zone, fans at 0 to 100%."),
             when="a quiet Monday", lit=["fans", *_KNOWN, "slot-4"], looks=[look("fans", "100 squares", tone="off"), look("slot-4", "empty", tone="off")]),
        step(L, SETUP, "Three cards introduce themselves", dict(
            novice="The three cards came with the server. For each of them the server has a note of how much air it needs, and from some it can even read the temperature. The hungriest wants 12 percent, so 12 it is.",
            standard="Dell's own cards are known. The server reads their temperature or has their need on record. It serves the largest, 12 percent here.",
            expert="Dell cards: closed loop on temperature, or a tabled LFM. Highest demand wins, 12%."),
             when="ten minutes after power on", lit=[*_KNOWN, "tag-1", "tag-2", "tag-3"],
             looks=[*[look(s, "known") for s in _KNOWN], *_tags()], lines=_threads()),
        _step("The last slot is empty", "Monday, noon", "none", "auto", dict(
            novice="Twelve squares are blown because a card asked for them. The other 88 stay dark. You can hold a conversation beside this server.",
            standard="12 percent are asked for, and 88 aren't blown. The server is almost inaudible.",
            expert="12% on demand, no guess.")),
        _step("A card from Dell's list", "Tuesday", "listed", "auto", dict(
            novice="Somebody plugs a fourth card in, one that Dell sells. It is hungrier than the others. It says so, and the fans go up to 25 percent. That is all.",
            standard="A card from Dell's list goes into slot 4. The server knows its need, 25 percent, and goes to exactly that.",
            expert="Qualified card: 25%, closed loop.")),
        _step("A stranger, and the fans howl", "Wednesday, 09:00", "idle", "auto", dict(
            novice="Now a card bought elsewhere sits in its place. It has nothing to do and is cool. But it isn't on the server's list, so there is only a question mark. The server goes by how much electricity this slot "
                   "can hand out, takes the card for a hot one and blows with all it has. Nothing is warm. The 88 blue squares are blown because the server isn't sure.",
            standard="A foreign card, idle and cool. The server can't read its temperature and guesses from the power the slot can deliver. The fans go to full speed: 12 percent asked for, 88 on suspicion. "
                     "Nothing was measured.",
            expert="Third-party card: LFM guessed from slot power, 55 °C inlet target. Fans at 100%, 88 of it open loop."), hold=5),
        _step("Somebody switches the guess off", "Wednesday, 10:00", "idle", "off", dict(
            novice="The noise is unbearable, so somebody turns the guessing off for this slot. It is quiet at once, and that is fine as long as the card has nothing to do. But look at the question mark. It is still there. "
                   "The server hasn't learned anything. It has only stopped worrying.",
            standard="The response is switched off for slot 4. The fans drop to 12 percent, which is enough for the idle card. The server knows as little about it as before.",
            expert="lfmmode disabled on slot 4: back to 12%. Still no telemetry."), hold=4),
        _step("The stranger gets to work", "Wednesday, 15:00", "busy", "off", dict(
            novice="In the afternoon the card gets work and becomes hot. It would need 60 percent now. The fans stay at 12, for nobody tells them. Every figure that the server sees is the same as an hour ago. "
                   "Only the last bar in the middle has changed, and that one the server can't see.",
            standard="Under load the foreign card needs 60 percent and gets 12. The ledger is exactly that of the last step, because the need of a foreign card isn't among the things the server measures.",
            expert="Load: needs 60%, gets 12%. Server-side view unchanged. No alarm from this card."), hold=5),
        _step("A number from the card's data sheet", "Thursday", "busy", BUSY_NEED, dict(
            novice="There is a third way. Somebody looks up how much air the card needs and gives the server that number for this slot. The fans run at 60 percent. That is louder than 12 and much quieter than 100, and the card "
                   "is safe. The price is that a person had to find the number, and it stays at 60 at night as well.",
            standard="Set the slot to an amount by hand and the fans run at 60 percent all day, busy or idle. It needs a data sheet, and it may need a paid license for the server's controller.",
            expert="Custom LFM on slot 4: fixed 60%, no closed loop, may need an iDRAC license."), hold=4),
    ])


def _answer(card: str, setting: str | int):
    asked, guess, rest = plan(card, setting)
    speed, lack = asked + guess, short_by(card, setting)
    if card == "none":
        said, tone = f"The slot is empty, and the fans run at {speed}% for the other three cards.", "good"
    elif card == "listed":
        said, tone = f"The server knows this card and gives it its {LISTED_NEED}%. The setting for foreign cards has no effect on it.", "good"
    elif guess:
        said, tone = f"The fans run at {speed}%, and the card needs {NEEDS[card]}%. The server can't tell, so it blows all it has.", "second"
    elif lack:
        said, tone = f"The card needs {NEEDS[card]}% and gets {speed}%. It is short of air, and the server doesn't know.", "warn"
    else:
        over = speed - NEEDS[card]
        said, tone = (f"The fans run at {speed}% and the card needs {NEEDS[card]}%. " + (f"It is safe, with {over}% more than it uses." if over else "That is just enough.")), "good"
    return book(asked, guess, rest), said, tone


WHAT_IF = what_if(
    "Your card, your setting",
    L(novice="Choose what is in the last slot and what the server should do about it. Look for the quietest setting that is still safe when the foreign card is at work.",
      standard="Choose the card in slot 4 and the setting for that slot. Find the quietest setting that keeps a working foreign card cool, and see what it costs when the card is idle.",
      expert="Card against lfmmode: auto, disabled, custom."),
    [("card", "In slot 4", [("nothing", "none"), ("a card from Dell's list", "listed"), ("a foreign card, idle", "idle"), ("a foreign card at work", "busy")], 3),
     ("setting", "For a foreign card", [("let the server guess", "auto"), ("switched off", "off"), *[(f"{n}% by hand", n) for n in (20, 40, 60, 80)]], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Asked for, and the cards that ask",
    second="A stranger, and air blown on suspicion",
    good="As much air as card 4 needs",
    warn="Less air than card 4 needs",
    off="Air not blown, or nothing there",
    ledger={"Asked for": "on", "Blown on suspicion": "second", "Not blown": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
