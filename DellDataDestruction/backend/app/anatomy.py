"""Two lists with a shredder between them, and two places where nobody looks.

One square of a list is one drive. The squares are sorted by what became of the
drive and not by when it was shredded.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DRIVES, FACTS, MIN_PIECES, REPORT_DAYS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("own-list", "own-paper", "The company's own list", (2, 2, 28, 37), dict(
        novice="Every drive the company owns, one square for each, written down before the work began. Yellow: nobody has checked it yet. Green: Dell's report has the same number. Orange: no tick.",
        standard=f"The company's inventory, {DRIVES} serial numbers. Yellow is not compared yet, green was found in Dell's report, orange was not.",
        expert="Customer inventory by serial. Yellow unreconciled, green matched, orange unmatched."), grid=[20, 20]),
    _r("table", "work", "The table with the drives", (37, 2, 26, 10), dict(
        novice="Where the company lays out the drives. Whatever lies here is destroyed. Whatever doesn't lie here isn't Dell's concern.",
        standard="The marked place where the customer gathers the drives. Dell destroys what lies here and is not liable if it was the wrong thing.",
        expert="Staging area. Scope is what the customer presents.")),
    _r("shredder", "work", "The shredder", (37, 17, 26, 10), dict(
        novice="A machine that chews drives into metal chips. It is brought to the company, so no drive leaves the building whole.",
        standard="It is brought to the customer, so nothing leaves the site before it is destroyed. The drives needn't work any more.",
        expert="Onsite shredder. Non-working media accepted.")),
    _r("compare", "own-paper", "Somebody compares the two", (37, 32, 26, 7), dict(
        novice="One person with both lists and a pencil. This is the step that is easily skipped, and it is the only one that can find a missing drive.",
        standard="The comparison of the two lists. Nobody at Dell can do it, because Dell doesn't have the company's list.",
        expert="Reconciliation, customer side.")),
    _r("dell-list", "dell-paper", "Dell's list", (70, 2, 28, 37), dict(
        novice="What Dell writes down while it shreds. Green squares have a number. Blue ones had a label that nobody could read, so they are only counted.",
        standard="The devices that were shredded. Green has a serial number, blue is a piece without one. It starts empty and grows with the table's drives.",
        expert="Shred log. Green serialized, blue not."), grid=[20, 20]),
    _r("drawer", "elsewhere", "In a drawer", (2, 44, 22.5, 9), dict(
        novice="A drawer in an office. Somebody once took two drives out of a broken server and put them here for later.",
        standard="A drawer with two drives that somebody once put aside. Drawn here because nobody at the table knows of it.",
        expert="Two spares that were never booked out.")),
    _r("under-desk", "elsewhere", "Under somebody's desk", (26.5, 44, 22.5, 9), dict(
        novice="A server that was lent to another department years ago and never came back. Its drive has the same customers on it, and its small light is still on.",
        standard="A server lent to another department and forgotten. We can see it on the map. The company can't.",
        expert="A lent-out server, still running, outside the scope.")),
    _r("signature", "dell-paper", "The company signs for", (51, 44, 22.5, 9), dict(
        novice="Somebody from the company has to be there every day and signs for how many drives were shredded.",
        standard="The customer's person on site checks and signs the count of shredded devices.",
        expert="Data shred acknowledgement form.")),
    _r("report", "dell-paper", "The report says", (75.5, 44, 22.5, 9), dict(
        novice="The paper for the auditor. It comes by e-mail some weeks later.",
        standard=f"The final report. It comes by e-mail within {REPORT_DAYS} business days, by the brief of 2020.",
        expert=f"Report by e-mail, {REPORT_DAYS} business days.")),
]

ANATOMY = IdeaAnatomy(
    id="data-destruction", name="Dell Data Destruction service", tagline="Shreds old drives at the customer's place and lists what it destroyed",
    height=55, left_caption="What the company owned", right_caption="What Dell destroyed",
    kind_labels={"own-paper": "the company's own paper", "work": "the day at the shredder", "dell-paper": "Dell's paper", "elsewhere": "places nobody looks"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When a company closes a server room, the old drives are still full of its customers' data. Dell comes with a shredder, turns them into metal chips, and hands over a list with the number "
               "of each one. The list proves what was destroyed. It can't know about a drive that was forgotten in a drawer, because nobody showed it to the people with the shredder. Only a list that "
               "the company wrote itself, before the work began, can show that one is missing.",
        plain="Dell shreds a company's old drives and lists every one. The list can't mention a drive nobody brought. For that the company needs a list of its own.",
        standard="Dell shreds drives at the customer's place, notes their serial numbers and sends a report. The report is a record of what lay on the table. Whether everything lay there is a different "
                 "question, and only the company's own inventory can answer it, if it was written before the first drive was pulled.",
        technical=f"Onsite shredding, {MIN_PIECES} pieces and more, any vendor, working or not. Serial number where visible, count signed on site. Completeness needs a customer inventory by serial "
                  "number, compared with the report afterwards.",
        expert="Serialized onsite shred. The report proves destruction, never completeness. Reconcile against your own inventory."),
    stats=[Stat(label="Where", value="at the customer's place"), Stat(label="Made for", value=f"{MIN_PIECES} pieces and more, extra fees below"), Stat(label="Takes", value="any make, working or not"),
           Stat(label="Noted for each piece", value="serial number, where visible"), Stat(label="Report", value=f"by e-mail, within {REPORT_DAYS} business days"),
           Stat(label="From the customer", value="somebody on site each day, and a signature")],
)
