"""What there is to choose around the cover, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("years", "How many years", "One voucher for each.", "Not longer than the laptop's own warranty", ["year-1", "year-2", "year-3", "year-4", "year-5"],
             option("three", "Three years", "Three vouchers.", "Often as long as a company keeps a laptop."),
             option("four", "Four years", "Four vouchers.", "The warranty has to run four years too."),
             option("five", "Five years", "Five vouchers.", "Five in all, and still one at a time.")),
    category("how-bought", "How it is bought", "Alone or inside a support plan.", "Dell's page for business PCs shows it in one plan only", ["contract"],
             option("alone", "As a line of its own", "Added to the basic warranty.", "Ask for the price of one ordinary repair next to it."),
             option("in-a-plan", "Inside ProSupport Plus", "Comes with the largest plan.", "Don't pay for it a second time.")),
    category("second-mishap", "The second mishap in a year", "What the owner can do.", "The voucher of next year can't be used early", ["till"],
             option("pay-for-it", "Pay for the repair", "Dell does it for an extra charge.", "Ask for the price first. An old laptop may not be worth it."),
             option("live-with-it", "Use it as it is", "A dent or a loose key can wait.", "A mishap counts for the period in which it is reported. Whether an old one may be reported next year is for Dell to say.")),
    category("prevention", "Less bad luck", "Often cheaper than any cover.", "Doesn't count as part of the contract", ["coffee", "stairs", "car-door"],
             option("sleeve", "A padded bag", "Helps with stairs and car doors.", "Has to be used."),
             option("rugged", "A laptop built for falls", "For people who work outdoors.", "Heavier and more expensive from the first day.")),
    category("other-cover", "What this cover doesn't do", "For everything on the list of exclusions.", "No voucher helps with these", ["never"],
             option("theft-insurance", "Insurance against theft", "For laptops that travel.", "A separate contract with an insurer."),
             option("backup", "A copy of the data", "The repair brings back the machine, not the files.", "Costs little and is needed in any case.")),
    category("without", "Doing without", "Keep the money and pay as it comes.", "Needs somebody who can bear a bad month", ["laptop", "basket"],
             option("spare-pool", "Spare laptops on a shelf", "A damaged one is swapped the same day.", "For firms with hundreds of them."),
             option("own-risk", "Take the risk", "One careful owner, one laptop.", "Nothing lapses, because nothing was bought.")),
]
