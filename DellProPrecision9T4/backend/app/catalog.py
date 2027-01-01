"""What there is to choose in a Pro Precision 9 T4, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("gpu-choice", "Graphics cards", "The choice this twin is about.", "Two long slots. The pair of 96 GB cards is sold as the 300 W kind", ["card-1", "card-2"],
             option("one-96", "One card of 96 GB", "$15,270 over the base machine.", "For models of up to about 96 GB."),
             option("two-96", "Two cards of 96 GB", "$30,820 over the base machine.", "For models of up to about 192 GB, or for more people at once."),
             option("two-48", "Two cards of 48 GB", "$17,900 over the base machine.", "96 GB in all, in two halves."),
             option("one-600w", "One card of 96 GB at 600 W", "The same price as the 300 W one.", "Listed singly, with no pair.")),
    category("model-size", "The model", "Measure it before you buy.", "Up to 96 GB it fits on one card", ["model"],
             option("fits-one", "One that fits on a card", "60.9 GB in the test.", "167 tokens a second on one card, 171 on two."),
             option("fits-two", "One that needs two", "129.3 GB in the test.", "30 tokens a second on one card, 84 on two.")),
    category("memory-amount", "Ordinary memory", "Where a model waits when it doesn't fit.", "16 slots, up to 4 TB", ["memory"],
             option("mem-256", "256 GB in eight modules", "The machine tested.", "Every channel is in use."),
             option("mem-more", "More", "For other work that needs it.", "It doesn't make the waiting part fast.")),
    category("processor-size", "Processor", "It works on what the cards can't hold.", "Up to 86 cores", ["processor"],
             option("few-cores", "The one in the base price", "A Xeon 634.", "Enough when the whole model is on the cards."),
             option("many-cores", "A large one", "The test used 86 cores.", "For work on the processor itself.")),
    category("supply-size", "Power supply", "It goes with the case on Dell's page.", "Two cards and a large processor need the bigger one", ["supply"],
             option("supply-1500", "1,500 W", "In the base price.", "For one card."),
             option("supply-2400", "2,400 W", "$40 more on Dell's page.", "What the tested machine had. Look at the wall plug first.")),
    category("where-it-lives", "Where the model is stored", "It is read once, at the start.", "Up to four M.2 drives on the board", ["drive"],
             option("fast-drive", "A fast drive on the board", "The model loads in under a minute.", "The review timed 27.6 seconds onto two cards."),
             option("front-bay", "Drives in the front bay", "They can be taken out.", "For models that must be locked away at night.")),
]
