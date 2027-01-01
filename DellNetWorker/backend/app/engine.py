"""One night's backup of twenty servers: which road the data takes, and what the node is still needed for.

The ledger splits 40 TB into what goes through the storage node, what goes
straight to the store, what the store already has, and what is not protected.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import NEW_ONE_IN, NIGHT_HOURS, NODE_TB_PER_HOUR, SERVERS, TB_EACH, TOTAL_TB
from .leveling import L

ACT_PHASE = "night"
ACT_TITLE = "One night's backup, by two roads"
INTRO = L(
    novice="Every night a company copies its data to a safe place. For a long time all of it went through one machine in the middle, and that machine became too slow. NetWorker lets each server send its own "
           "data straight to the safe place, and only what is new. So what is the machine in the middle still for? One night somebody switches it off.",
    standard="NetWorker used to carry every backup through a storage node. Now each server sends its new data straight to the store, and the node carries nothing. It still manages the store's devices, "
             "though, so it can't be missed.",
    expert="Client Direct takes the storage node off the data path and leaves it on the control path.")


def roads(behind: int, new_one_in: int = NEW_ONE_IN, node_on: bool = True) -> tuple[float, float, float, float]:
    """TB through the node, straight to the store, already there, and not protected, when ``behind`` servers can't reach the store."""
    if not node_on:
        return 0, 0, 0, TOTAL_TB
    through = behind * TB_EACH
    straight = round((SERVERS - behind) * TB_EACH / new_one_in, 2)
    return through, straight, round(TOTAL_TB - through - straight, 2), 0


def node_hours(through: float) -> float:
    return through / NODE_TB_PER_HOUR


def book(through: float, straight: float, known: float, bare: float):
    return ledger("What becomes of tonight's data", "TB",
                  [("Sent through the storage node", through), ("Sent straight to the store", straight), ("Already in the store, not sent", known), ("Not protected tonight", bare)],
                  "On the twenty servers", "illustrative")


