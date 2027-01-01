"""What there is to choose in a search by meaning, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("search-kind", "What the search looks for", "The first question of all.", "The engine does both, also together", ["question", "answers"],
             option("by-meaning", "Meaning", "Finds other words for the same thing.", "Needs the numbers, the memory and the second look."),
             option("by-word", "Words and numbers", "Finds what was typed.", "Better for a part number, a name or a quotation. Needs none of this.")),
    category("notes-form", "Notes or originals", "The choice this twin is about.", "Memory grows with the number of passages", ["notes", "cellar", "memory"],
             option("originals-in-memory", "Originals in memory", "4,096 bytes a passage.", "The best answers. Right for some ten million passages, too large for a hundred."),
             option("notes-in-memory", "Notes in memory, originals on disk", "142 bytes a passage in memory.", "The way drawn here. Needs the second look."),
             option("notes-on-disk", "Notes on disk as well", "Least memory.", "A newer setting of Elasticsearch, for answers up to about 95% right. Fast disks matter more.")),
    category("second-look", "How many originals are opened", "For each answer wanted.", "Three unless told otherwise", ["cellar", "disk", "answers"],
             option("three-times", "Three for one", "What it does by itself.", "Elastic measured above 90% with a million passages."),
             option("twenty-times", "Twenty for one", "For very large collections.", "With 138 million passages it took this to get nine of ten right.")),
    category("passages", "How the text is cut", "Before anything is turned into numbers.", "Done once, and again if the choice changes", ["files"],
             option("short-passages", "Short passages", "A paragraph each.", "Exact answers, and more of them to keep in memory."),
             option("long-passages", "Long passages", "A page each.", "Fewer to keep. A page about three things matches none of them well.")),
    category("access", "Who may see what", "A search finds what people forgot was there.", "Rights on files must hold for passages too", ["files", "answers"],
             option("rights-follow", "Rights follow the file", "An answer shows only what the reader may open.", "Has to be set up and tested before the first question."),
             option("open-to-all", "Open to everybody", "One collection of public papers.", "Only for texts that everyone may read.")),
    category("building", "Building the notes", "Reading in a hundred million passages.", "Hours or days, once", ["changes", "notes"],
             option("processors", "With ordinary processors", "Nothing extra to buy.", "The slow part is turning text into numbers and linking it."),
             option("graphics-cards", "With graphics cards", "Elastic names up to twelve times the speed.", "Pays if the collection is large or changes a lot.")),
]
