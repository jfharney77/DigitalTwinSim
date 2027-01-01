"""Forty-eight places in a building, and what each of them gets out of the cable in its wall.

The ledger counts places: full speed on the old cable, slower on the old cable,
or on a new cable. The three always add to forty-eight.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPPER_MAX_W, COPPER_W, EXTRA_KWH_A_YEAR, EXTRA_W, FIBRE_W, PORTS, REACH_10G, STORAGE_MACHINES, WALLS
from .leveling import L

ACT_PHASE = "cabling"
ACT_TITLE = "Ten gigabits for 48 places, out of the walls as they are"
INTRO = L(
    novice="An office wants its network ten times faster. The usual way is glass fibre, and that means new cables in every wall. This switch gets the same speed out of the copper cables that are already there. "
           "Watch how many of 48 places get the full speed without any drilling, and what the switch charges for it in electricity.",
    standard="The S4348T-ON has 48 ports of 10 Gb/s for ordinary copper cable. It uses what is already in the walls, as far as the quality of the cable allows, and draws nearly twice as much power as the fibre model.",
    expert="48 × 10GBASE-T, 6 × 100G. Reuses installed Cat 6A and short Cat 6 at +103 W typical over the SFP+ sibling.")


def full_speed(kind: str, metres: float) -> bool:
    """Whether a cable carries ten gigabits over its length."""
    return metres <= REACH_10G[kind]


def places(good: int, *, with_socket: float = 1.0, renewed: int = 0) -> tuple[int, int, int]:
    """Full speed, slower, new cable. ``good`` old cables could carry full speed;
    ``with_socket`` is the share of those with a computer that can take it."""
    fast = int(good * with_socket)
    return fast, PORTS - fast - renewed, renewed


GOOD = sum(n for kind, metres, n in WALLS if full_speed(kind, metres))


def book(fast: int, slower: int, new: int):
    return ledger("How the 48 places are connected", "places",
                  [("Full speed on the old cable", fast), ("Slower on the old cable", slower), ("On a new cable", new)], "Places in the building", "illustrative")


def _step(label: str, when: str, prose: dict[str, str], cat6a: tuple[int, int], cat6: tuple[int, int], cat5e: int, new: int, *, copper: bool = True, to_fibre: int = 0, hold: int = 3) -> dict:
    """``cat6a`` and ``cat6`` are (full speed, slower); ``cat5e`` is slower only. What is left of a bundle lies unused."""
    fast, slower = cat6a[0] + cat6[0], cat6a[1] + cat6[1] + cat5e
    bundles = [("cat6a", 30, *cat6a), ("cat6", 12, *cat6), ("cat5e", 6, 0, cat5e)]
    looks, lines = [], []
    for name, all_, f, s in bundles:
        text = "unused" if not f + s else (f"{f} full speed" if f else "slower") if name != "cat6" else f"{f} full, {s} slow"
        looks.append(look(name, text, tone="off" if not f + s else "good" if f else "second", cells=[("good", f), ("second", s), ("off", all_ - f - s)]))
        if f + s:
            lines.append(line(name, "copper-switch", tone="good" if f else "second", weight=(f + s) / PORTS))
    looks += [
        look("new-cables", f"{new} new" if new else "none pulled", tone="warn" if new else "good", cells=[("warn", new)]),
        look("plugs", tone="on" if copper else "off", cells=[("good", fast), ("second", slower), ("warn", new - to_fibre)] if copper else []),
        look("uplinks", tone="on" if copper else "off", cells=[("on", 6)] if copper else []),
        look("chips", "hard at work, all day" if copper else "not bought", tone="on" if copper else "off"),
        look("copper-meter", f"{COPPER_W} W" if copper else "0 W", tone="on" if copper else "off", fill=COPPER_W / COPPER_MAX_W if copper else 0),
        look("fibre-switch", f"{to_fibre} places" if to_fibre else "not bought", tone="warn" if to_fibre else "off"),
        look("fibre-meter", (f"{FIBRE_W} W" if not copper else "comes on top") if to_fibre else f"{FIBRE_W} W", tone="warn" if to_fibre and copper else "on" if to_fibre else "off",
             fill=None if to_fibre and copper else FIBRE_W / COPPER_MAX_W),
    ]
    if to_fibre:
        lines.append(line("new-cables", "fibre-switch", tone="warn", weight=to_fibre / PORTS))
    if new > to_fibre:
        lines.append(line("new-cables", "copper-switch", tone="warn", weight=(new - to_fibre) / PORTS))
    lit = [*(name for name, _, f, s in bundles if f + s), *(["new-cables"] if new else []), *(["copper-switch", "plugs", "chips", "copper-meter"] if copper else []), *(["fibre-switch", "fibre-meter"] if to_fibre else [])]
    watts = COPPER_W if copper else FIBRE_W
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(fast, slower, new),
                readouts=[readout("the copper switch draws" if copper else "the fibre switch draws", f"{watts} W"), readout("cables to be pulled", str(new))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "What lies in the walls", dict(
            novice="From a cupboard on the ground floor 48 copper cables run through the walls to 48 desks and machines. They were paid for years ago. They aren't all alike: thirty are of a very good kind, twelve of a "
                   "middling one, and six are old.",
            standard="48 copper cables, installed over the years: 30 of Cat 6A, 12 of Cat 6 and 6 of Cat 5e. Category, or Cat, is the grade of a cable, and it says how fast a signal it is made for.",
            expert="Installed plant: 30 × Cat 6A, 12 × Cat 6, 6 × Cat 5e."),
             when="before anything is bought", lit=["cat6a", "cat6", "cat5e"],
             looks=[look("cat6a", "30 cables", cells=[("on", 30)]), look("cat6", "12 cables", cells=[("on", 12)]), look("cat5e", "6 cables", cells=[("on", 6)])]),
        step(L, SETUP, "A chip behind every plug", dict(
            novice="At ten gigabits a second the signal comes out of a copper cable as a whisper among its own echoes. So behind every plug sits a chip that does nothing but listen and calculate. It takes electricity, all day, "
                   "at each of the 48 plugs. The longer the cable, the harder it works.",
            standard="Ten gigabits over copper need heavy signal processing at both ends: four pairs of wires, each used in both directions at once, with echoes and crosstalk to be calculated away. A cable maker gives 1.5 to 4 W for each port, "
                     "depending on the distance, against less than 1 W for a fibre-type port.",
            expert="10GBASE-T PHYs: echo and crosstalk cancellation on four duplex pairs, 1.5 to 4 W a port by reach, against under 1 W for SFP+."),
             when="inside the switch", lit=["copper-switch", "plugs", "chips"], looks=[look("plugs", cells=[("on", PORTS)]), look("chips", "one for each plug")]),
        _step("The fibre switch, and 48 new cables", "first offer", dict(
            novice=f"The usual advice is the fibre switch. It is quick and cool, and it draws only {FIBRE_W} watts. But it can't use a single cable that is in the walls. All 48 places need a new one, and somebody has to drill.",
            standard=f"The sister model with fibre ports draws {FIBRE_W} W in ordinary use. None of the 48 copper cables fits it, so every place needs new fibre and new parts at both ends.",
            expert=f"S4348F-ON: {FIBRE_W} W typical, 48 new fibre runs."), (0, 0), (0, 0), 0, 48, copper=False, to_fibre=48),
        _step("The copper switch, and no new cable", "second offer", dict(
            novice=f"The copper switch takes the cables as they are. The thirty good ones and the six shorter middling ones carry the full speed, in green. The other twelve run slower, in blue. Nobody has drilled a hole. The price is on the "
                   f"meter: {COPPER_W} watts.",
            standard=f"All 48 old cables are plugged in. Thirty of Cat 6A and the six of Cat 6 that are shorter than 55 m carry ten gigabits. The six longer ones and the six of Cat 5e fall back to a lower speed. The switch draws {COPPER_W} W, "
                     f"which is {EXTRA_W} W more than the fibre model, in every hour of the year.",
            expert=f"36 at 10G, 12 fall back, no cabling work. {COPPER_W} W typical, +{EXTRA_W} W."), (30, 0), (6, 6), 6, 0, hold=5),
        _step("Half of the computers can't take it", "the first morning", dict(
            novice="Then somebody looks at the computers. A cable has two ends, and half of the 36 fast ones end at a computer whose own socket is slower. Those places stay slower until the computer is replaced.",
            standard="Of the 36 fast cables 18 end at a computer without a ten-gigabit socket. The two ends agree on the best speed both can do, so these places run slower for now.",
            expert="18 of 36 capable links negotiate down at the client NIC."), (15, 15), (3, 9), 6, 0, hold=4),
        _step("New computers, and six new cables", "a year later", dict(
            novice="A year on, those computers have been replaced anyway. The six oldest cables are swapped too, which is a small job. Now 36 places run at full speed on the old copper and six on new copper. Six long middling cables stay slower.",
            standard="The slow computers have been replaced, and the six Cat 5e cables with them. That leaves the six long runs of Cat 6. Half a dozen cables had to be pulled, not four dozen.",
            expert="Client refresh plus 6 re-pulled runs: 36 + 6 at 10G, 6 long Cat 6 still down-rated."), (30, 0), (6, 6), 0, 6, hold=3),
        _step("Four machines leave for fibre", "and the storage", dict(
            novice="Four storage machines ask thousands of small questions one after the other, and each has to wait for the listening and calculating at both ends. For them even millionths of a second add up, so they move to a fibre switch with new "
                   "cables. That switch draws power of its own.",
            standard="A copper link adds about 2.6 microseconds and a fibre-type link about 0.3, by a cable maker's figures from 2013. Four storage machines feel that, and they move to a fibre switch. It comes on top, with its own watts.",
            expert="PHY latency, 2.6 against 0.3 µs a link: four storage hosts move to SFP+."), (26, 0), (6, 6), 0, 6 + STORAGE_MACHINES, to_fibre=STORAGE_MACHINES, hold=3),
    ])


def _answer(good: int, with_socket: float, plan: str):
    if plan == "fibre":
        return book(0, 0, PORTS), f"All {PORTS} places need a new cable, and the switch draws {FIBRE_W} W.", "warn"
    renewed = PORTS - good if plan == "worst" else 0
    fast, slower, new = places(good, with_socket=with_socket, renewed=renewed)
    pulled = f"{new} new cables are pulled" if new else "no cable is pulled"
    at = "place runs" if fast == 1 else "places run"
    said = f"{fast} {at} at full speed on the old copper, {pulled}, and the switch draws {EXTRA_W} W more than the fibre one."
    return book(fast, slower, new), said, "good" if fast >= PORTS / 2 else "warn"


WHAT_IF = what_if(
    "Your own walls",
    L(novice="Choose what lies in the walls, how many of the computers can take ten gigabits, and which way you go. The electricity is the same whether the copper switch gives you 48 fast places or none, so look at what you get for it.",
      standard=f"Choose the cables in the walls, the computers at the end and the plan. The copper switch costs its {EXTRA_W} W extra whatever comes out, so it pays only where the first row is long.",
      expert="Installed plant, client NICs and strategy. The PHY power is a fixed cost, the reused runs are the return."),
    [("walls", "In the walls", [("mostly good copper", GOOD), ("all Cat 6A", PORTS), ("half good, half old", PORTS // 2), ("only old Cat 5e", 0)], 0),
     ("sockets", "Computers that can take 10 Gb/s", [("all", 1.0), ("half", 0.5), ("one in four", 0.25)], 0),
     ("plan", "What you buy", [("copper switch, old cables", "copper"), ("copper switch, replace the bad cables", "worst"), ("fibre switch, new cables", "fibre")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A switch at work, or cables not yet in use",
    second="An old cable, slower than it could be",
    good="An old cable at full speed",
    warn="A new cable, and where it goes",
    off="Unused, or not bought",
    ledger={"Full speed on the old cable": "good", "Slower on the old cable": "second", "On a new cable": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert round(EXTRA_KWH_A_YEAR) == 902
