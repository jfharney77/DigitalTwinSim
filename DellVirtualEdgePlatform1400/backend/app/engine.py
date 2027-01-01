"""Sixteen cores, and which program sits on each of them.

The ledger splits the cores between three programs and the free ones. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ATTACK, CORES, FASTER, FIREWALL, QUIET, SIZES, WAY
from .leveling import L

ACT_PHASE = "load"
ACT_TITLE = "Fill sixteen seats with programs"
INTRO = L(
    novice="A shop has a cupboard with three network devices. This small box takes the place of all three. It is a computer with network sockets, and what it does depends on the program "
           "that was loaded into it. A new one can be sent down the line. But all of them have to live on the same sixteen cores, the parts of a processor that do the work.",
    standard="The Virtual Edge Platform 1400 is a small computer with network sockets that becomes a router or a firewall by loading a program. Up to 16 cores carry all of "
             "them together, and on a bad day one can take from the others.",
    expert="uCPE: up to 16 Atom cores hosting several VNFs. Remote deployment, shared fate on CPU.")

NAMES = ("way", "firewall", "faster")
TONES = ("second", "on", "good")
Three = tuple[float, float, float]


def share(cores: int, wants: Three, fixed: bool) -> Three:
    """Cores each of the three programs gets.

    Shared by need, the firewall goes first and the other two divide what is left in
    proportion to their wishes. With fixed shares nobody gets more than its quiet-day
    part, scaled down if the box is smaller than all three parts together.
    """
    way, fire, fast = wants
    if fixed:
        scale = min(1.0, cores / sum(QUIET))
        a, b, c = (round(min(w, q * scale), 1) for w, q in zip(wants, QUIET))
        return a, b, c
    got = min(fire, cores)
    left, rest = cores - got, way + fast
    if rest <= left:
        return way, got, fast
    first = round(left * way / rest, 1)
    return first, got, round(left - first, 1)


def free(cores: int, got: Three) -> float:
    return round(cores - sum(got), 1)


def _n(value: float) -> str:
    return f"{value:g}"


def book(cores: int, got: Three):
    return ledger("Who sits on the cores", "cores",
                  [("Way to head office", got[0]), ("Firewall", got[1]), ("Faster line", got[2]), ("Free", free(cores, got))],
                  "Cores in the box", "arithmetic")


def _step(label: str, when: str, wants: tuple[int, int, int], prose: dict[str, str], office: str, *, fixed: bool = False, arriving: int | None = None,
          attack: bool = False, hold: int = 3) -> dict:
    got = share(CORES, wants, fixed)
    a, b, c = (int(g) for g in got)
    asked = sum(wants)
    short = [w > g for w, g in zip(wants, got)]
    programs = [look(name, f"{_n(g)} of {w} cores" if w else "not loaded", tone="off" if not w else "warn" if s else tone, fill=g / w if w else 0)
                for name, g, w, s, tone in zip(NAMES, got, wants, short, TONES)]
    old = [look(f"old-{name}", "unplugged" if w else "still in use", tone="off" if w else tone) for name, w, tone in zip(NAMES, wants, TONES)]
    sent = [line("office", "sockets", tone=TONES[arriving], weight=0.45), line("sockets", "layer", tone=TONES[arriving], weight=0.45),
            line("layer", "cores", tone=TONES[arriving], weight=0.45)] if arriving else []
    crowd = [line("crowd", "sockets", tone="warn", weight=0.9)] if attack else []
    joined = [line("sockets", "office", tone="second", weight=0.3 * got[0] / WAY)] if wants[0] and not arriving else []
    return step(
        L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(CORES, got),
        lit=["cores", "trips", *(n for n, w in zip(NAMES, wants) if w), *(["office", "sockets"] if wants[0] else []), *(["layer"] if arriving or attack else []),
             *(["crowd"] if attack else []), *(["asked"] if asked else [])],
        looks=[look("cores", "nobody yet" if not asked else f"{_n(free(CORES, got))} free", tone="warn" if asked > CORES and not fixed else "on",
                    cells=[("second", a), ("on", b), ("good", c)]),
               *programs, *old, look("trips", "1 trip", tone="on"), look("office", office, tone="second" if wants[0] else "off"),
               look("layer", "fixed shares" if fixed else "by need", tone="on" if arriving or attack else "off"),
               look("crowd", "pushing in" if attack else "quiet", tone="warn" if attack else "off"),
               look("asked", f"{asked} of {CORES}", tone="warn" if asked > CORES else "on" if asked else "off", fill=min(1, asked / CORES))],
        lines=[*(line("cores", n, tone=t, weight=g / CORES) for n, t, g in zip(NAMES, TONES, got) if g), *sent, *crowd, *joined],
        readouts=[readout("cores asked for", f"{asked} of {CORES}"), readout("trips to the shop", "1")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Three devices in a cupboard", dict(
            novice="This is a shop's network cupboard. One device finds the way to head office. One keeps strangers out. One makes the slow line seem faster. Each came from a different "
                   "firm, and each time one is added or replaced somebody drives there.",
            standard="Three devices in a shop: a router for the way to head office, a firewall that keeps strangers out, and one that makes the slow line seem faster. "
                     "Every change means a visit.",
            expert="Branch closet: router, firewall, WAN optimiser. Each change is a truck roll."),
             when="last winter", lit=["cupboard", "old-way", "old-firewall", "old-faster"],
             looks=[look("old-way", "in use", tone="second"), look("old-firewall", "in use", tone="on"), look("old-faster", "in use", tone="good")]),
        step(L, SETUP, "A box with no trade of its own", dict(
            novice="In the middle is the new box, about as big as a hardback book. It has network sockets like the old devices, but no fixed job. Inside is a processor with "
                   "sixteen cores. Think of sixteen seats: a program needs some of them to do its work.",
            standard="The new box is a small computer with eight network sockets and 16 cores, drawn as seats. A sharing program decides which of the loaded programs sits on which.",
            expert="VEP1485: 16 cores, 6 x 1G and 2 x 10G, a hypervisor above."),
             when="on the desk", lit=["cores", "layer", "sockets"], looks=[look("cores", "16 seats"), look("layer", "shares them"), look("sockets", "8 sockets")]),
        _step("Plugged in, and nothing yet", "Monday, 09:00", (0, 0, 0), dict(
            novice="Somebody drives to the shop once and plugs the box in. It hums and does nothing. All sixteen seats are empty, and the three old devices are still at work.",
            standard="One trip to the shop, one plug. No program runs yet, so all 16 cores are free and the old devices carry on.",
            expert="On site, powered, no VNF running. 16 cores idle."), "waiting"),
        _step("The first program finds head office", "Monday, 09:20", (WAY, 0, 0), dict(
            novice="The first program was put on the box in the factory. Now it starts and takes four seats, in blue. It finds the way to head office, so the old router can go. "
                   "In spring the shop will also need a new firewall.",
            standard="The routing program was loaded in the factory. It takes four cores, in blue, and connects the shop with head office. The old router is unplugged.",
            expert="Factory-loaded SD-WAN VNF up on four cores. Branch reachable."), "connected"),
        _step("A firewall arrives through the cable", "in March", (WAY, FIREWALL, 0), dict(
            novice="Head office sends a firewall. It isn't a device in a parcel. It is a program, and it comes down the same line that the shop uses for its work. It sits down on six "
                   "seats, in yellow, and starts to keep strangers out. Nobody has driven anywhere.",
            standard="Head office sends the firewall down the line as a program. It takes six cores, in yellow, and the old device is unplugged. The number of trips to the shop is still one.",
            expert="Firewall VNF deployed over the WAN onto six cores. Still one site visit."), "sends a firewall", arriving=1, hold=5),
        _step("The third program follows", "in April", (WAY, FIREWALL, FASTER), dict(
            novice="In April comes the program that makes the line seem faster, in green, on four seats. The cupboard is empty now. Fourteen seats are taken and two are free.",
            standard="The third program takes four cores, in green. All three devices are gone, and 14 of 16 cores are in use.",
            expert="WAN optimisation VNF, four cores. 14 of 16 committed."), "sends the third", arriving=2),
        _step("An attack, and the firewall takes more", "a Friday in June", (WAY, ATTACK, FASTER), dict(
            novice="A crowd pushes at the door: somebody floods the shop with false traffic. The firewall needs ten seats to check it all. Only two were free, so two more come from the "
                   "neighbours. The way to head office and the faster line now do a quarter less, though nobody attacked them.",
            standard="The firewall wants 10 cores, and with the others that makes 18 of 16. It gets its 10. The other two drop from four to three each and do about a quarter less. "
                     "Three separate devices couldn't have done that to one another.",
            expert="Demand 18 on 16. Firewall takes 10; routing and optimisation fall to three each, 75%. A noisy neighbour."), "slow", attack=True, hold=4),
        _step("The same attack with fixed shares", "a Friday in July", (WAY, ATTACK, FASTER), dict(
            novice="The shop has learned from it. Each program now has its own seats, and nobody may take more. In the next attack the way to head office stays fast. But the firewall must "
                   "manage with six seats where it wants ten, while two seats stay empty beside it.",
            standard="With fixed shares nobody can take a neighbour's cores. Head office stays fast. The price: the firewall has 6 of the 10 cores it wants, and two "
                     "stay free that it isn't allowed to use.",
            expert="Pinned 4/6/4: neighbours isolated, firewall at 60% of demand, two cores stranded."), "connected", fixed=True, attack=True, hold=4),
    ])


def _answer(cores: int, wish: int, fixed: bool):
    wants = (WAY, wish, FASTER)
    got = share(cores, wants, fixed)
    pct = [round(100 * g / w) for g, w in zip(got, wants)]
    if min(pct) >= 100:
        said, tone = f"The three want {sum(wants)} cores, and everyone gets what they want. {_n(free(cores, got))} of {cores} stay free.", "good"
    elif fixed and cores < sum(QUIET):
        said, tone = f"This box is too small for three programs: even the fixed shares give the way to head office only {pct[0]}% of what it needs.", "warn"
    elif fixed:
        said, tone = f"The firewall is held at {_n(got[1])} of the {wish} cores it wants. The other two lose nothing.", "warn"
    elif pct[0] <= 0:
        said, tone = "The firewall takes every core, and the other two programs stand still.", "warn"
    else:
        said, tone = f"The firewall gets {_n(got[1])} of {wish} cores, and the other two run at {pct[0]}% of what they need.", "warn"
    return book(cores, got), said, tone


WHAT_IF = what_if(
    "Make it crowded",
    L(novice="Choose a box, how much the firewall wants, and how the seats are shared. Look for the point where the firewall's wish begins to hurt the others.",
      standard="The way to head office and the faster line want four cores each. On 16 cores the firewall can have 8 before anyone suffers.",
      expert="Routing 4, optimisation 4, firewall variable. Contention on 16 cores starts above 8."),
    [("cores", "The box", [(f"{n} cores", n) for n in SIZES], 2),
     ("wish", "The firewall wants", [(f"{n} cores", n) for n in (2, 4, 6, 8, 10, 12, 14)], 4),
     ("fixed", "The cores are shared", [("by need, firewall first", False), ("in fixed shares", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The firewall, or the box itself",
    second="The way to head office",
    good="The program for a faster line",
    warn="An attack, or too few cores for everybody",
    off="Not loaded, unplugged or quiet",
    ledger={"Way to head office": "second", "Firewall": "on", "Faster line": "good", "Free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