def _step(label: str, when: str, behind: int, node_on: bool, prose: dict[str, str], says: str, hold: int = 3) -> dict:
    through, straight, known, bare = roads(behind, node_on=node_on)
    hours = node_hours(through)
    late = hours > NIGHT_HOURS
    blue, yellow = round(through), round(straight)
    looks = [
        look("servers", "no copy tonight" if bare else f"{TOTAL_TB} TB to protect", tone="warn" if bare else "on",
             cells=[("warn", SERVERS)] if bare else [("second", behind), ("on", SERVERS - behind)]),
        look("node", "switched off" if not node_on else f"{through:g} TB, {hours:g} hours" if through else "0 TB, only orders", tone="off" if not node_on else "warn" if late else "second"),
        look("sieve", f"lets {straight:g} TB through" if straight else "not used", tone="on" if straight else "off"),
        look("store", "only last night's copies" if bare else f"tonight's {TOTAL_TB} TB are safe", tone="warn" if bare else "good",
             cells=[("good", TOTAL_TB)] if bare else [("good", TOTAL_TB - blue - yellow), ("on", yellow), ("second", blue)]),
        look("director", says, tone="warn" if bare or 0 < behind < SERVERS else "second"),
        look("bare", f"{bare:g} of {TOTAL_TB} TB", tone="warn" if bare else "good", fill=bare / TOTAL_TB),
    ]
    lines = []
    if node_on:
        lines += [line("director", "node", tone="second", weight=0.1), line("node", "store", "" if through else "orders", tone="second", weight=0.1 + 0.9 * through / TOTAL_TB)]
    if through:
        lines.append(line("servers", "node", f"{through:g} TB", tone="second", weight=0.1 + 0.9 * through / TOTAL_TB))
    if straight:
        lines += [line("servers", "sieve", tone="on", weight=0.5), line("sieve", "store", f"{straight:g} TB", tone="on", weight=0.25)]
    lit = ["servers", "store", "node", "bare", "director", *(["sieve"] if straight else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(through, straight, known, bare),
                readouts=[readout("data through the node", f"{through:g} TB"), readout("the node is busy for", f"{hours:g} hours"), readout("not protected", f"{bare:g} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Twenty servers and one safe place", dict(
            novice="At the bottom are twenty servers, one square for each, and each holds two terabytes of the company's data. At the top is the store: a machine that keeps the copies. One square in it is one "
                   "terabyte. Every night the store has to end up with a copy of everything.",
            standard="Twenty servers with 2 TB each, 40 TB in all, and a store that keeps their copies. The store saves any piece of data only once, however often it comes by.",
            expert="20 clients × 2 TB. Target: Data Domain with DD Boost."),
             when="Monday, 18:00", lit=["servers", "store"], looks=[look("servers", "2 TB each", tone="on", cells=[("on", SERVERS)]), look("store", "room for copies", tone="good")]),
        step(L, SETUP, "The list, and the machine in the middle", dict(
            novice="The NetWorker server on the left keeps the list of what was saved and when, and it gives the orders. Beside it is the storage node. It is in charge of the store: it knows which shelf is open and what "
                   "may be written where.",
            standard="The NetWorker server starts the backups and keeps the index. The storage node manages the devices on the store that the servers write to.",
            expert="NetWorker server: schedules, index. Storage node: owns the DD Boost devices."),
             when="Monday, 18:10", lit=["director", "node", "store"],
             looks=[look("director", "gives orders", tone="second"), look("node", "runs the devices", tone="second")],
             lines=[line("director", "node", tone="second", weight=0.1), line("node", "store", "orders", tone="second", weight=0.1)]),
        _step("The old way, through the middle", "Monday, 22:00", SERVERS, True, dict(
            novice="This is how it was done for years. All twenty servers send everything to the machine in the middle, and it passes it on, drawn in blue. It manages two terabytes an hour. Forty terabytes take "
                   "it twenty hours, and by then the next evening has come.",
            standard="Every server sends its 2 TB through the storage node. At 2 TB an hour the 40 TB take 20 hours, and the night has 8.",
            expert="Traditional path: 40 TB via one node at 2 TB/h, 20 h."), "gives orders"),
        _step("Each server sends its own", "Tuesday, 22:00", 0, True, dict(
            novice="Now each server asks the store which pieces it has already, and drops those. What is left is a twentieth: 0.1 terabytes from each server. They all send it straight to the store at the same time, drawn "
                   "in yellow. The machine in the middle carries nothing. Only a thin line is left to it, for orders.",
            standard="With Client Direct each server drops what the store already has and sends the remaining 0.1 TB straight there. That is 2 TB in all, and 38 stay where they are. No data goes through the node. "
                     "It only manages the devices.",
            expert="Client Direct: 2 TB on the wire, 38 TB deduplicated at source, 0 TB via the node."), "gives orders", hold=4),
        _step("Two servers take the old road", "Wednesday, 22:00", 2, True, dict(
            novice="On Wednesday two servers have been moved behind a new firewall, and they can't reach the store any more. They are drawn in blue. NetWorker sends them through the middle again, by itself, and their copy "
                   "is made. It writes a line about it in its log. Somebody has to read that.",
            standard="A firewall now stands between two of the servers and the store. They fall back to the node by themselves and send their full 4 TB through it. The backup succeeds, and the only sign is a line in "
                     "the log on the NetWorker server.",
            expert="Two clients lose the DD ports: automatic fallback, 4 TB via the node. Logged in daemon.raw as traditional save."), "2 lines in the log"),
        _step("The node is switched off", "Thursday, 22:00", 0, False, dict(
            novice="The firewall has been put right, and the machine in the middle carried nothing last night. So somebody saves its power and switches it off. That evening not one backup starts. The road to the store is free, "
                   "but nobody is there to open it. All forty terabytes go without a copy tonight. The store still has the "
                   "ones from last night, in green, and they get older by the hour.",
            standard="The node carried no data, so somebody switches it off. Now nothing manages the devices on the store, and no new backup can start: 40 TB without a copy from tonight. It was off the road "
                     "of the data, and still on the road of the orders. The store holds last night's copies and nothing newer.",
            expert="Node down: no device management, no new saves. 0 TB of data path, 100% of the control path."), "no device", hold=5),
        _step("The node is back", "Friday, 22:00", 0, True, dict(
            novice="The machine is switched on again, and everything works as on Tuesday. The better answer is a second one beside it, so that one may fail. And there is a price you don't see in the picture: the twenty "
                   "servers now do the work of comparing and dropping, which costs them some of their own strength every night.",
            standard="With the node back, 2 TB go straight and 38 stay. A second node would let one fail. The other cost isn't in the ledger: finding what the store already has now takes processor time on all twenty "
                     "servers.",
            expert="Node restored. Mitigate with a second storage node. Source-side dedupe cost sits on client CPU."), "gives orders"),
    ])



def _answer(behind: int, new_one_in: int, node_on: bool):
    through, straight, known, bare = roads(behind, new_one_in, node_on)
    made = book(through, straight, known, bare)
    if not node_on:
        return made, "No backup starts. Whichever road the data would have taken, nothing manages the devices on the store.", "warn"
    hours = node_hours(through)
    if not through:
        return made, f"The node carries nothing, and {straight:g} TB go straight to the store. Now try switching the node off.", "good"
    busy = f"The node carries {through:g} TB and needs {hours:g} hours."
    if hours > NIGHT_HOURS:
        return made, f"{busy} That is longer than the night, which has {NIGHT_HOURS}.", "warn"
    return made, f"{busy} That fits into a night of {NIGHT_HOURS}, and the other {SERVERS - behind} servers send {straight:g} TB straight.", "good"


WHAT_IF = what_if(
    "Run your own night",
    L(novice="Choose how many servers can't reach the store, how much of the data is new and whether the machine in the middle is on. Find out how many servers it can carry in one night, and then switch it off.",
      standard="Choose how many servers have to go through the node, how much is new and whether the node is on. Eight servers fill its night. Switched off, it stops all twenty, even when it had carried nothing.",
      expert="Node throughput bound at 8 fallback clients; control-path dependency at any count."),
    [("behind", "Servers that can't reach the store", [(str(n), n) for n in (0, 2, 5, 8, 10, 20)], 1),
     ("share", "New since last night", [("one part in twenty", 20), ("one part in ten", 10), ("a quarter", 4), ("all of it, as on the first night", 1)], 0),
     ("node", "The storage node", [("on", True), ("switched off", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="New data, sent straight to the store",
    second="Orders, or data through the storage node",
    good="Safe in the store",
    warn="Overloaded, or not protected",
    ledger={"Sent through the storage node": "second", "Sent straight to the store": "on", "Already in the store, not sent": "good", "Not protected tonight": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
