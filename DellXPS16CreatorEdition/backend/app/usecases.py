"""Two buyers, one for the large memory and one better served by a card. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("developer", "A developer with data that may not leave", "A developer tests a large language model on customers' data. The contract says that the data stays on the laptop.",
         ["The model takes 63 GB. With the 128 GB version and 96 GB kept for graphics it lies there whole, and 33 GB of that share are left for long texts, which need memory as well. Windows has 32 GB to itself.",
          "The 64 GB version would save $2,200 and miss by 13 GB. That is the expensive mistake, because the missing memory cannot be bought later. Speed is modest: 300 GB/s over 63 GB is a ceiling of four or five "
          "words a second if all of the model is read each time. Models of this kind read only a part of themselves for each word and do better. Ask for a measurement."],
         [item("memory-size", "gb-128", 1, "77 GB of work."), item("split", "more-graphics", 1, "96 GB for graphics."), item("chip", "cores-20", 1, "Comes with 128 GB."), item("drive", "drive-2tb", 1, "Comes with 128 GB."),
          item("programs", "arm-ready", 1, "The model's tools exist for Arm.")],
         [("Model in the graphics share", "63 of 63 GB"), ("Left over", "51 GB"), ("Price", "$6,999.99")]),
    case("photographer", "A photographer who also plays", "A photographer uses small models of about 8 GB to clean up pictures, and plays games in the evening.",
         ["Eight gigabytes fit into a card with twelve. There the model is read at 672 GB/s, 84 times a second, and here at 300, 37 times. The laptop with its own card is the quicker one for this work, and "
          "the games on it were made for its kind of processor.",
          "What the shared memory would add is room, and this buyer doesn't need it. The cheapest XPS with 32 GB would even take some away. If the thin body and the screen decide the matter, the 64 GB version is the one "
          "to look at, and the favourite games should be tried on it first."],
         [item("other-kind", "card-12", 1, "The models are small."), item("programs", "translated", 1, "The games are the reason to try before buying."), item("memory-size", "gb-64", 1, "Only if it must be the XPS."),
          item("split", "less-graphics", 1, "Large photos want room outside the graphics share.")],
         [("Reads of the model a second, card", "84 at most"), ("The same on the XPS", "37 at most"), ("Better buy", "a laptop with a card")]),
]
