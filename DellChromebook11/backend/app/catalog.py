"""What there is to choose around a school Chromebook, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("last-day", "The last day", "The choice this twin is about.", "Fixed by Google for each model, and not named on Dell's shop pages", ["google", "older-years", "newer-years"],
             option("june-2036", "C1126M, June 2036", "$490 with 4 GB.", "The later date at the lower price, in December 2026."),
             option("june-2035", "CC11260, June 2035", "$500 with 4 GB.", "The Intel model. A year less to come."),
             option("june-2033", "Chromebook 3120, June 2033", "Seen used or as old stock.", "Two years less again.")),
    category("when", "When to buy", "Every month of waiting is taken from the end.", "The date does not move", ["calendar", "dealer"],
             option("early", "Soon after the release", "Nearly all of the ten years.", "Nobody can say yet how well the model holds up in a school."),
             option("old-stock", "Late, from old stock", "Should cost much less.", "Work out the price for each month that is left, and offer that.")),
    category("memory", "Memory", "Soldered in.", "Whatever you buy has to do for all the years", ["older", "newer"],
             option("four", "4 GB", "The cheapest build.", "A few pages and a word processor. Tight for ten years."),
             option("eight", "8 GB", "$100 more on both models.", "Over 113 months that is 88 cents a month.")),
    category("shape", "Shape and screen", "A plain laptop, or one that folds over.", "The folding one weighs a little more", ["older", "newer"],
             option("plain", "Laptop, no touch", "The lightest and cheapest.", "From 1.42 kg."),
             option("touch", "Laptop with touch", "$20 more.", "For small children who point."),
             option("folds", "Folds into a tablet", "$70 more than the plain one.", "From 1.55 kg.")),
    category("wear", "Making the hardware last", "The date is worth nothing if the laptop breaks first.", "Google's list promises software only", ["newer", "older"],
             option("battery", "Change the battery once", "On the C1126M the owner can do it.", "Plan for it halfway."),
             option("spares", "Buy a few more than needed", "One in twenty, for parts.", "Bought now, they have the same last day as the rest.")),
    category("after", "After the last day", "It still starts.", "No repairs from Google, and school settings may fail", ["google"],
             option("hand-on", "Hand it on before", "While it still has years.", "The only way to get something for months you do not use."),
             option("other-system", "Another operating system", "For hobbyists.", "Easier on Intel models than on this one."),
             option("recycle", "Recycle it", "Dell and many shops take it back.", "The usual end.")),
]
