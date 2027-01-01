"""What there is to choose around Onsite Diagnosis."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("finding", "Who finds the fault", "The choice this twin is about.", "Somebody has to stand in front of the server", ["voice", "first-visit"],
             option("telephone", "Your own person, by telephone", "Part of every ProSupport contract.", "Costs hours, and the technician comes with the part."),
             option("onsite", "A technician, with Onsite Diagnosis", "An extra.", "Costs your people a quarter of an hour, and usually a second visit.")),
    category("people", "Who is on the spot", "It decides whether the service pays.", "Think of nights and holidays too", ["person", "nobody", "place"],
             option("knows-servers", "Somebody who knows servers", "At head office or in a data center.", "The telephone is quicker."),
             option("knows-shoes", "Somebody with another job", "In a shop, a school or a doctor's office.", "What the service was made for."),
             option("nobody-there", "Nobody at all", "A pumping station or a mast.", "Somebody still has to open the door.")),
    category("speed", "How soon the first visit comes", "Bought in advance.", "Business hours only", ["first-visit"],
             option("same-day", "Within four hours", "On the same business day.", "For a shop that can't sell anything without its server."),
             option("next-day", "The next business day", "The slower choice.", "With a part it can easily be the third day before the server runs.")),
    category("contract", "The repair contract below it", "Onsite Diagnosis isn't sold alone.", "ProSupport, or support after its end", ["second-visit", "service-part"],
             option("with-onsite", "With repairs on the spot", "Parts and the second visit are included.", "The way to have it."),
             option("without-onsite", "Without", "The technician finds the fault.", "The part isn't free, and somebody has to be found to fit it.")),
    category("limits", "Limits", "In the small print.", "Dell decides what is too often", ["first-visit", "faults"],
             option("fair-use", "For real faults", "As often as such machines usually fail.", "No trouble is to be expected."),
             option("every-trifle", "For everything", "A forgotten password, a full disk.", "Dell may refuse, and then also when it matters."),
             option("too-far", "Too far away", "More than 100 miles by road from a Dell service location.", "Ask before buying whether the place is covered.")),
]
