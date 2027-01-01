"""One shelf, one server: what is in reach when the server stops, and what brings it back.

The ledger splits 200 TB into what somebody can read, what is whole and out of
reach, and what is lost. The last row stays at 0 all the way.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DRIVES, SERVER_TB, SHELF_TB, TOTAL_TB, WORK_MIN
from .leveling import L

ACT_PHASE = "orphan"
ACT_TITLE = "The server stops, and its shelf is left alone"
INTRO = L(
    novice="When a server runs out of room for drives, you can put a second box beside it that holds nothing but drives. The box does no thinking. A card inside the server does that. So what happens to "
           "the data in the box when the server breaks? Nothing at all. It is whole, and nobody can read it.",
    standard="The MD2424 is a shelf of 24 drives for one server. The RAID card that knows how the data is laid out sits in the server. When the server fails, every drive is healthy and none can be "
             "read, until somebody moves two cables.",
    expert="24-bay SAS JBOD, single host. Host failure means the data is intact and offline until recabled and imported.")


def in_reach(first_up: bool, shelf_on: str | None, imported: bool) -> int:
    """TB that somebody can read. ``shelf_on`` is the server the cables go to: "first", "spare" or None."""
    inside = SERVER_TB if first_up else 0
    shelf = SHELF_TB if (shelf_on == "first" and first_up) or (shelf_on == "spare" and imported) else 0
    return inside + shelf


def book(reach: float, total: float = TOTAL_TB):
    return ledger("Where the data is", "TB", [("In reach", reach), ("Whole, but out of reach", total - reach), ("Lost", 0)], "All the data", "illustrative")


def _step(label: str, when: str, first_up: bool, shelf_on: str, imported: bool, prose: dict[str, str], waited: str, hold: int = 3) -> dict:
    reach = in_reach(first_up, shelf_on, imported)
    shelf_ok = reach >= SHELF_TB
    foreign = shelf_on == "spare" and not imported
    tone = "good" if shelf_ok else "on" if foreign else "second"
    card = f"{shelf_on if shelf_on == 'spare' else 'first'}-card"
    looks = [
        look("first-board", "running" if first_up else "broken", tone="good" if first_up else "warn"),
        look("first-card", "in charge" if first_up and shelf_on == "first" else "no shelf" if first_up else "dark", tone="good" if first_up and shelf_on == "first" else "off"),
        look("first-memory", "empty" if first_up else "last writes", tone="off" if first_up else "warn"),
        look("first-drives", f"{SERVER_TB} TB", tone="good" if first_up else "second", cells=[("good" if first_up else "second", 8)]),
        look("shelf-drives", {"good": f"{SHELF_TB} TB in reach", "on": f"{SHELF_TB} TB foreign", "second": f"{SHELF_TB} TB whole, out of reach"}[tone], tone=tone, cells=[(tone, DRIVES)]),
        look("spare-board", "running", tone="good") if shelf_on == "spare" else look("spare-board", "waiting", tone="off"),
        look("spare-card", "in charge" if imported else "asks first" if foreign else "no shelf", tone="good" if imported else "on" if foreign else "off"),
        look("reach", f"{reach} of {TOTAL_TB} TB", tone="good" if reach == TOTAL_TB else "warn" if reach == 0 else "on", fill=reach / TOTAL_TB),
        look("wait", waited, tone="off" if waited == "none" else "good" if shelf_ok else "warn"),
    ]
    live = shelf_ok or foreign
    lines = [line(card, f"module-{i}", tone=tone if live else "warn", weight=0.6 if live else 0.4, moving=shelf_ok) for i in (1, 2)]
    lit = ["shelf-drives", "module-1", "module-2", "reach", "wait", *(["first-server", "first-board", "first-drives"]),
           *(["first-card"] if shelf_on == "first" else ["spare-server", "spare-card"]), *([] if first_up else ["first-memory"])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(reach),
                readouts=[readout("in reach", f"{reach} TB"), readout("lost", "0 TB"), readout("shelf's data away for", waited)])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A box of drives that does no thinking", dict(
            novice="In the middle is the shelf: 24 drives in a flat box, with two power supplies and two small modules that the cables plug into. It can turn drives on and report a fault. It doesn't know what "
                   "is on them.",
            standard="The MD2424 holds 24 drives, two supplies and two management modules. It has no controller, so it doesn't know how the data is spread over the drives.",
            expert="MD2424: 24 × 2.5-inch, 2 EMMs, 2 PSUs, no RAID."),
             when="Tuesday, 08:00", lit=["shelf", "shelf-drives", "module-1", "module-2", "psu-1", "psu-2"], looks=[look("shelf-drives", "only drives", tone="second", cells=[("second", DRIVES)])]),
        step(L, SETUP, "Two cables to one card", dict(
            novice="Two cables run from the shelf to a card in the server on the left. That card knows how the data is spread out, so that a broken drive can be replaced. On the right stands a second server of "
                   "the same kind. It has the same card, and nothing is plugged into it.",
            standard="Both modules are cabled to the RAID card in one server. Dell allows no second server on the same shelf. A spare with the same kind of card stands beside it, with nothing connected.",
            expert="Both EMMs to one PERC. Single host only. Cold spare with a matching PERC."),
             when="Tuesday, 08:10", lit=["first-server", "first-card", "module-1", "module-2", "spare-server", "spare-card"],
             looks=[look("first-card", "in charge", tone="on"), look("spare-card", "no shelf", tone="off")],
             lines=[line("first-card", f"module-{i}", tone="on", weight=0.6) for i in (1, 2)]),
        _step("An ordinary morning", "Tuesday, 09:00", True, "first", False, dict(
            novice="Everything works. The company's 200 terabytes are all in reach, drawn in green: 180 on the shelf and 20 on drives inside the server itself.",
            standard="All 200 TB can be read: 180 on the shelf and 20 inside the server.", expert="200 TB online: 180 external, 20 internal."), "none"),
        _step("The server dies, and the data is whole", "Tuesday, 12:00", False, "first", False, dict(
            novice="At noon the server's mainboard burns out. Look at the shelf. All its drives still turn, and not one byte is damaged. But the only card that could read them is in a dead server. Blue means "
                   "whole and out of reach, and everything is blue now.",
            standard="The mainboard fails. All 24 drives are healthy, and none can be read, because the card that knows their layout has no server around it. In reach: 0. Lost: 0.",
            expert="Host down. 200 TB intact, 0 online. No second path to the shelf exists."), "just begun", hold=5),
        _step("The cables move, and still nothing", "Tuesday, 12:40", False, "spare", False, dict(
            novice="Somebody has come and moved both cables to the spare server. Its card finds 24 drives that belong to a set it didn't make. It calls them foreign, drawn in yellow, and touches nothing "
                   "until a person has said yes. So there is still no data.",
            standard="Both cables now go to the spare. Its card finds the drives and marks them as foreign, because another card set them up. It waits for a person, and nothing can be read yet.",
            expert="Recabled. Virtual disks show as foreign; not online until imported."), "40 minutes"),
        _step("The spare takes the drives in", "Tuesday, 12:50", False, "spare", True, dict(
            novice="The person tells the card to import the drives. It reads the plan of the data from the drives themselves and takes over. After 50 minutes the shelf's 180 terabytes are back, and nothing had to "
                   "be copied. The 20 inside the broken server still wait for a new mainboard.",
            standard="The drives are imported, and 180 TB are back after 50 minutes with nothing copied or restored. The 20 TB inside the dead server are still out of reach: what was on the shelf came back first.",
            expert="Foreign config imported: 180 TB online at T+50 min, no copy. 20 TB internal still down."), "50 minutes", hold=4),
        _step("The first server comes back", "Friday, 10:00", True, "spare", True, dict(
            novice="On Friday the first server has a new mainboard, and its own 20 terabytes are back. The shelf stays with the other server. One thing is left to do. What the first card had accepted in the last moment before "
                   "noon was still in its memory, so somebody checks the last work of Tuesday morning.",
            standard="A new mainboard brings back the 20 TB, and all 200 are in reach. Writes that the first card had taken and not yet passed on were held in its own memory, and Dell's pages don't say what "
                     "becomes of them after a move. Check the last minutes of work before noon.",
            expert="200 TB online, split over two hosts. Check preserved cache on the original PERC: fate after a foreign import elsewhere is undocumented."), "50 minutes"),
    ])


AFTER_MIN = 120


def _answer(spare: str, arrives: int, shelf_tb: int):
    total = arrives + WORK_MIN
    back = spare == "same" and total <= AFTER_MIN
    made = book(shelf_tb if back else 0)
    if spare == "none":
        return made, "Nothing is in reach. There is no server to move the cables to, so everything waits for the new mainboard.", "off"
    if spare == "older":
        return made, "Nothing is in reach. The spare has an older kind of card, and Dell doesn't support moving drives to an older one.", "off"
    if not shelf_tb:
        return made, "Nothing is in reach. All the data was inside the server, and moving cables doesn't help that.", "off"
    if back:
        inside = TOTAL_TB - shelf_tb
        rest = f" The {inside} TB inside the server still wait." if inside else " Nothing was left inside the server."
        return made, f"After {total} minutes the shelf's {shelf_tb} TB are back.{rest}", "good"
    return made, f"Nothing is in reach yet. The shelf's {shelf_tb} TB will be back {total // 60} hours and {total % 60} minutes after the failure.", "warn"


WHAT_IF = what_if(
    "Two hours after your server dies",
    L(novice="Choose what stands beside the broken server, how long it takes until somebody is there, and how much of the data was on the shelf. The work itself takes 50 minutes. See what can be read two hours "
             "after the failure.",
      standard="What is in reach two hours after the failure? Moving the cables and importing takes 50 minutes, so whoever arrives within 70 minutes makes it, if the right spare is there.",
      expert="Online TB at T+120 min, with 50 min of hands-on work. Needs a PERC of the same generation in the spare."),
    [("spare", "What stands beside it", [("a server with the same kind of card", "same"), ("a server with an older card", "older"), ("no other server", "none")], 0),
     ("arrives", "Somebody is there after", [("5 minutes", 5), ("30 minutes", 30), ("1 hour", 60), ("1 hour 30", 90), ("4 hours", 240), ("a night of 10 hours", 600)], 1),
     ("shelf", "Of the 200 TB, on the shelf", [("none", 0), ("100 TB", 100), ("180 TB", 180), ("all 200 TB", 200)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A card taking the drives in",
    second="Whole, but out of reach",
    good="Running, and the data in reach",
    warn="Broken, or nothing can be read",
    ledger={"In reach": "good", "Whole, but out of reach": "second", "Lost": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
