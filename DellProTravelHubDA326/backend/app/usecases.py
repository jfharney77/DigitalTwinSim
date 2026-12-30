"""Two travellers, one with watts to spare and one without. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("presenter", "Somebody who presents in other people's rooms", "Needs a screen socket and a network cable in a new room every day, and carries a 100 W charger.",
         ["The charger goes into the hub, the hub into the laptop, the projector and the network cable into the hub. One cable to pull when the hour is over. Of 100 W the laptop is offered up to 85, by Dell's own figure, "
          "and it wants 65.",
          "That leaves 20 W above what the laptop asks for, so the hub's share costs this buyer nothing at all. It is what the hub was made for."],
         [item("charger", "other-100", 1, "Up to 85 W are left for the laptop."), item("path", "through-hub", 1, "One cable."), item("screens", "one-screen", 1, "The room's projector."),
          item("devices", "light", 1, "Network and a clicker."), item("laptop", "thin", 1, "Wants 65 W."), item("instead", "travel-hub", 1, "It has to fit the bag.")],
         [("Offered to the laptop", "up to 85 W"), ("Above what it wants", "20 W")]),
    case("hotel-worker", "Somebody who works in hotels", "Has the same laptop, the 65 W charger that came with it, and slow evenings.",
         ["Through the hub about 50 W are left, if the hub keeps as much of a small charger as of a big one. The laptop slows down under 60. It works, and by midnight it isn't full. The message on the screen talks about the "
          "charger, so this traveller has already bought a second one of the same kind. That didn't help.",
          "Two things do. At night the charger goes straight into the laptop, which costs nothing. Or a 100 W charger goes into the bag. A dearer hub would change nothing: any hub that has no supply of its own takes its "
          "share from yours."],
         [item("charger", "small-65", 1, "What came with the laptop."), item("path", "straight-in", 1, "Overnight."), item("screens", "one-screen", 1, "The hotel's television."),
          item("devices", "light", 1, "A mouse."), item("laptop", "thin", 1, "Full speed from 60 W."), item("instead", "travel-hub", 1, "Keep it, for the sockets.")],
         [("Offered through the hub", "50 W, inferred"), ("Offered straight in", "65 W"), ("Cost of the cure", "nothing")]),
]
