"""112 holes and 128 links: how many are lit, and what one pull takes out.

A hole for a double optic holds two links with the right optic and one with an
ordinary one. An optic is one part, so pulling it darkens every link inside it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DOUBLE, FIRST, HOLES, LINKS, LOT_DOUBLE, LOT_ORDINARY, LOTS_ORDINARY, ORDINARY, PER_DOUBLE
from .leveling import L

ACT_PHASE = "fill"
ACT_TITLE = "Fill the front, and then take one part out"
INTRO = L(
    novice="A switch is a box that many cables meet in. Each cable needs a hole in the front, and the front is only so wide. This switch has 112 holes and still carries 128 "
           "cables, because sixteen of the holes take a part with two cables in it. Watch how that makes room, and what happens on the day when one of those parts has to be "
           "changed.",
    standard="The DS-7730B has 112 holes in its front and carries 128 links. Sixteen of the holes take an optic that holds two separate links. That is 16 links more on the "
             "same front, and one repair then takes out two.",
    expert="G730-class: 96 SFP+ plus 16 SFP-DD is 128 × 64G in 2U. Density against a two-link failure domain.")


def in_use(ordinary_paid: int, double_paid: bool, double_optics: bool, pulled: int = 0) -> tuple[int, int, int, int]:
    """Links lit, links not paid for, links paid for and dark, and holes filled.

    ``double_optics`` says what sits in the double holes once their lot is paid for."""
    per_hole = PER_DOUBLE if double_optics else 1
    holes = DOUBLE - pulled if double_paid else 0
    lit = ordinary_paid + holes * per_hole
    paid = ordinary_paid + (LOT_DOUBLE if double_paid else 0)
    return lit, LINKS - paid, paid - lit, ordinary_paid + holes


def book(lit: int, unpaid: int, dark: int):
    return ledger("What the 128 links are doing", "links", [("Carrying data", lit), ("Not paid for yet", unpaid), ("Paid for and dark", dark)], "All links", "arithmetic")


#: Who is on which optic. Each server has two paths; a path is "optic" (this one) or "other" (the other switch).
APART = {"A": ("optic", "other"), "B": ("optic", "other")}
TOGETHER = {"A": ("optic", "optic"), "B": ("other", "other")}


def cut_off(servers: dict[str, tuple[str, str]], pulled: str = "optic") -> list[str]:
    """The servers left with no path when this part is pulled: those with both paths in it."""
    return [name for name, paths in servers.items() if all(p == pulled for p in paths)]


def _lots(ordinary_paid: int, double_paid: bool) -> list:
    extra = (ordinary_paid - FIRST) // LOT_ORDINARY
    return [look("lot-first", "paid", tone="good"),
            *(look(f"lot-24-{i + 1}", "paid" if i < extra else "not yet", tone="good" if i < extra else "off") for i in range(LOTS_ORDINARY)),
            look("lot-32", "paid" if double_paid else "not yet", tone="good" if double_paid else "off")]


def _step(label: str, when: str, ordinary_paid: int, double_paid: bool, double_optics: bool, prose: dict[str, str], *, lit: list[str], pulled: int = 0,
          looks: list | None = None, lines: list | None = None, hold: int = 3, extra: list | None = None) -> dict:
    on, unpaid, dark, holes = in_use(ordinary_paid, double_paid, double_optics, pulled)
    if not double_paid:
        cells = [("off", DOUBLE * PER_DOUBLE)]
    elif double_optics:
        cells = [("warn", pulled * PER_DOUBLE), ("second", (DOUBLE - pulled) * PER_DOUBLE)]
    else:
        cells = [c for _ in range(DOUBLE) for c in (("on", 1), ("off", 1))]
    doubles = on - ordinary_paid
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, lit=["ordinary", "double", "holes", *lit], book=book(on, unpaid, dark),
                looks=[look("ordinary", f"{ordinary_paid} links", tone="on", cells=[("on", ordinary_paid), ("off", ORDINARY - ordinary_paid)]),
                       look("double", f"{doubles} links" if doubles else "empty", cells=cells,
                            tone="off" if not double_paid else "warn" if dark else "second"),
                       look("holes", f"{holes} of {HOLES}", tone="good" if holes < HOLES else "on", fill=holes / HOLES),
                       *_lots(ordinary_paid, double_paid), *(looks or [])],
                lines=lines or [], readouts=[readout("links that carry data", f"{on} of {LINKS}"), readout("holes filled", f"{holes} of {HOLES}"), *(extra or [])])


_PARTS = ["optic", "plug-1", "plug-2", "body"]
_LOTS = ["lot-first", "lot-24-1", "lot-24-2", "lot-32"]


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A front full of holes", dict(
            novice="This is a storage switch, a box as tall as two shelves of a rack. Servers reach their shared storage through it. The front is almost nothing but holes, 112 of "
                   "them, because every cable needs one.",
            standard="The front of a 2U storage switch, with 112 holes. 96 are ordinary, and 16 at the right are a little deeper. Two supplies and three fans sit at the back.",
            expert="2U. 96 × SFP+, 16 × SFP-DD. 1+1 PSU, three fan FRUs."),
             when="delivery", lit=["front", "ordinary", "double", "power"], looks=[look("ordinary", "96 holes"), look("double", "16 holes", tone="second")]),
        step(L, SETUP, "Two kinds of optic", dict(
            novice="A cable doesn't go straight into a hole. A small part called an optic goes in first, and it turns electricity into light. The ordinary one has one plug. The "
                   "longer one, drawn large here, has two smaller plugs and carries two cables that have nothing to do with each other.",
            standard="An optic turns electricity into light. The ordinary one holds one link. The double one is longer, has two small plugs, and holds two links that work "
                     "independently, so they can go to two different servers.",
            expert="SFP+: one 64G link. SFP-DD: two independent 64G links on SN connectors."),
             when="the parts list", lit=[*_PARTS, "double"],
             looks=[look("plug-1", "link 1", tone="second"), look("plug-2", "link 2", tone="second"), look("body", "one part")]),
        step(L, SETUP, "Links are paid for in lots", dict(
            novice="The holes are all there from the start, and not all of them work. The switch comes with 48 links paid for. More are bought in lots: two lots of 24 for the "
                   "ordinary holes, and one of 32 for the sixteen double ones.",
            standard="48 links are paid for at the start. Two lots of 24 open the rest of the ordinary holes, and one lot of 32 opens the double ones. They can be "
                     "bought in any order.",
            expert="48 base, 2 × 24-port SFP+ POD, 1 × 32-port SFP-DD POD, any order."),
             when="the order form", lit=[*_LOTS], looks=[*(look(i, tone="on") for i in _LOTS)]),
        _step("As it comes", "January", FIRST, False, True, dict(
            novice="The first 48 cables go in. Half of the ordinary holes are lit, and the rest of the front is waiting.",
            standard="48 links in 48 ordinary holes. The other 80 links the switch could carry are not paid for.", expert="Base: 48 of 128."), lit=_LOTS),
        _step("Every ordinary hole is full", "June", FIRST + LOTS_ORDINARY * LOT_ORDINARY, False, True, dict(
            novice="Both lots of 24 have been bought. All 96 ordinary holes are lit. If every hole took one cable only, there would be sixteen left to fill.",
            standard="Both lots of 24 are paid for, and all 96 ordinary holes are in use. The sixteen double ones are still empty.", expert="Both SFP+ PODs: 96 of 128."),
              lit=_LOTS),
        _step("Ordinary optics in the double holes", "November", ORDINARY, True, False, dict(
            novice="The last lot is bought: 32 more links. Somebody finds a box of ordinary optics on the shelf and puts them into the sixteen double holes. They fit, and they light. "
                   "But each has only one plug. The front is full to the last hole, and sixteen links that were paid for have no way out.",
            standard="The lot of 32 is paid for, and leftover ordinary optics go into the double holes. They fit, and each uses only one of the two links there. All 112 holes are "
                     "full, 112 links run, and 16 that were paid for have no way out.",
            expert="SFP+ in SFP-DD cages: one lane used. 112 of 128, 16 licensed ports stranded."), lit=_LOTS, hold=4),
        _step("The double optics go in", "a week later", ORDINARY, True, True, dict(
            novice="Now the right optics arrive, the long ones with two small plugs. The number of holes hasn't changed, and sixteen more cables go in. All 128 links are lit. In the "
                   "drawing below, the two plugs of one optic lead to two different servers. The small plugs need special cables, which have to be ordered as well.",
            standard="Sixteen double optics replace the ordinary ones. The same 112 holes now carry 128 links. The two links of an optic are independent, and here one goes to "
                     "server A and one to server B. The small plugs need their own cables.",
            expert="16 × SFP-DD: 128 of 128 through 112 cages. SN-to-LC cabling required."),
              lit=[*_PARTS, "server-a", "server-b"], hold=5,
              looks=[look("plug-1", "link 1", tone="second"), look("plug-2", "link 2", tone="second"), look("body", "one part", tone="second"),
                     look("server-a", "2 paths", tone="good"), look("server-b", "2 paths", tone="good"), look("other-switch", tone="good")],
              lines=[line("double", "optic", tone="second"), line("plug-1", "server-a", tone="second"), line("plug-2", "server-b", tone="second"),
                     line("server-a", "other-switch", tone="good", weight=0.3), line("server-b", "other-switch", tone="good", weight=0.3)]),
        _step("One link fails, and two go dark", "next spring", ORDINARY, True, True, dict(
            novice="The link to server A has failed, and the optic is to blame. An optic is one part, so it comes out whole. Server B's link was in the same part and was perfectly "
                   "healthy. It goes dark too. Both servers have a second path through another switch, so they keep working.",
            standard="Link 1 fails because of the optic. The optic comes out as one part, and link 2, which was healthy, goes dark with it. Both servers have a second path through "
                     "another switch and keep running. A bad cable would have been easier, since each plug can be pulled by itself.",
            expert="Optic FRU swap: both links down. Hosts survive on the second fabric. A cable fault stays per link."),
              lit=[*_PARTS, "server-a", "server-b", "other-switch"], pulled=1,
              looks=[look("plug-1", "failed", tone="warn"), look("plug-2", "was fine", tone="warn"), look("body", "pulled out", tone="warn"),
                     look("server-a", "1 path", tone="good"), look("server-b", "1 path", tone="good"), look("other-switch", "carries on", tone="good")],
              lines=[line("server-a", "other-switch", tone="good"), line("server-b", "other-switch", tone="good")],
              extra=[readout("servers without any path", str(len(cut_off(APART))))]),
        _step("The same repair, wired badly", "in another room", ORDINARY, True, True, dict(
            novice="The same switch in another room. There, somebody ran both cables of server A into the two plugs of one optic. On paper server A has two paths. When the "
                   "optic comes out, both are gone at once, and server A has lost its storage. No light on the switch warned of this beforehand.",
            standard="Here both paths of server A sit in one optic. A list of links shows two, and they share one part. When it is pulled, server A loses its storage. Writing "
                     "down which links share an optic is the price of the denser front.",
            expert="Both paths of host A in one SFP-DD: a single point of failure. Record optic pairs in the port map."),
              lit=[*_PARTS, "server-a", "server-b", "other-switch"], pulled=1, hold=4,
              looks=[look("plug-1", "path 1", tone="warn"), look("plug-2", "path 2", tone="warn"), look("body", "pulled out", tone="warn"),
                     look("server-a", "no path", tone="warn"), look("server-b", "2 paths", tone="good"), look("other-switch", tone="good")],
              lines=[line("plug-1", "server-a", tone="warn", moving=False), line("plug-2", "server-a", tone="warn", moving=False),
                     line("server-b", "other-switch", tone="good")],
              extra=[readout("servers without any path", str(len(cut_off(TOGETHER))))]),
    ])


def _answer(paid: tuple[int, bool], double_optics: bool, pulled: int):
    ordinary_paid, double_paid = paid
    lit, unpaid, dark, holes = in_use(ordinary_paid, double_paid, double_optics, pulled)
    said = f"{lit} links run through {holes} of the {HOLES} holes."
    if not double_paid:
        return book(lit, unpaid, dark), said + " The double holes are still closed, so it doesn't matter what is put into them.", "on"
    if pulled:
        lost = pulled * (PER_DOUBLE if double_optics else 1)
        said += f" The repair takes out {lost} {'link' if lost == 1 else 'links'}"
        said += ", because an ordinary optic holds only one." if not double_optics else f", and {pulled} of them may have been healthy."
        return book(lit, unpaid, dark), said, "warn"
    if not double_optics:
        return book(lit, unpaid, dark), said + f" {dark} links are paid for and have no plug.", "warn"
    return book(lit, unpaid, dark), said + (" That is all the switch can carry." if lit == LINKS else " Nothing that was paid for is dark."), "good"


WHAT_IF = what_if(
    "Fill the front yourself",
    L(novice="Choose which lots are paid for, what goes into the sixteen double holes, and how many of those optics are being changed right now. Compare one repair with "
             "ordinary optics and the same repair with double ones.",
      standard="Choose the lots, the optics in the double holes, and how many of them are out for repair. Only the double optics fill all 128 links, and only they lose two at "
               "a time.",
      expert="POD mix, SFP+ or SFP-DD in the DD cages, optics pulled."),
    [("lots", "Links paid for", [("the first 48", (48, False)), ("48 + 24", (72, False)), ("48 + 24 + 24", (96, False)), ("48 + 32", (48, True)),
                                 ("48 + 24 + 32", (72, True)), ("all 128", (96, True))], 5),
     ("optics", "In the double holes", [("ordinary optics", False), ("double optics", True)], 1),
     ("pulled", "Being changed now", [("none", 0), ("1 optic", 1), ("2 optics", 2), ("4 optics", 4)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Links in ordinary holes",
    second="Two links in one double optic",
    good="Paid for, or carrying on",
    warn="Dark, failed or pulled out",
    ledger={"Carrying data": "on", "Not paid for yet": "rest", "Paid for and dark": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert LINKS == 128 and HOLES == 112
