"""Twelve servers, one card in each, and two broken boards a year apart.

The ledger splits the servers into those that start by themselves, those that ask
for the key, and those that can only be installed anew. Which of the last two it
is depends on one thing: whether the key was written down before.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import HOURS_ANEW, KEYS_SAVED, MINUTES_A_KEY, SERVERS
from .leveling import L

ACT_PHASE = "bound"
ACT_TITLE = "Change a broken board, and see what the server thinks"
INTRO = L(
    novice="In many Dell servers sits a card no larger than a thumbnail, called a TPM. It keeps a secret, and it gives it out only on the board it was first plugged into. That stops thieves. But one day a board "
           "breaks and is replaced, quite honestly. Watch what the server makes of that.",
    standard="A TPM card binds itself to the first board it is plugged into. ESXi seals its settings with it, so that nobody can carry them off. After an honest repair the server sees a strange board and a strange card, "
             "and asks for a recovery key that somebody should have written down.",
    expert="Plug-in TPM 2.0, bound to one board. ESXi seals its configuration to it; after a board swap, recovery key or reinstall.")


def outcome(sealed: bool, same_card: bool, key_saved: bool) -> str:
    """What one server does at its next start: ``starts``, ``asks`` or ``anew``."""
    if not sealed or same_card:
        return "starts"
    return "asks" if key_saved else "anew"


def card_works(pulled_out: bool, same_board: bool) -> bool:
    """A card that was once taken out works on no board, the old one included."""
    return same_board and not pulled_out


def count(hit_with_key: int, hit_without: int) -> tuple[int, int, int]:
    return SERVERS - hit_with_key - hit_without, hit_with_key, hit_without


def book(alone: int, asks: int, anew: int):
    return ledger("What the twelve servers do at their next start", "servers", [("Start by themselves", alone), ("Ask for the key", asks), ("Must be installed anew", anew)], "Servers", "arithmetic")


def _fleet(at: int | None, tone: str) -> list:
    """The twelve in reading order; ``at`` is the one the step is about."""
    if at is None:
        return [("good", SERVERS)]
    return [("good", at), (tone, 1), ("good", SERVERS - at - 1)]


def _step(label: str, when: str, prose: dict[str, str], *, state: str, saved: int, at: int | None, card: str, card_tone: str, board: str, settings: str, says: str, looks_like: str, out: str = "", storage: str = "", lit, lines=(),
          key: str = "", hold: int = 3) -> dict:
    tone = {"starts": "good", "asks": "second", "anew": "warn"}[state]
    counts = count(int(state == "asks"), int(state == "anew"))
    looks = [
        look("fleet", f"{counts[0]} of {SERVERS} start", tone="good" if state == "starts" else tone, cells=_fleet(at, tone)),
        look("safe", f"{saved} of {SERVERS} keys", tone="on" if saved else "off", cells=[("on", saved), ("off", SERVERS - saved)]),
        look("card", card, tone=card_tone),
        look("board", board, tone="on"),
        look("settings", settings, tone=tone),
        look("disks", "whole", tone="good"),
        look("screen", says, tone=tone),
        look("seen-from-inside", looks_like, tone="good" if looks_like == "as yesterday" else "warn"),
        *([look("taken-out", out, tone="off")] if out else []),
        *([look("storage", storage, tone="good")] if storage else []),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["fleet", *lit], looks=looks, lines=lines, hold=hold, book=book(*counts), readouts=[readout("keys in the safe", f"{saved} of {SERVERS}"),
                                                                                                                                     *([readout("this server's key is", key)] if key else [])])


def simulate() -> list[IdeaState]:
    tied = line("card", "board", label="tied", tone="on")
    opens = line("card", "settings", label="opens", tone="good")
    starts = line("settings", "screen", tone="good")
    first, second = 2, 10
    return number([
        step(L, SETUP, "A card that is plugged in once", dict(
            novice="The large frame is one server with its lid off. On its main board sits a small card with a screw that needs a special tool. The moment it is plugged in, the card and the board belong together. Whoever "
                   "pulls it out breaks that bond, and then the card is no good for any board.",
            standard="One server, opened. The TPM card is plugged into the main board and held by a security screw. From then on it is bound to this board by a secret. If it is taken out the bond breaks, and the card can't be "
                     "used again on this board or another.",
            expert="Plug-in TPM 2.0, cryptographically bound at first install. Single use."),
             when="when the server is built", lit=["server", "card", "board"], looks=[look("card", "tied", tone="on"), look("board", "this one only", tone="on")], lines=[line("card", "board", label="tied")]),
        step(L, SETUP, "The settings are locked with it", dict(
            novice="On this server runs ESXi, a system from the firm VMware that lets one machine do the work of many. It locks away its settings, and the key to them is in the card. When the server starts, the card looks "
                   "whether everything is as it was, and then opens the lock. Nobody has to type anything.",
            standard="ESXi locks its settings and lets the TPM keep the key. This is called sealing. At each start the card gives the key out if the machine is the same as before. Nobody has to do anything, and usually nobody "
                     "knows about it.",
            expert="ESXi 7.0 U2 and later seals its configuration to the TPM; released at boot."),
             when="after the installation", lit=["card", "settings", "screen"], looks=[look("card", "holds the key", tone="on"), look("settings", "sealed", tone="good"), look("screen", "starts", tone="good")],
             lines=[opens, starts]),
        step(L, SETUP, "What it is good for", dict(
            novice="Now think of a thief who takes the card or the disks and puts them into another machine. The card is silent there, and the settings stay locked. That is just what it was bought for.",
            standard="Someone who carries off the card has a dead card. Someone who carries off the disks has settings that can't be opened, because the card isn't there. This is what the module is for.",
            expert="Stolen module: unusable. Stolen boot media: sealed configuration, no TPM to release it."),
             when="on a bad night somewhere else", lit=["taken-out", "seen-from-inside", "settings"],
             looks=[look("taken-out", "no good to a thief", tone="off"), look("seen-from-inside", "a theft", tone="warn"), look("settings", "stay locked", tone="good")]),
        _step("Twelve servers, and all of them start", "Monday", dict(
            novice="The firm has twelve such servers, drawn on the left. All of them start by themselves. The key to each is in its card and nowhere else. The safe below is empty, and nothing has gone wrong yet.",
            standard="Twelve servers, each with a card, and all twelve start by themselves. Each key exists once, in the card. The safe is empty.",
            expert="12 of 12 unseal unattended. No recovery key escrowed."),
              state="starts", saved=0, at=None, card="holds the key", card_tone="on", board="this one only", settings="open", says="starts", looks_like="as yesterday", lit=["safe", "card"],
              lines=[tied, opens, starts]),
        _step("Eight keys go into the safe", "Tuesday", dict(
            novice="Somebody has read that the keys can be written down. For each server it takes one command and a minute, and the number has 96 digits. After eight servers the telephone rings. The last four are left for "
                   "tomorrow, and tomorrow never comes.",
            standard=f"The recovery key of a server can be read out with one command. Somebody does it for eight of the twelve, about {MINUTES_A_KEY} minute each, and puts the numbers in a safe. Then the telephone rings.",
            expert="Recovery keys exported for 8 of 12 hosts; 4 forgotten."),
              state="starts", saved=KEYS_SAVED, at=None, card="holds the key", card_tone="on", board="this one only", settings="open", says="starts", looks_like="as yesterday", lit=["safe"],
              lines=[tied, opens, starts]),
        _step("A board breaks, and a new one goes in", "two years later", dict(
            novice="The board of one server breaks. A technician comes with a new board and a new card, because the old card won't work on any other. The disks are whole. But the new card has never seen the lock on the settings. "
                   "To the server this looks just like a theft: a strange board, a strange card, and someone who wants in. It stops and asks for the key.",
            standard="One board breaks. The technician puts in a new one with a new card, since the old card can't be moved. Nothing has been stolen, the disks are whole, and the technician did everything right. The server "
                     "sees a strange card on a strange board and refuses. It asks for the recovery key.",
            expert="System board and TPM replaced. Unseal fails, purple screen, recovery key required."),
              state="asks", saved=KEYS_SAVED, at=first, card="knows nothing", card_tone="warn", board="new", settings="locked", says="asks for the key", looks_like="a theft", out="no good any more",
              lit=["card", "board", "settings", "screen", "seen-from-inside", "taken-out"], lines=[tied], key="in the safe", hold=5),
        _step("Somebody types in the key", "ten minutes later", dict(
            novice="This server is one of the eight. Somebody fetches the number from the safe and types it in, all 96 digits. The settings open, and they are saved again. From now on the new card opens them, and the server starts "
                   "by itself as before.",
            standard="The server is one of the eight. The key is typed in at the start, the settings open, and one command saves them again. After that the new card does what the old one did. The note goes back into the safe, with "
                     "the new key if it has changed.",
            expert="Boot option with the recovery key, then save the configuration. Unattended boot again."),
              state="starts", saved=KEYS_SAVED, at=None, card="holds the key", card_tone="on", board="new", settings="open", says="starts", looks_like="as yesterday", out="no good any more", lit=["safe", "screen", "card"],
              lines=[line("safe", "screen", tone="on"), tied, opens, starts]),
        _step("A board breaks in one of the other four", "another year later", dict(
            novice="A year later it happens again, and this time to one of the four that were left for tomorrow. Everybody looks in the safe, and the place is empty. The only copy of the key was in the old card. ESXi has to be "
                   "installed anew. The virtual machines lie on another shelf and come to no harm, but half a day is gone. The card did just what it was bought for, this time against its owner.",
            standard=f"This time it is one of the other four. The only copy of its key was in the old card, which is no good any more. Dell writes that the only way left is to install ESXi anew, about {HOURS_ANEW} hours of work "
                     "here. The virtual machines on shared storage aren't touched. The card has worked as intended, against its owner.",
            expert="No recovery key, so reinstall ESXi and reconfigure the host. VMs on shared storage survive."),
              state="anew", saved=KEYS_SAVED, at=second, card="knows nothing", card_tone="warn", board="new", settings="lost", says="install anew", looks_like="a theft", out="had the only key", storage="unharmed",
              lit=["safe", "settings", "screen", "taken-out", "storage"], lines=[tied], key="nowhere", hold=4),
    ])


def _servers(n: int) -> str:
    return f"{n} server" + ("" if n == 1 else "s")


def _answer(event: str, hit: int, saved: int):
    if event == "restart":
        return book(*count(0, 0)), "Nothing has changed inside, so every card opens its lock and all twelve start by themselves.", "good"
    anew = min(hit, SERVERS - saved)
    asks = hit - anew
    may = "may stop" if event == "part" else "stop"
    if hit == 1:
        may = may.replace("stop", "stops") if event == "board" else may
    if anew:
        half = f"{_servers(anew)} {'has' if anew == 1 else 'have'} no key in the safe and must be installed anew, about {anew * HOURS_ANEW} hours of work"
        rest = f", and {asks} can be helped with a key" if asks else ""
        return book(*count(asks, anew)), f"{_servers(hit)} {may}. If it is those with no note, {half}{rest}.", "warn"
    return book(*count(asks, 0)), f"{_servers(hit)} {may}, and the key for {'it' if hit == 1 else 'each'} is in the safe. Nothing has to be installed anew.", "second"


WHAT_IF = what_if(
    "Fill the safe before you need it",
    L(novice="Choose what happens, to how many servers, and how many keys were written down. The page takes the worst case, in which it hits the servers without a note first. Look for the number of keys at which nothing "
             "has to be installed anew any more.",
      standard="Choose the event, the servers it hits and the keys in the safe. It hits the servers without a key first. With twelve keys in the safe, nothing is ever lost.",
      expert="Event × hosts hit × keys escrowed, worst case."),
    [("event", "What happens", [("an ordinary restart", "restart"), ("a new processor or clock battery", "part"), ("a new board and card", "board")], 2),
     ("hit", "Servers it happens to", [(str(n), n) for n in (1, 2, 4, 8, 12)], 1),
     ("saved", "Keys in the safe", [(("none" if n == 0 else str(n)), n) for n in (0, 4, 8, 11, 12)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The card and the board, and keys in the safe",
    second="Asks for the key",
    good="Starts by itself, or is whole",
    warn="Must be installed anew, or looks like a theft",
    off="No key, or a card that is no good any more",
    ledger={"Start by themselves": "good", "Ask for the key": "second", "Must be installed anew": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
