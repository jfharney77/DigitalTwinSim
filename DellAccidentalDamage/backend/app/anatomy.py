"""The cover drawn as five vouchers on five years, between Dell's workshop, the owner's money and a basket."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, YEARS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_VOUCHER = dict(
    novice="One year of the cover, drawn as a voucher. It pays for one mishap, and only in its own year. Yellow means valid now, blue means its year has not come, green means used for a repair, and a "
           "dashed grey one has lapsed.",
    standard="One period of twelve months, good for one mishap that is reported in it. Yellow is valid now, blue is still to come, green has been used, dashed grey has lapsed.",
    expert="One 12-month period, one qualified incident, counted by report date.")

REGIONS = [
    _r("contract", "paper", "The contract", (2, 2, 20, 22.5), dict(
        novice="The papers that come with the cover. The sentence that matters says: one case for each laptop in twelve months, and what isn't used is not carried over.",
        standard="Bought with the laptop for as many years as its warranty runs, and no longer.", expert="Term is capped by the underlying hardware warranty.")),
    _r("coffee", "bad-luck", "Coffee", (27, 2, 13, 9), dict(
        novice="A cup tips over, and the coffee runs between the keys.", standard="A spill. Covered as damage from handling.", expert="Liquid spill, a qualified incident.")),
    _r("stairs", "bad-luck", "Stairs", (43.5, 2, 13, 9), dict(
        novice="The laptop slips from an arm and falls down a flight of stairs.", standard="A drop. Covered as damage from handling.", expert="Drop, a qualified incident.")),
    _r("car-door", "bad-luck", "Car door", (60, 2, 13, 9), dict(
        novice="A door closes on the bag with the laptop in it.", standard="A crushed case or screen. An accident too, as long as nobody did it on purpose.", expert="Crush damage, a qualified incident.")),
    _r("never", "paper", "Theft, loss, scratches", (81, 2, 17, 22.5), dict(
        novice="Things the cover never pays for, however many vouchers are left: a stolen or lost laptop, marks that only look bad, damage on purpose, fire and flood.",
        standard="The exclusions: theft, loss, looks only, intent, fire from outside, flood.", expert="Excluded: theft, loss, cosmetic, intent, external fire, acts of God.")),
    _r("workshop", "repair", "Dell's workshop, no bill", (2, 29, 71, 9), dict(
        novice="Here the laptop is repaired and the owner pays nothing. The door opens for a voucher that is valid today.",
        standard="Covered repairs. The laptop is sent in, or somebody comes, depending on the case and the support plan.", expert="Depot or on-site repair, covered.")),
    _r("laptop", "machine", "The laptop", (27, 15.5, 46, 9), dict(
        novice="One laptop with five years of cover. A voucher belongs to this machine and can't be lent to another one.", standard="The machine that the cover is tied to. Each laptop has its own count.",
        expert="Supported product. Incidents are counted per device.")),
    _r("till", "money", "Owner's own money", (81, 29, 17, 9), dict(
        novice="A second mishap in the same year ends here. Dell still repairs the laptop, but it writes a bill.", standard="Repairs beyond the first in a period. Dell does them for an extra charge.",
        expert="Billable repair beyond the limit.")),
    *[_r(f"year-{i + 1}", "voucher", f"Year {i + 1}", (2 + 19.8 * i, 42.5, 16.8, 8.5), _VOUCHER) for i in range(YEARS)],
    _r("basket", "basket", "Vouchers that lapsed", (2, 55, 96, 5), dict(
        novice="A basket under the calendar. When a year ends and its voucher was not needed, it falls in here. Nothing comes out again.",
        standard="Periods that ended without a mishap. They are not refunded and don't carry over.", expert="Lapsed periods. No carry-over."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="accidental-damage", name="Accidental Damage Service", tagline="A cover for laptops that pays for one mishap in each year",
    height=60, left_caption="Dell pays", right_caption="The owner pays",
    kind_labels={"paper": "what the contract says", "bad-luck": "mishaps", "repair": "a repair Dell pays", "machine": "the laptop", "money": "a repair the owner pays", "voucher": "one year of cover",
                 "basket": "not used in time"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This isn't a machine but a promise that can be bought with a laptop. If the laptop is dropped or something is spilled on it, Dell repairs it. Many people think of it as five years without "
               "worries. Really it is one repair in each year. Two mishaps in the same year mean that the second one is paid by the owner, even when four more years are already paid for. And a year in which "
               "nothing happens leaves nothing behind for later.",
        plain="A cover for drops and spills, sold with a laptop for three to five years. It pays once a year. A second mishap in the same year costs money, and a year without one can't be saved up.",
        standard="Dell's Accidental Damage Service pays for drops, spills and surges, once per laptop in every twelve months. Five years are five vouchers that become valid one after the other. In the example "
                 "three mishaps in five years use two vouchers, let three lapse and still leave the owner with one bill.",
        technical="One qualified incident per device per 12-month period, by report date, with no accumulation. The term can't exceed the hardware warranty. Theft, loss, cosmetic damage and intent are excluded.",
        expert="ADH: 1 incident per device per 12 months, no carry-over. Clustering, not count, decides the bill."),
    stats=[Stat(label="Covered", value="1 mishap a year for each laptop"), Stat(label="Sold for", value="3, 4 or 5 years"), Stat(label="Counted from", value="the start, by the day of the report"),
           Stat(label="Carried over", value="nothing"), Stat(label="Built into", value="ProSupport Plus only")],
)
