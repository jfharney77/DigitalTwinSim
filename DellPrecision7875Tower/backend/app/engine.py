"""Seventy-six lanes: who uses them, and what a processor eight times the size does to that.

The ledger splits the lanes Dell brings out to slots and drives into those used
by cards, those used by drives and those not in use. The processor is not in the
rule, and that is the idea.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ALL_LANES, CARD_LIMITS, CPU_LANES, DRIVE_LANES, DRIVES, LARGE, PROCESSORS, SLOTS, SMALL
from .leveling import L

ACT_PHASE = "fill"
ACT_TITLE = "Fill the machine around its smallest processor, then swap in the largest"
MOST_CORES = 96

INTRO = L(
    novice="Inside a big desktop computer there are slots for cards: graphics, video capture, fast networks. Each slot is joined to the processor by fine wires, called lanes. In many machines a small "
           "processor has fewer lanes, so some slots are dead until you buy a bigger one. Here we fill the machine around the smallest processor, and then swap in the largest to see what wakes up.",
    standard="The 7875 takes processors from 12 cores to 96. Fill its slots and drive places around the 12-core, count the lanes in use, and then change it for the 96-core at $10,460 more.",
    expert="Threadripper PRO platform: 128 lanes on every SKU. 76 lanes routed; 12-core against 96-core.")


def lanes(cards: tuple[str, ...], drives: int) -> tuple[int, int, int]:
    """Lanes used by cards, used by drives, and not in use. No processor is asked for."""
    used = sum(SLOTS[c] for c in cards)
    return used, drives * DRIVE_LANES, ALL_LANES - used - drives * DRIVE_LANES


def cards_allowed(count: int, watts: int) -> bool:
    return any(count <= most and watts <= limit for most, limit in CARD_LIMITS)


def work(name: str) -> float:
    """Cores times starting clock: a rough measure of what a job gets that keeps every core busy."""
    cores, _, ghz, _ = PROCESSORS[name]
    return cores * ghz


def book(cards: tuple[str, ...], drives: int):
    a, b, c = lanes(cards, drives)
    return ledger("Where the lanes go", "lanes", [("Used by cards", a), ("Used by drives", b), ("Not in use", c)], "Lanes brought out to slots and drives", "arithmetic")


GPUS = ("slot-2", "slot-5")
CARDS = {"slot-2": "graphics", "slot-5": "graphics", "slot-1": "capture", "slot-4": "network"}
#: A wide graphics card covers the slot below it.
COVERS = {"slot-2": "slot-3", "slot-5": "slot-6"}


def _step(label: str, when: str, cards: tuple[str, ...], drives: int, name: str, prose: dict[str, str], extra: list | None = None, lit: tuple[str, ...] = (), hold: int = 3) -> dict:
    a, b, c = lanes(cards, drives)
    cores, _, _, price = PROCESSORS[name]
    inside, front = min(drives, 2), max(0, drives - 2)
    looks = [look("cpu", f"{cores} cores", cells=[("on", cores), ("off", MOST_CORES - cores)]),
             look("lane-count", f"{a + b} of {ALL_LANES}", cells=[("on", a), ("second", b), ("off", c)]),
             look("price", f"+${price:,}" if price else "$0", tone="warn" if price else "good"),
             look("drives-inside", f"{inside} in", tone="second" if inside else "off", cells=[("second", inside), ("off", 2 - inside)]),
             look("drives-front", f"{front} in", tone="second" if front else "off", cells=[("second", front), ("off", 2 - front)])]
    lines = [line("cpu", "drives-inside", tone="second", weight=inside * DRIVE_LANES / 16)]
    if front:
        lines.append(line("cpu", "drives-front", tone="second", weight=front * DRIVE_LANES / 16))
    covered = {COVERS[g] for g in GPUS if g in cards}
    for s, n in SLOTS.items():
        if s in cards:
            looks.append(look(s, CARDS[s]))
            lines.append(line("cpu", s, tone="on", weight=n / 16))
        else:
            looks.append(look(s, "covered" if s in covered else "empty", tone="off"))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["cpu", "lane-count", *SLOTS, "drives-inside", "drives-front", *lit], looks=looks + (extra or []), lines=lines, hold=hold,
                book=book(cards, drives), readouts=[readout("cores", str(cores)), readout("added for the processor", f"${price:,}"), readout("slots that work", f"{len(SLOTS)} of {len(SLOTS)}")])


def simulate() -> list[IdeaState]:
    full = (*GPUS, "slot-1", "slot-4")
    ratio = work(LARGE) / work(SMALL)
    return number([
        step(L, SETUP, "One processor in the middle", dict(
            novice="This is the main board of a large desktop computer, drawn as blocks. There is one place for a processor. Above and below it are the slots for memory, eight in all.",
            standard="The system board of the 7875, with one processor socket and eight memory slots. Dell sells it with 12, 16, 24, 32, 64 or 96 cores. Here it starts with the smallest.",
            expert="Single-socket Threadripper PRO, 8 channels, 1 DIMM each. Starting on the 7945WX."),
             when="on the bench", lit=["cpu", "memory-a", "memory-b", "supply"],
             looks=[look("cpu", "12 cores", cells=[("on", 12), ("off", MOST_CORES - 12)]), look("memory-a", "4 slots", tone="second"), look("memory-b", "4 slots", tone="second"),
                    look("supply", "1,350 W", tone="second")],
             lines=[line("cpu", "memory-a", tone="second", weight=0.4), line("cpu", "memory-b", tone="second", weight=0.4)]),
        step(L, SETUP, "Wires to every slot", dict(
            novice="On the right are six slots for cards. Each is drawn as long as the number of its lanes: the more lanes, the faster a card can talk to the processor. On the left are the places for four drives.",
            standard="Six slots, drawn as long as their lanes: two of 16, three of 8 and one of 4. A Gen5 lane is twice as fast as a Gen4 one. With four drives at 4 lanes each that makes 76 lanes, all of them wired straight to the processor.",
            expert="16 + 16 + 8 + 8 + 8 + 4 + 4 × 4 = 76 lanes routed, of 128."),
             when="on the bench", lit=["cpu", *SLOTS, "drives-inside", "drives-front", "lane-count"],
             looks=[*[look(s, "Gen5" if s in ("slot-1", "slot-2") else "Gen4", tone="second") for s in SLOTS], look("lane-count", f"{ALL_LANES} lanes", tone="second", cells=[("second", ALL_LANES)])]),
        _step("The smallest processor and one drive", "the first order", (), 1, SMALL, dict(
            novice="The machine as it leaves the shop at its lowest price: 12 cores and one drive. Four lanes are in use. The six slots are empty, and all of them are awake.",
            standard="The 12-core 7945WX and one drive. The drive uses 4 of the 76 lanes. The slots are empty and all six are live.",
            expert="7945WX, one NVMe: 4 of 76 lanes."), lit=("price",)),
        _step("Two graphics cards", "month one", GPUS, 1, SMALL, dict(
            novice="Two big graphics cards go into the two longest slots. Each uses all sixteen lanes of its slot. They are thick, so each also hides the slot next to it.",
            standard="A 300 W graphics card in each x16 slot: 32 lanes more. Each card is two slots thick and covers the one beside it, so slots 3 and 6 can't be reached now.",
            expert="2 × 300 W dual-slot cards in slots 2 and 5: 36 of 76 lanes; slots 3 and 6 blocked.")),
        _step("Capture and network", "month two", full, 1, SMALL, dict(
            novice="A card that records video goes into the first slot, and a card for a fast network into the fourth. Four cards are working now, on the smallest processor Dell sells for this machine.",
            standard="A capture card in slot 1 and a fast network card in slot 4 take 8 lanes each. Four cards run at full width on 12 cores.",
            expert="x8 capture and x8 NIC: 52 of 76 lanes.")),
        _step("Three more drives", "month three", full, DRIVES, SMALL, dict(
            novice="Three more drives go in, two of them in bays at the front that can be reached from outside. Now 64 of the 76 lanes are working. The other 12 lead to the two slots under the thick cards.",
            standard="Two more places are filled at the front and one inside: 64 of 76 lanes in use. The remaining 12 belong to the two covered slots. The machine is full, and the processor is still the 12-core.",
            expert="4 × NVMe: 64 of 76 lanes. Chassis full on 12 cores.")),
        _step("Eight times the cores, the same slots", "the big order", full, DRIVES, LARGE, dict(
            novice="Now the processor is swapped for the largest one, with 96 cores. It costs $10,460 more. Look at the lanes: not one has changed. No slot woke up, because none was asleep.",
            standard="The 12-core is changed for the 96-core at $10,460 more. The ledger doesn't move: 48 lanes to cards, 16 to drives, 12 not in use. Both processors have the same 128 lanes.",
            expert="7945WX to 7995WX, +$10,460: lane map identical."), lit=("price",), hold=5),
        _step("What the money does buy", "a night of rendering", full, DRIVES, LARGE, dict(
            novice=f"The money is not wasted if the work is done by the processor itself, such as drawing the frames of a film overnight. With 96 cores, each a little slower, that goes about {ratio:.0f} times as fast. "
                   "There is also more fast memory on the chip, and it can reach the rest of the memory faster.",
            standard=f"A job that keeps every core busy gets about {ratio:.1f} times as much done, going by Dell's starting clocks of 4.7 and 2.5 GHz. The cache grows from 76 to 480 MB. The small processor also "
                     "reaches less of the memory's speed; no measured figure was found for that.",
            expert=f"≈ {ratio:.1f}× all-core at base clocks, 480 MB cache against 76, and more CCDs for memory bandwidth."),
              extra=[look("memory-a", "faster", tone="good"), look("memory-b", "faster", tone="good")], lit=("memory-a", "memory-b", "price"), hold=4),
    ])


_BUILDS = {"none": (), "one": ("slot-2",), "two": GPUS, "four": (*GPUS, "slot-1", "slot-4")}


def _answer(name: str, build: str, drives: int):
    cards = _BUILDS[build]
    a, b, _ = lanes(cards, drives)
    cores, _, _, price = PROCESSORS[name]
    if name == SMALL:
        return book(cards, drives), f"{a + b} lanes are in use with 12 cores, and all six slots are awake.", "good"
    times = work(name) / work(SMALL)
    return (book(cards, drives), f"{cores} cores for ${price:,} more: about {times:.1f} times the work when every core is busy, and the same {a + b} lanes as with 12 cores.", "on")


WHAT_IF = what_if(
    "Build your own",
    L(novice="Choose cards and drives, then change the processor. Watch the lanes: the cards and drives move them, and the processor never does.",
      standard="Choose cards, drives and a processor. Cards and drives move the ledger. The processor changes the price and the sentence, and never a lane.",
      expert="Lane budget by build; the SKU is not a term in it."),
    [("processor", "Processor", [(f"{PROCESSORS[n][0]} cores", n) for n in PROCESSORS], 0),
     ("cards", "Cards", [("None", "none"), ("One graphics card", "one"), ("Two graphics cards", "two"), ("Two graphics, capture, network", "four")], 3),
     ("drives", "M.2 drives", [(str(n), n) for n in (1, 2, 3, 4)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Cores, and lanes used by cards",
    second="Lanes used by drives, and what is on offer",
    good="Costs nothing more, or is faster",
    warn="What the large processor adds to the price",
    ledger={"Used by cards": "on", "Used by drives": "second", "Not in use": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert ALL_LANES == 76 < CPU_LANES
