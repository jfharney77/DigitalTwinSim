"""Eight drives that open only when a key arrives, and what happens when it doesn't.

One rule decides every step: drives that never lost their power stay open, and
drives that did stay shut until a key comes.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DRIVES
from .leveling import L

ACT_PHASE = "ask"
ACT_TITLE = "Who gets an answer when the server asks for its key"
INTRO = L(
    novice="The drives in this server scramble everything they store. Without the right key, what is on them is noise. If the key lies in the server too, a thief who takes the whole server "
           "has both. So here the key is kept in another building, and the server has to ask for it. That stops the thief. It can also stop you.",
    standard="Self-encrypting drives protect a drive that is stolen by itself. If the server that holds them also holds the key, stealing the server defeats them. SEKM keeps the key on a separate "
             "key server and the machine asks for it at each start. An honest server that gets no answer is as locked as a stolen one.",
    expert="KMIP-hosted KEKs, fetched by iDRAC per boot. Covers server theft, at the price of a boot-time dependency.")


def opened(warm: bool, was_open: bool, key_inside: bool, answered: bool) -> int:
    """How many of the eight drives can be read after a start."""
    never_lost_power = warm and was_open
    return DRIVES if never_lost_power or key_inside or answered else 0


def book(count: int):
    return ledger("The server's drives", "drives", [("Open", count), ("Locked", DRIVES - count)], "Drives in the server", "illustrative")


_HOME = ("drives", "raid", "idrac")
_AWAY = ("garage-drives", "garage-raid", "garage-idrac")


def _gone(parts: tuple[str, ...]) -> list:
    return [look(p, tone="off") for p in parts]


def _shelf(region: str, count: int, fine: bool):
    """Yellow squares are open drives, dark ones locked. The frame says whether that is good for the owner."""
    return look(region, f"{count} open" if count else f"{DRIVES} locked", tone="good" if fine else "warn", cells=[("on", count), ("off", DRIVES - count)])


def _step(label: str, when: str, count: int, prose: dict[str, str], *, lit: list[str], looks: list, lines: list, start: str, start_tone: str, key: str, key_tone: str, hold: int = 3) -> dict:
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, hold=hold, lines=lines, book=book(count),
                looks=[*looks, look("start", start, tone=start_tone), look("whereabouts", key, tone=key_tone)],
                readouts=[readout("drives that can be read", f"{count} of {DRIVES}"), readout("the key is", key)])


def simulate() -> list[IdeaState]:
    asked = opened(warm=False, was_open=False, key_inside=False, answered=True)
    stolen = opened(warm=False, was_open=True, key_inside=False, answered=False)
    menu = opened(warm=True, was_open=True, key_inside=False, answered=False)
    outage = opened(warm=False, was_open=True, key_inside=False, answered=False)
    spare = opened(warm=False, was_open=False, key_inside=False, answered=True)
    key_in = [line("key-server", "idrac", tone="on", weight=0.5), line("idrac", "raid", tone="on", weight=0.5), line("raid", "drives", tone="on", weight=0.5)]
    return number([
        step(L, SETUP, "Drives that lock themselves", dict(
            novice="The eight drives scramble everything as they write it and unscramble it as they read. Each time their power goes off, they lock. To open again they need a key, and the RAID "
                   "card beside them is what hands it over. A drive pulled out and taken away stays locked for good.",
            standard="Eight self-encrypting drives behind a RAID card. They lock whenever they lose power, and the card has to give them a key before they can be read. A drive that is pulled out and "
                     "carried off is useless.",
            expert="8 SEDs behind a PERC. Power loss locks them, the controller supplies the KEK."),
             when="the basics", lit=["server", "drives", "raid"], looks=[look("drives", "8 of them", tone="second", cells=[("second", DRIVES)]), look("raid", "gives the key", tone="on"), *_gone(_AWAY)],
             lines=[line("raid", "drives", tone="on", weight=0.5)]),
        step(L, SETUP, "The weak spot: the key travels along", dict(
            novice="In the older way, the RAID card keeps the key itself. That is fine until a thief takes the whole server. They plug it in at home, the card finds its own key, and the drives open. It is a "
                   "safe with the key taped to the door.",
            standard="With the older, local way the card stores the key. Whoever takes the whole server takes the key as well, and all eight drives open in the garage at the bottom. "
                     "This is the gap that SEKM closes.",
            expert="LKM: key material on the controller. Whole-server theft unlocks on next boot."),
             when="the older way", lit=["garage", "garage-drives", "garage-raid"], looks=[_shelf("garage-drives", opened(False, True, True, False), False), look("garage-raid", "keeps a key", tone="warn"),
                                                                                      look("garage-idrac", tone="off"), *_gone(_HOME), *_gone(("key-server", "spare"))],
             lines=[line("garage-raid", "garage-drives", tone="warn", weight=0.5)]),
        _step("It asks for its key, and gets it", "Monday, 07:00", asked, dict(
            novice="Now the new way. The server is switched on in its rack. A small helper chip, the iDRAC, calls the key server in the head office. The answer comes back, the card hands on the key, and "
                   "all eight drives open. Nothing of it is written down in the server.",
            standard="At the start the iDRAC asks the key server at head office for this card's key. It gets it and hands it to the card, and the eight drives open. The key is used and not stored on the server.",
            expert="Cold boot: iDRAC pulls the controller's key over KMIP, PERC unlocks 8 SEDs. Not persisted."),
              lit=["server", "idrac", "raid", "drives", "key-server"], looks=[_shelf("drives", asked, True), look("raid", "passes it on", tone="on"), look("idrac", "asked", tone="on"),
                                                                        look("key-server", "answers", tone="on"), look("spare", "waiting", tone="second"), *_gone(_AWAY)],
              lines=key_in, start="cold: power was off", start_tone="second", key="head office, and in use", key_tone="on"),
        _step("In the garage nobody answers", "Tuesday night", stolen, dict(
            novice="Someone has taken the whole server and plugs it in at home. It starts, and like every morning it asks for its key. But the key server is in an office across town, behind a "
                   "locked network. Nobody answers. The drives stay shut, and the thief owns a heavy box full of noise.",
            standard="The whole server is stolen and started in a garage. It asks for its key as always, and there is nobody to answer. All eight drives stay locked. The thief has every part of the "
                     "server, and the key was never one of them.",
            expert="Server theft: cold boot off-net, no KMS, 8 of 8 locked."),
              lit=["garage", "garage-idrac", "garage-raid", "garage-drives"], looks=[_shelf("garage-drives", stolen, True), look("garage-raid", "has no key", tone="off"), look("garage-idrac", "no answer", tone="off"),
                                                                                    look("key-server", "never asked", tone="second"), look("spare", "waiting", tone="second"), *_gone(_HOME)],
              lines=[], start="cold: it was unplugged", start_tone="second", key="head office only", key_tone="good", hold=5),
        _step("Key server down, and a restart from the menu", "another story, Thursday, 10:00", menu, dict(
            novice="Back in the rack, the server was never stolen. Today the key server is out of order, and someone restarts our server from its menu. It asks and gets no answer. And yet all is well: "
                   "the drives never lost their power, so they never locked.",
            standard="The server is in its rack and the key server is down. Somebody restarts it from the menu. The key does not come, but the drives have had power throughout and stay open. You could "
                     "miss that anything is wrong.",
            expert="KMS down, warm reboot: exchange fails, SEDs stay powered and unlocked."),
              lit=["server", "idrac", "drives", "key-server"], looks=[_shelf("drives", menu, True), look("raid", "SEKM Failed", tone="warn"), look("idrac", "no answer", tone="warn"),
                                                                 look("key-server", "down", tone="off"), look("spare", "not set up", tone="off"), *_gone(_AWAY)],
              lines=[line("idrac", "key-server", tone="warn", weight=0.4, moving=False)], start="warm: power was on", start_tone="on", key="out of reach, but in use", key_tone="warn"),
        _step("Then the power fails", "Thursday, 14:20", outage, dict(
            novice="That afternoon the power goes out for a minute. The drives lock, as they always do. When the power is back, the server asks for its key and nobody answers. It is your server, in your "
                   "rack, with eight healthy drives, and it is exactly as helpless as the one in the garage.",
            standard="A power cut, with the key server still down. Now the drives have lost their power and locked, and nobody can open them. To the drives this outage at home and the theft look the "
                     "same: they lost power and no key came.",
            expert="Cold boot without KMS: 8 of 8 locked. Same state as theft."),
              lit=["server", "idrac", "raid", "drives", "key-server"], looks=[_shelf("drives", outage, False), look("raid", "SEKM Failed", tone="warn"), look("idrac", "no answer", tone="warn"),
                                                                       look("key-server", "down", tone="off"), look("spare", "not set up", tone="off"), *_gone(_AWAY)],
              lines=[line("idrac", "key-server", tone="warn", weight=0.4, moving=False)], start="cold: power was lost", start_tone="warn", key="out of reach", key_tone="warn", hold=4),
        _step("A spare key server answers", "Thursday, 16:00", spare, dict(
            novice="A second key server with copies of the keys is brought in, and its address is entered. The server asks again, the spare answers, and the drives open. Up to eight spares can be entered. "
                   "One, set up beforehand in another place, would have saved the afternoon.",
            standard="A spare key server with the same keys is entered, and the exchange is run again. All eight drives open. Up to eight spares are possible, and a single one set up beforehand would have made "
                     "the power cut a non-event.",
            expert="Redundant KMS online, exchange rerun, 8 unlocked. Up to 8 redundant addresses."),
              lit=["server", "idrac", "raid", "drives", "spare"], looks=[_shelf("drives", spare, True), look("raid", "passes it on", tone="on"), look("idrac", "asked", tone="on"),
                                                                   look("key-server", "down", tone="off"), look("spare", "answers", tone="on"), *_gone(_AWAY)],
              lines=[line("spare", "idrac", tone="on", weight=0.5), *key_in[1:]], start="asked once more", start_tone="second", key="on the spare, and in use", key_tone="on"),
    ])


_PLACES = {
    "up": ("In your rack, with the key server up,", True, True),
    "spare": ("In your rack, with the key server down and a spare up,", True, True),
    "down": ("In your rack, with no key server in reach,", False, True),
    "garage": ("In a thief's garage,", False, False),
}


def _answer(place: str, start: str, key: str):
    where, answered, yours = _PLACES[place]
    count = opened(start == "warm", True, key == "inside", answered)
    fine = (count > 0) == yours
    if count:
        why = ("the key lies in the server" if key == "inside" else "they never lost their power" if start == "warm" else "the key was sent")
        said = f"{where} all {DRIVES} drives are open, because {why}."
        if not yours:
            said += " The thief can read everything." if start == "cold" or key == "inside" else " This takes a thief who can carry a server off without cutting its power."
    else:
        said = f"{where} all {DRIVES} drives stay locked. " + ("They are healthy, and you can't read them until a key server answers." if yours else "The thief has the server and not the key.")
    return book(count), said, "good" if fine else "warn"


WHAT_IF = what_if(
    "Start it your way",
    L(novice="Choose where the server is and who can answer it, whether its power went off, and where the key is kept. Look for the two cases in which your own server stays shut or a thief's opens.",
      standard="Choose the place, the kind of start and where the key is kept. A key in the server always opens it, for you and for a thief. A key elsewhere depends on somebody answering.",
      expert="KMS reachability, boot type, LKM or SEKM."),
    [("place", "Where the server is", [("your rack, key server up", "up"), ("your rack, only a spare up", "spare"), ("your rack, no key server", "down"), ("a thief's garage", "garage")], 3),
     ("start", "How it starts", [("cold, power was off", "cold"), ("warm, power stayed on", "warm")], 0),
     ("key", "Where the key is kept", [("on a key server", "outside"), ("in the server", "inside")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The key on its way",
    second="Key servers, and how it was started",
    good="Open to you, or locked to a thief",
    warn="Locked to you, or the key out of reach",
    ledger={"Open": "good", "Locked": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
