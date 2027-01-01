"""What there is to choose around the tablet, and what each choice does to a long job."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("place", "Where you use it", "The choice this twin is about.", "Matters only when the processor is busy for a long time", ["open-air", "two-hands", "mode"],
             option("on-its-leg", "On its leg, on a table", "Up to 51% faster, by Dell's figure.", "Louder, and warmer at the back."),
             option("handheld", "In your hands", "Quieter and cooler.", "Long jobs take longer."),
             option("on-a-lap", "On your lap, on its leg", "Possible, and awkward.", "Reviewers found that the leg makes it hard to balance.")),
    category("processor", "Processor", "Chosen when you buy it.", "Can't be changed later", ["table-chip", "hands-chip"],
             option("ultra-5", "Core Ultra 5 134U", "In the $2,833 model.", "Without the flat heat spreader, by Dell's sheet."),
             option("ultra-7", "Core Ultra 7 164U", "$300 more on the same page.", "Comes with the heat spreader that Dell calls a vapor chamber.")),
    category("setting", "Fan setting in Dell's software", "You can still choose for yourself.", "Settings: optimized, cool, quiet, ultra performance", ["mode", "table-fans", "hands-fans"],
             option("optimized", "Optimized", "The one to leave it on.", "Balances speed and noise."),
             option("quiet-setting", "Quiet", "For a meeting or a library.", "Slower everywhere, also on the table."),
             option("ultra-performance", "Ultra performance", "For the long job on the table.", "In a review 17 W for good, against 13 W in the balanced setting.")),
    category("keyboard-cover", "Keyboard", "Sold separately.", "No effect on the speed", ["keyboard"],
             option("with-keyboard", "With the keyboard cover", "Needed for real writing.", "Adds weight to carry."),
             option("without-keyboard", "Without", "Enough for signing, reading and drawing.", "The leg works without it.")),
    category("battery-kind", "Battery", "46.5 Wh in both cases.", "All of it is behind the glass", ["table-tablet"],
             option("standard-battery", "Standard", "Nearly ten hours in one office test.", "Less in a job like this one."),
             option("long-life", "Long life", "$20 more.", "Made for 1,000 charges, with a three-year warranty.")),
    category("work", "What you do with it", "Decides whether you ever notice.", "Short bursts look the same in both places", ["photos", "speed"],
             option("reading-writing", "Read, write and sign", "The processor is idle most of the time.", "No difference between table and hands."),
             option("long-jobs", "Photos, video, calculations", "Busy for an hour or more.", "Put it on the table and leave it there.")),
]
