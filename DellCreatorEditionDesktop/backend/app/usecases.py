"""Two buyers: one whose work fits, and one who should buy the sister. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-cutter", "A film cutter with a model at their side", "Cuts short films, and has a language model write summaries of the footage without sending it anywhere.",
         ["A film project takes about 40 GB on top of Windows and mail, so 64 GB are left for a model. One of 60 GB fits. That is enough for summaries, shot lists and subtitles, and the footage never leaves the room.",
          "This person never needs a second box. If the work ever wants the 100 GB model, the film has to be closed first, and that can wait until the evening. One thing to test before buying is the editing program itself: if it was made "
          "for Intel chips it runs through a translator."],
         [item("model-size", "m-120", 1, "Fits beside an open film."), item("split", "half-half", 1, "The film needs the other half."), item("sister", "creator", 1, "Editing programs want Windows."),
          item("storage", "tb-4", 1, "Footage and a few models."), item("system", "arm-native", 1, "Check the editor first."), item("connections", "ten-gig", 1, "To the shared disk.")],
         [("Memory used", "124 of 128 GB"), ("Room for a larger model", "only with the film closed")]),
    case("developer", "A developer who always wants the next model", "Tries out each new open model, and they get larger every few months.",
         ["Today's 200-billion model fits, with 4 GB to spare. The next one may have 300 billion parameters and need 150 GB, and on that day this box is finished as a machine for new models. No setting and no part changes it.",
          "This buyer should take a Pro Max GB10 and keep the laptop for Windows. When the larger model comes, a second GB10 and a cable hold it at 75 GB each. The pair is not faster, and it costs a second box. It is the price of being able to "
          "go on.",
          "If the money is only there for one box and it has to run Windows, the 10-gigabit socket and free splitting software are an experiment for a weekend. Nobody should buy two Creator boxes on that hope."],
         [item("model-size", "m-300", 1, "What they will want next."), item("sister", "two-gb10", 1, "One now, the second when it is needed."), item("storage", "tb-4", 1, "Many models, tried and kept."),
          item("connections", "ten-gig", 1, "To fetch models from a shared disk.")],
         [("On the Creator Edition Desktop", "refused, 22 GB too large"), ("On two GB10", "75 GB each")]),
]
