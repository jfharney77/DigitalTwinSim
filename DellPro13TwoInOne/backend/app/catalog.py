"""What there is to choose on a laptop whose memory can't be changed later, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("memory-size", "Memory", "The choice this twin is about.", "Made once, on the order form", ["memory", "order-16", "order-32", "order-64"],
             option("gb-16", "16 GB", "Included.", "Plenty for office work today. In the story it runs short in year 4."),
             option("gb-32", "32 GB", "$540 more.", "Lasts all five years of the story. Spent for nothing if the need doesn't grow."),
             option("gb-64", "64 GB", "$1,610 more.", "For people who run AI models or very large files on the laptop itself.")),
    category("years-kept", "How long it is kept", "The other half of the forecast.", "The longer, the harder to guess", ["year-1", "year-3", "year-5"],
             option("three-years", "Three years", "In the story 16 GB are enough.", "Common where laptops are leased."),
             option("five-years", "Five years", "In the story 16 GB are too little.", "Here the larger size earns its price.")),
    category("drive-size", "Drive", "Holds the files.", "Can be replaced later", ["drive"],
             option("small-drive", "512 GB", "In the basic model.", "No reason to hurry: a larger one can be put in at any time."),
             option("large-drive", "1 or 2 TB", "Faster models with encryption built in.", "Doesn't make up for missing memory.")),
    category("ports", "USB-C ports", "What wears out first on many laptops.", "Held by screws", ["usb", "technician"],
             option("change-port", "Change a worn port", "One small part.", "The repair that Dell made easy."),
             option("spare-port", "Keep spares", "For a company with many of these laptops.", "Small and quick to fit.")),
    category("processor-kind", "Processor", "Soldered too.", "Chosen on the first day, like the memory", ["processor"],
             option("ultra-5", "Core Ultra 5", "In the basic model.", "For office work."),
             option("ultra-7", "Core Ultra 7", "Faster.", "Ask Dell which memory sizes go with it. The page doesn't say.")),
    category("other-laptop", "Another kind of laptop", "For those who don't want to guess.", "Thicker or heavier", ["memory", "way-out"],
             option("with-slots", "One with memory in sockets", "Memory can be added in any year.", "The Dell Pro 14 holds its memory with clips."),
             option("this-one", "This one", "Thin, light, and folds round.", "The guess has to be made on the first day.")),
]
