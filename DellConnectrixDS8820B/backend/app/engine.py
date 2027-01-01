"""48 cables between things of four ages, and the speed each cable settles on.

An optic knows three speeds, its own and the two before it. A cable runs at the
highest speed that both of its ends know, and stays dark when there is none.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CABLES, GENERATIONS, PORTS, SERVERS_16, SERVERS_32, SERVERS_64, STORAGE
from .leveling import L

ACT_PHASE = "negotiate"
ACT_TITLE = "Light 48 cables between machines of four ages"
INTRO = L(
    novice="In many offices, servers keep their data on shared storage and reach it over a network of its own. This box is a switch, the crossing point of such a network. "
           "The things plugged into it are of different ages and speeds. The part in each socket that makes the light, called an optic, can speak only three speeds. "
           "Watch what happens to the oldest servers when every socket gets the newest optic.",
    standard="The DS-8820B connects storage and servers of four generations: 16, 32, 64 and 128 gigabits a second. Each optic speaks three of the four. So no single "
             "kind of optic suits everybody, and somebody has to know what is at the other end of each cable.",
    expert="G820-class 128G FC. 128G optics negotiate 128/64/32, 64G optics 64/32/16. Mixed estates need both, per port.")


def speaks(generation: int) -> tuple[int, ...]:
    """The three speeds a part of this generation knows: its own and the two before."""
    return generation, generation // 2, generation // 4


def link(optic: int, card: int) -> int:
    """The speed a cable settles on, or 0 when its ends have none in common."""
    return max(set(speaks(optic)) & set(speaks(card)), default=0)


def count(cables: list[tuple[int, int, int]]) -> dict[int, int]:
    """How many cables run at each speed. ``cables`` are (how many, optic, card)."""
    out = dict.fromkeys((*GENERATIONS, 0), 0)
    for n, optic, card in cables:
        out[link(optic, card)] += n
    return out


def book(cables: list[tuple[int, int, int]]):
    runs = count(cables)
    return ledger("What the 48 cables run at", "cables", [*((f"At {g}G", runs[g]) for g in GENERATIONS), ("Dark", runs[0])], "All cables", "illustrative")


#: The groups on the map: port block, device block, how many.
GROUPS = [("ports-storage", "storage", STORAGE), ("ports-64", "servers-64", SERVERS_64), ("ports-32", "servers-32", SERVERS_32), ("ports-16", "servers-16", SERVERS_16)]
CARDS_THEN = (128, 64, 32, 16)
CARDS_LATER = (128, 64, 32, 128)
_TONE = {128: "on", 64: "second"}


def _step(label: str, when: str, optics: tuple[int, ...], cards: tuple[int, ...], prose: dict[str, str], lit: list[str], hold: int = 3,
          only: tuple[int, ...] = (0, 1, 2, 3), extra: list | None = None) -> dict:
    cables = [(n, o, c) for (_, _, n), o, c in zip(GROUPS, optics, cards)]
    looks, lines = [], []
    for i, ((port, device, n), optic, card) in enumerate(zip(GROUPS, optics, cards)):
        speed = link(optic, card)
        looks.append(look(port, f"{optic}G optics", tone=_TONE[optic], cells=[(_TONE[optic], n)]))
        reading = "dark" if not speed else f"{speed}G" if speed == card else f"{speed}G, half"
        looks.append(look(device, reading, tone="good" if speed == card else "warn"))
        if i in only:
            ends = (device, port) if i == 0 else (port, device)
            lines.append(line(*ends, label=f"{speed}G" if speed else "no light", tone="good" if speed == card else "warn", weight=max(speed, 16) / 128,
                              moving=bool(speed)))
    kinds = set(optics)
    looks += [look(f"optic-{k}", tone=_TONE[k]) for k in sorted(kinds)]
    looks.append(look("shelf", "1 kind" if len(kinds) == 1 else "2 kinds", tone="off" if len(kinds) == 1 else "warn"))
    if len(kinds) == 1:
        k = kinds.pop()
        looks += [look(f"rung-{g}", "" if g in speaks(k) else "out of reach", tone=_TONE[k] if g in speaks(k) else "warn" if g in cards else "off") for g in GENERATIONS]
    runs = count(cables)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, hold=hold, looks=[*looks, *(extra or [])], lines=lines, book=book(cables),
                readouts=[readout("cables that carry light", f"{CABLES - runs[0]} of {CABLES}"), readout("kinds of optic to keep in stock", str(len(set(optics))))])


_ALL = [p for g in GROUPS for p in g[:2]]


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A box with 56 sockets", dict(
            novice="This is a storage switch, a flat box in a rack. It has 56 sockets, and every cable goes in through one. The sockets are empty when the box arrives. "
                   "A small part called an optic is pushed into each one, and the cable is plugged into the optic.",
            standard="The switch is one rack unit tall and has up to 56 ports. It is sold with 24 open and grows in steps of eight. A port does nothing until an "
                     "optic, the small part that turns electricity into light, is pushed into it.",
            expert="1U, 24 to 56 SFP+ ports in PODs of 8."),
             when="Monday, delivery", lit=["ports-storage", "ports-64", "ports-32", "ports-16", "ports-spare"],
             looks=[*(look(p, f"{n} ports") for p, _, n in GROUPS), look("ports-spare", "8 to spare", tone="off", cells=[("off", 8)])]),
        step(L, SETUP, "Forty-eight cables, four ages", dict(
            novice="These things have to be connected. New storage, which is very fast. Servers that are a few years old. And eight laboratory servers from 2016 that "
                   "nobody has dared to replace. The number on each is the fastest speed its own card knows, in gigabits a second.",
            standard="48 cables wait: 8 to new storage at 128 gigabits a second, 16 to servers at 64, 16 to servers at 32 and 8 to laboratory servers from 2016 at 16. Storage "
                     "networks grow like this, because the network outlives what hangs on it.",
            expert="8 × 128G targets; initiators 16 × 64G, 16 × 32G, 8 × 16G."),
             when="Monday, afternoon", lit=[d for _, d, _ in GROUPS],
             looks=[look(d, f"{n} at {c}G", tone="on") for (_, d, n), c in zip(GROUPS, CARDS_THEN)]),
        step(L, SETUP, "What each optic speaks", dict(
            novice="There are two kinds of optic to choose from, and each speaks three speeds. The ladder at the bottom shows them. The blue one covers 16, 32 and 64. The "
                   "yellow one covers 32, 64 and 128. When a cable is plugged in, the two ends agree on the fastest speed that both know.",
            standard="The 64G optic speaks 16, 32 and 64. The 128G optic speaks 32, 64 and 128. Each knows its own speed and the two before it. A cable runs at the "
                     "highest speed that both ends know.",
            expert="64G SFP+: 64/32/16. 128G SFP+: 128/64/32. Highest common rate wins."),
             when="Tuesday, the order", lit=["optic-64", "optic-128", "rung-16", "rung-32", "rung-64", "rung-128"],
             looks=[look("optic-64", tone="second"), look("optic-128", tone="on")]),
        _step("The 64G optic everywhere", "Wednesday", (64,) * 4, CARDS_THEN, dict(
            novice="The careful choice first: the blue optic in every socket. Everything lights up, even the servers from 2016. One thing is disappointing. The new storage "
                   "can do 128 and gets 64, half of what was paid for.",
            standard="With the 64G optic in every port, all 48 cables run. The eight storage ports settle on 64, half their speed, because the optic knows nothing "
                     "faster.",
            expert="All 64G optics: 48 up, 128G targets held to 64G."), lit=[*_ALL, "optic-64", "rung-128"]),
        _step("The 128G optic everywhere", "Thursday", (128,) * 4, CARDS_THEN, dict(
            novice="So all of them are changed for the newest optic. The storage now runs at full speed. The eight old servers have gone dark. Their cards know 16 and two "
                   "slower speeds, and this optic goes no lower than 32. There is no speed both ends know, so no light comes on. Nothing is broken, and changing the "
                   "cable or the optic for another of the same kind won't help.",
            standard="With 128G optics the storage reaches full speed, and eight servers go dark. The optic stops at 32 and their cards start at 16, so the two ends have "
                     "no speed in common. A port like this shows \"no_sync\", and a fresh optic of the same kind changes nothing.",
            expert="All 128G optics: 8 × 16G HBAs in No_Sync; no common rate."), lit=[*_ALL, "optic-128", "rung-16"], hold=5),
        _step("Eight of the older optic go back", "Friday", (128, 128, 128, 64), CARDS_THEN, dict(
            novice="The answer is to put the blue optic back into eight sockets, the ones that lead to the old servers. Now everybody runs as fast as their own card can. The "
                   "price is housekeeping. There are two kinds of optic in the box, someone has to keep a list of which socket has which, and eight sockets of a very "
                   "fast switch run at an eighth of what they could.",
            standard="Eight 64G optics go back in for the eight old servers, and every cable runs at the best speed its card knows. The cost: two kinds in stock, a list "
                     "of which port holds which, and eight ports of a 128G switch at 16.",
            expert="Per-port mix: 40 × 128G, 8 × 64G. Two spares kinds and a port map to maintain."), lit=[*_ALL, "optic-64", "optic-128", "shelf"], hold=4),
        _step("The old servers are replaced", "a year later", (128,) * 4, CARDS_LATER, dict(
            novice="A year later the eight old servers are replaced by new ones, and the blue optics leave with them. Now one kind of optic is right for the whole switch. "
                   "The switch itself is the same as before.",
            standard="The eight servers from 2016 make way for new ones at 128, and their optics are changed with them. From here one kind of optic fits every port.",
            expert="16G HBAs retired; all-128G optics now valid."), lit=[*_ALL, "optic-128"]),
        _step("A slower server reads from fast storage", "the same day", (128,) * 4, CARDS_LATER, dict(
            novice="One last thing that people get wrong. A server at 32 asks the new storage for a file. The storage's cable runs at 128 and the server's own at 32. The server "
                   "gets its file at 32. Fast storage doesn't make an older server faster.",
            standard="A server at 32 reads from storage at 128. Each cable keeps its own speed, and the switch holds the data in between. The server receives no more than "
                     "32, however fast the storage is.",
            expert="Per-link rates are independent; initiator still sees 32G."), lit=["storage", "ports-storage", "ports-32", "servers-32"], only=(0, 2)),
    ])


def _answer(storage: int, old: int, choice: str):
    fixed = SERVERS_32
    newer = CABLES - storage - old - fixed
    optic = {"64": lambda c: 64, "128": lambda c: 128, "each": lambda c: 64 if c == 16 else 128}[choice]
    cables = [(n, optic(c), c) for n, c in ((storage, 128), (newer, 64), (fixed, 32), (old, 16))]
    dark = count(cables)[0]
    if dark:
        said, tone = f"{dark} servers stay dark: this optic stops at 32G and their cards begin at 16G.", "warn"
    elif choice == "64":
        said, tone = f"Every cable carries light, and the {storage} storage ports run at 64G, half of what they can do.", "second"
    elif choice == "each" and old:
        said, tone = f"Every cable runs at its card's best speed. It takes {CABLES - old} of the 128G optics and {old} of the 64G ones, each in the right port.", "good"
    else:
        said, tone = "Every cable runs at its card's best speed, with one kind of optic in the whole switch.", "good"
    return book(cables), said, tone


WHAT_IF = what_if(
    "Order the optics yourself",
    L(novice="Choose how many storage ports and how many old servers there are, and which optics to order. Another 16 servers run at 32, and the rest at 64. Find out when "
             "one kind of optic is enough for everybody.",
      standard="48 cables: your storage ports at 128G, your old servers at 16G, 16 servers at 32G, and the rest at 64G. One kind of optic is right for everybody only "
               "when no 16G server is left.",
      expert="Optic policy against estate mix. All-128G is clean only at zero 16G hosts."),
    [("storage", "Storage ports at 128G", [(str(n), n) for n in (4, 8, 12, 16)], 1),
     ("old", "Servers with 16G cards", [(str(n), n) for n in (0, 4, 8, 12, 16)], 2),
     ("optics", "Optics", [("64G in every port", "64"), ("128G in every port", "128"), ("chosen for each cable", "each")], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Carried by the 128G optic",
    second="Carried by the 64G optic",
    good="Running at its own full speed",
    warn="Half speed, dark or out of reach",
    ledger={"At 128G": "on", "At 64G": "good", "At 32G": "good", "At 16G": "second", "Dark": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert CABLES == 48 and PORTS - CABLES == 8
