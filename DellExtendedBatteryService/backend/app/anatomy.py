"""The Extended Battery Service drawn: four years of months, one ticket, and the way to a new battery."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("strip", "months", "48 months with the laptop, one row for each year", (2, 2, 74, 32), dict(
        novice="Each square is one month and each row one year. Blue is the battery's warranty. Yellow is the cover you bought. Green is the time in which the new battery is looked after. Orange was paid for and is over. "
               "Dark was never paid for.",
        standard="A count, drawn here. Blue: warranty. Yellow: service. Green: 90 days for the new battery. Orange: paid for and over. Dark: never paid for.",
        expert="Coverage calendar: warranty, EBS, 90-day tail, forfeited, uncovered."), grid=[12, 4]),
    _r("shop", "shop", "Is the service on sale?", (80, 2, 18, 14), dict(
        novice="The service can be bought together with the laptop or during its first year. After that the shutter is down.",
        standard="Sold with the laptop or within the first year. A laptop older than that can't be given the service any more.",
        expert="Point of sale or within 12 months of ship date.")),
    _r("care", "care", "Care for the new battery", (80, 20, 18, 14), dict(
        novice="If the new battery fails in its first 90 days, Dell replaces it once more. After that nobody does.",
        standard="90 days from the day the new battery is received. Within them a failed replacement is itself replaced.",
        expert="90-day cover on the replacement part.")),
    _r("battery", "pack", "The laptop's battery", (2, 39, 16, 14), dict(
        novice="It gives the laptop its power when no cable is in. The colour shows how much it can still hold. It is drawn by feel and isn't a measurement.",
        standard="The part that is covered. Its level shows how much it can still hold when full; the drawing is an illustration.",
        expert="Primary battery. Level illustrative."), gauge="up"),
    _r("check", "check", "The laptop's own check", (22, 39, 16, 14), dict(
        novice="The laptop measures its battery all the time and gives it a mark. Dell goes by this mark or by a test, and what you feel doesn't count.",
        standard="A sign from the firmware or from the data the laptop sends, or a diagnostic test. The service pays only when one of them shows a poor battery.",
        expert="BIOS or telemetry health indicator, or a diagnostic.")),
    _r("ticket", "ticket", "The one ticket", (42, 39, 16, 14), dict(
        novice="It isn't a real piece of paper. It stands for the one battery that the cover is good for. There is one for all the years together.",
        standard="Drawn here for the limit in the terms: one replacement during the whole extended term.",
        expert="One replacement per term.")),
    _r("new-battery", "pack", "New battery from Dell", (62, 39, 16, 14), dict(
        novice="A battery of the same kind as the first. On the day it comes, the cover has done its work. The old one goes back to Dell or is thrown away as the law says.",
        standard="The same type as the original. Its receipt completes the service. The failed battery is returned or disposed of.",
        expert="Like-for-like part. Receipt completes the contract.")),
    _r("payer", "owner", "Who pays for the next one?", (82, 39, 16, 14), dict(
        novice="Drawn here to answer the question everybody has: if this battery gets weak, who buys the next?",
        standard="Not a part of the service: it says who would pay for the next worn battery at this point.",
        expert="Who bears the next failure.")),
]

ANATOMY = IdeaAnatomy(
    id="extended-battery-service", name="Dell Extended Battery Service", tagline="A cover for a laptop's battery after its warranty, good for one replacement",
    height=55, left_caption="Blue: warranty. Yellow: service. Green: 90 days. Orange: paid for and over", right_caption="Below: how a new battery is earned",
    kind_labels={"months": "a count of months, not a part", "shop": "when it is sold", "care": "90 days", "pack": "batteries", "check": "who decides", "ticket": "the one replacement", "owner": "who pays next"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When you buy a business laptop, its battery usually has a warranty of one year. Everyone knows that batteries wear out later than that. So Dell sells a cover for up to three more years, and it pays even when the "
               "battery is simply worn. It is good for one new battery. The surprising part is the end. The cover isn't over on a date in the contract. It is over when the new battery has come, whether that is in the "
               "fourth year or in the second.",
        plain="A cover for a worn laptop battery, for up to three years after the warranty. It pays for one new battery, and then it is finished, even if you paid for more years.",
        standard="The Extended Battery Service extends a laptop's battery cover to at most the end of the fourth year and includes ordinary wear. It is limited to one replacement, and it ends when that battery is received. If "
                 "that happens in month 18, 27 of the 36 paid months cover nothing. If it happens in month 40, 5 do.",
        technical="EBS adds one to three years after a 12-month battery warranty, or one after a 36-month one. Wear counts when a diagnostic, the BIOS or telemetry shows it. One replacement, a 90-day tail, then the service is complete.",
        expert="Years 2 to 4, wear included, one claim, terminates on receipt. Buy inside 12 months."),
    stats=[Stat(label="Reaches at most", value="the end of year 4"), Stat(label="Replacements", value="1"), Stat(label="Ordinary wear", value="covered, once it is shown"), Stat(label="The new battery", value="looked after for 90 days"),
           Stat(label="Can be bought", value="until the first year is over"), Stat(label="A dealer's list price", value="$179.00 for three years")],
)
