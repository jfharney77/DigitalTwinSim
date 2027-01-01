"""1,000 TB of disks: what the arrays know about them, and what only the servers know.

The ledger splits the disks into protection, space nobody has been given, space
given away and still empty, and space with something written on it. It adds to
1,000 TB on every step.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DEPARTMENTS, DISKS, HANDED_BACK, PRICE_PER_TB, PROTECTION, QUIET
from .leveling import L

ACT_PHASE = "both-ends"
ACT_TITLE = "Ask both ends about the same terabyte"
INTRO = L(
    novice="A company keeps its data in large cabinets of drives and hands out pieces of them to its departments. The cabinet knows what it gave away. The department knows what "
           "it uses. Nobody has both numbers. Follow a program that asks both.",
    standard="A storage array knows how much it has handed out, and a server knows how full its disks are. Storage Resource Manager asks both and lays the answers side by "
             "side. See what it finds, and what it can't know.",
    expert="Allocated against used: SRM joins array and host views, then reclaim and chargeback act on the gap.")

#: TB of disk in one square of the map.
SQUARE = 10
Shares = dict[str, tuple[int, int]]


def handed_out(shares: Shares) -> int:
    return sum(h for h, _ in shares.values())


def written(shares: Shares) -> int:
    return sum(w for _, w in shares.values())


def disks(shares: Shares, servers_asked: bool = True) -> tuple[int, int, int, int]:
    """Protection, free, handed out and empty, written. Unasked, everything handed out counts as written."""
    out, used = handed_out(shares), written(shares)
    if not servers_asked:
        used = out
    return PROTECTION, DISKS - PROTECTION - out, out - used, used


def less(shares: Shares, taken: dict[str, int]) -> Shares:
    """The same departments with some empty space taken back, or given again when the number is negative."""
    after = {k: (h - taken.get(k, 0), w) for k, (h, w) in shares.items()}
    assert all(h >= w for h, w in after.values()), "only empty space can be taken back"
    return after


def bill(terabytes: int) -> int:
    """Dollars a month. It goes by what was handed out, so an empty terabyte costs as much as a full one."""
    return terabytes * PRICE_PER_TB


AT_FIRST: Shares = dict(DEPARTMENTS)
QUIET_VOLUMES = {"finance": 20, "old-project": 40}
AFTER_TAKING = less(AT_FIRST, QUIET_VOLUMES)
AFTER_BILLS = less(AFTER_TAKING, HANDED_BACK)
AT_YEARS_END = less(AFTER_BILLS, {"finance": -QUIET[3][1]})


def book(protection: int, free: int, empty: int, used: int):
    return ledger("Where the disks are", "TB",
                  [("Kept for protection", protection), ("Not handed out", free), ("Handed out and empty", empty), ("Written", used)],
                  "All disks", "arithmetic")


_TOP = max(h for h, _ in DEPARTMENTS.values())


def _step(label: str, when: str, shares: Shares, asked: bool, prose: dict[str, str], *, lit: list[str], extra=(), warn: str = "", gone: str = "given back", hold: int = 3) -> dict:
    protection, free, empty, used = disks(shares, asked)
    looks = [look("arrays", f"{free} TB free", tone="on", cells=[("second", protection // SQUARE), ("on", used // SQUARE), ("warn", empty // SQUARE), ("good", free // SQUARE)]),
             look("arrays-say", f"{handed_out(shares)} given", tone="on"),
             look("servers-say", f"{used} used" if asked else "not asked", tone="on" if asked else "off"),
             look("joined", f"{empty} empty" if asked else "half known", tone="warn" if asked else "off")]
    lines = [line("arrays", "arrays-say", tone="second", weight=0.2)]
    if asked:
        lines += [line("servers", "servers-say", tone="second", weight=0.2), line("servers-say", "joined", tone="second", weight=0.2), line("arrays-say", "joined", tone="second", weight=0.2)]
    for name, (h, w) in shares.items():
        if not h:
            looks.append(look(name, gone, tone="off", fill=0))
            lines.append(line(name, "arrays", "0 TB", tone="off", weight=0, moving=False))
            continue
        nobody = asked and not w
        tone = "warn" if name == warn or nobody else "on" if asked else "off"
        looks.append(look(name, "no server" if nobody else f"{w} of {h}" if asked else "not asked", tone=tone, fill=w / h if asked else 0))
        lines.append(line(name, "arrays", f"{h} TB", tone="warn" if nobody or name == warn else "on", weight=0.9 * h / _TOP, moving=not nobody))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=[*looks, *extra], lines=lines, hold=hold, book=book(protection, free, empty, used),
                readouts=[readout("handed out", f"{handed_out(shares)} TB"), readout("free to hand out", f"{free} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Space is handed out in pieces", dict(
            novice="The large block is a set of storage arrays, cabinets full of drives. Each square is ten terabytes, about as much as twenty laptops hold. When a department needs "
                   "room, it gets a piece of the cabinet, called a volume. On its server the volume looks like an ordinary disk.",
            standard="The arrays hold 1,000 TB of disks, ten to a square. Departments are given pieces of them, called volumes, and see each one as a disk in their server.",
            expert="1,000 TB raw across arrays, provisioned as LUNs to hosts of four departments."),
             when="over the years", lit=["arrays", "servers"],
             looks=[look("arrays", "1,000 TB", tone="second")]),
        step(L, SETUP, "Each end knows one half", dict(
            novice="The cabinet keeps a list of what it gave away and to whom. It can't tell what became of it. The server knows how full its disk is and has no idea which cabinet it "
                   "comes from. The program below, Storage Resource Manager, can ask both. It only asks and reports. It moves no data.",
            standard="An array knows the size of each volume it handed out. A server knows how much of its disk is filled. Storage Resource Manager collects from both ends and reports. "
                     "It sits beside the data and moves none of it.",
            expert="Array: allocated. Host: used. SRM collects from both, out of band, read-only."),
             when="before the program", lit=["arrays-say", "servers-say", "joined"],
             looks=[look("arrays-say", "size given", tone="second"), look("servers-say", "space used", tone="second"), look("joined", "both", tone="on")]),
        _step("Only the arrays are asked", "January", AT_FIRST, False, dict(
            novice="The boss asks how full the cabinets are. The cabinets answer: 700 of the 800 terabytes that can be used are gone. The blue squares are kept for repairs, the yellow "
                   "ones count as full, and the green ones are free. Only 100 are left, so a new cabinet is on the shopping list.",
            standard="The arrays report 700 TB handed out and 100 free, with 200 kept for protection against failed drives, in blue. Whatever is handed out counts as full, in yellow. "
                     "A new array is on the shopping list.",
            expert="Array view only: 700 of 800 TB usable allocated. Purchase request raised."),
              lit=["arrays", "arrays-say", "new-array"], extra=[look("new-array", "to be bought", tone="warn")]),
        _step("The servers are asked as well", "February", AT_FIRST, True, dict(
            novice="Now the program asks the servers too. They have filled 400 terabytes. The other 300 were given away and are empty, in orange. One volume of 40 belongs to an old "
                   "project whose server was thrown out long ago. Nothing on the disks has changed. Only now somebody knows.",
            standard="The servers report 400 TB written. So 300 of the 700 TB are handed out and empty, in orange: 43%. The old project's 40 TB have no server at all. No disk has "
                     "changed, and exactly as much is free as before.",
            expert="Host view joined: 400 TB used, 300 TB (43%) allocated and empty; 40 TB unmasked. Free capacity unchanged."),
              lit=["servers", "web-shop", "sales", "finance", "old-project", "servers-say", "joined", "arrays-say", "arrays"], hold=5,
              extra=[look("new-array", "on hold", tone="off")]),
        _step("The quiet volumes are taken back", "April", AFTER_TAKING, True, dict(
            novice="The program lists volumes that nobody has read or written for three months: 60 terabytes. It takes nothing back itself. A person looks at the list, asks around and "
                   "says yes. The 40 of the old project go, and 20 that belong to finance. Finance did not answer the mail.",
            standard="Volumes of 60 TB have seen no reading or writing for three months. The program lists them, and a person decides. The old project's 40 TB go back, and 20 TB of "
                     "finance, which did not answer.",
            expert="No-I/O report, 90-day window: 60 TB reclaimed after sign-off (40 unmasked, 20 finance)."),
              lit=["take-back", "person", "old-project", "finance", "arrays"],
              extra=[look("take-back", "60 TB", tone="warn"), look("person", "said yes"), look("new-array", "on hold", tone="off")]),
        _step("Every department gets a bill", "July", AFTER_BILLS, True, dict(
            novice=f"Now each department is sent a bill for the size it was given, full or empty. Sales pays {bill(260):,} dollars a month, and {bill(110):,} of that is for empty space. "
                   "Suddenly two departments find that they can do with less, and they give 140 terabytes back.",
            standard=f"The bill goes by the size handed out, so empty space costs the same as full. Sales sees {bill(260):,} dollars a month, {bill(110):,} of it for nothing. The web shop and "
                     "sales give back 140 TB, more than twice what the report on quiet volumes found.",
            expert="Chargeback on allocated capacity: 140 TB returned voluntarily. Free: 300 TB."),
              lit=["bills", "web-shop", "sales", "arrays"], hold=4,
              extra=[look("bills", "4 sent"), look("new-array", "not needed", tone="good")]),
        _step("Finance looks for its volume", "31 December", AT_YEARS_END, True, dict(
            novice="At the end of the year finance closes the books. For that it uses a large empty work area, once a year. It is gone, because nothing had touched it since last "
                   "December. No data was lost, but it is a long night, and the 20 terabytes are handed out again. The program saw that the volume was quiet. It could not see that it "
                   "was needed.",
            standard="Finance needs a work area once a year, for closing the books. It was among the quiet volumes, and its 20 TB have to be handed out again in a hurry. Quiet is not "
                     "the same as useless, and no report can tell the two apart.",
            expert="Annual scratch LUN was reclaimed: 20 TB reprovisioned under pressure. A no-I/O window shorter than the business cycle misfires."),
              lit=["finance", "person", "arrays", "take-back"], warn="finance", hold=4,
              extra=[look("person", "must undo it", tone="warn"), look("take-back", "20 too many", tone="warn"), look("bills", "4 sent"), look("new-array", "not needed", tone="good")]),
    ])


_THICK, _THIN = "thick", "thin"


def _answer(months: int, bills: bool, kind: str):
    taken, asked_back = QUIET.get(months, (0, 0))
    returned = sum(HANDED_BACK.values()) if bills else 0
    out = handed_out(AT_FIRST) - taken - returned + asked_back
    used = written(AT_FIRST)
    again = f" {asked_back} TB are missed at the end of the year and handed out again." if asked_back else ""
    if kind == _THIN:
        said = f"The disks show {DISKS - PROTECTION - used} TB free whatever you do, because empty space was only promised. {out - used} TB of promises are still open.{again}"
        return book(PROTECTION, DISKS - PROTECTION - used, 0, used), said, "warn" if asked_back else "second"
    free = DISKS - PROTECTION - out
    gained = free - (DISKS - PROTECTION - handed_out(AT_FIRST))
    said = f"{gained} TB come back, and {free} TB are free to hand out.{again}" if gained else f"Knowing alone frees nothing: {free} TB are free, as before."
    return book(PROTECTION, free, out - used, used), said, "warn" if asked_back else "good" if gained else "off"


WHAT_IF = what_if(
    "How will you get it back?",
    L(novice="Choose how long a volume must be quiet before it is taken back, whether bills are sent, and what kind of cabinet it is. Find the choice that frees the most without a "
             "bad night in December.",
      standard="Choose how long a volume must be quiet, whether bills are sent, and whether the arrays set space aside when it is handed out or only when it is written. The longer "
               "wait finds less and never catches finance.",
      expert="No-I/O window, chargeback, thick or thin. A 13-month window covers the annual cycle."),
    [("quiet", "Take back what was quiet for", [("nothing is taken back", 0), ("1 month", 1), ("3 months", 3), ("13 months", 13)], 2),
     ("bills", "Bills to the departments", [("Not sent", False), ("Sent every month", True)], 0),
     ("kind", "The arrays set space aside", [("when it is handed out", _THICK), ("only when it is written", _THIN)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Written on, or known",
    second="Kept for protection, and what each end reports",
    good="Not handed out, so free to give",
    warn="Handed out and empty, or a mistake",
    off="Not asked, or given back",
    ledger={"Kept for protection": "second", "Not handed out": "good", "Handed out and empty": "warn", "Written": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
