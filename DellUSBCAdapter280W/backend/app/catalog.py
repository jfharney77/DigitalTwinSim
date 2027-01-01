"""What there is to choose around a charger for a very hungry laptop, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("charger", "Which charger", "The choice this twin is about.", "Only Dell's adapter gets past 240 W", ["adapter", "stranger"],
             option("dell-280", "Dell, 280 W", "Enough for the Pro Max at full load.", "About 185 dollars at one American shop, part 492-BFCX. It also charges everything else with this plug."),
             option("dell-165", "Dell, 165 W", "Dell sells the same laptops with it.", "Smaller to carry. It can't carry full load, so ask which chips Dell sells it with."),
             option("other-240", "Another maker, 240 W", "The most that the rules allow.", "At least 40 W short for a Pro Max at full load. The laptop may accept less than it offers."),
             option("other-65", "Another maker, 65 W", "The one in the drawer.", "Enough for letters, or to fill the battery overnight.")),
    category("device", "What hangs on it", "Each device gets what it knows how to ask for.", "The device chooses, not the adapter", ["older", "newer", "strong", "dell"],
             option("small-things", "Telephone, tablet, thin laptop", "They take their few watts.", "The size of the adapter does them no harm."),
             option("others-laptop", "Another maker's laptop", "Up to 240 W by the rules.", "Nobody whose test we read has tried this pairing."),
             option("pro-max", "Dell Pro Max 16 Plus or 18 Plus", "Up to 280 W.", "The machines that the adapter was made for."),
             option("gb10", "Dell Pro Max with GB10", "A small desktop computer.", "A shop lists this adapter for it. It has no battery that could make up for a weaker one.")),
    category("rules", "Voltage steps", "What the bargain can settle on.", "Above 20 volts only between devices that both know the newer rules", ["volts", "amps", "inside"],
             option("twenty", "20 volts", "Up to 100 W.", "The end of the rules before 2021."),
             option("twenty-eight", "28 volts", "Up to 140 W.", "The first of the newer steps."),
             option("forty-eight", "48 volts", "Up to 240 W.", "The end of the rules, with 5 amperes."),
             option("private-step", "48 volts and 5.83 amperes", "280 W.", "In no rulebook. Works between Dell and Dell.")),
    category("cable", "The cable", "It has to carry what was agreed.", "The rules know cables for 60 W and for 240 W", ["cable"],
             option("own-cable", "The one it came with", "Made for all 280 W.", "Whether it comes off the adapter wasn't found."),
             option("other-cable", "Another USB-C cable", "Good up to what is marked on it.", "A cable for 60 W ends the bargain at 60 W, whatever stands at its two ends.")),
    category("load", "What the laptop is doing", "Full load is the hard case.", "The battery fills the gap for as long as it lasts", ["dell", "battery"],
             option("letters", "Letters and mail", "A fraction of 280 W.", "Nearly any charger is enough."),
             option("full-load", "Film, simulation, training a model", "Up to all 280 W.", "Even Dell's adapter then has hardly anything left to fill the battery.")),
]
