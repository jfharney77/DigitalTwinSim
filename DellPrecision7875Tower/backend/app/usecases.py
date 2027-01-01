"""Two buyers on either side of the processor. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("grading-suite", "A room for colour grading", "Two graphics cards, video capture and a fast line to the server.",
         ["The work is done on the graphics cards. Footage comes in over the capture card and the network, and lives on four drives. The processor hands the pieces round.",
          "All of it runs on the 12-core: 48 lanes for the cards, 16 for the drives. The 96-core would cost $10,460 more, and every card would sit in the same slot at the same speed.",
          "The money is better spent on the cards. One thing to check first is whether the grading program also does some of its work on the processor; if it does, 24 or 32 cores may be the right middle."],
         [item("cores", "cores-12", 1, "Every slot works with it."), item("graphics", "two-300", 1, "This is where the work happens."), item("other-cards", "capture-card", 1, "Slot 1."),
          item("other-cards", "network-card", 1, "Slot 4."), item("drive-places", "inside-m2", 2, "Working files."), item("drive-places", "front-m2", 2, "Footage that travels."),
          item("memory-fill", "eight-sticks", 1, "Every channel."), item("power-size", "supply-1350", 1, "Two 300 W cards.")],
         [("Lanes in use", "64 of 76"), ("Spent on the processor", "nothing extra")]),
    case("render-studio", "A studio that renders on the processor", "Frames of a film, worked out overnight by every core.",
         ["The renderer uses the processor and all of its cores, night after night. Here the cores are the machine. By Dell's starting clocks the 96-core does about 4.3 times the work of the 12-core.",
          "One small graphics card is enough for the screen, and most slots stay empty. Nobody should talk this buyer out of the large processor because the slots stay the same. If only graphics cards are "
          "needed in quantity, on the other hand, this case takes no more than two of 300 W."],
         [item("cores", "cores-96", 1, "The work is on the processor."), item("graphics", "small-card", 1, "For the screen."), item("drive-places", "inside-m2", 2, "Scenes and frames."),
          item("memory-fill", "eight-sticks", 1, "Large scenes, every channel."), item("power-size", "supply-1000", 1, "One small card.")],
         [("Work against 12 cores", "about 4.3 times"), ("Lanes gained", "none")]),
]
