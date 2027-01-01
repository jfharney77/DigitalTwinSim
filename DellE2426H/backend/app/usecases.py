"""One buyer who needs the blue socket, and one who should leave it alone. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("workshop", "A measuring machine from 2008", "A tool maker's old monitor has died. The machine beside it has one socket for a picture, and it is blue.",
         ["Nobody replaces a working measuring machine for the sake of a cable. A new monitor with a VGA socket costs far less, and this one still has it.",
          "The machine always shows the same program in the same size, so the setting has to be found once. They open its list of results, black figures on white, press Auto Adjust and "
          "leave it. In the panel under the map they can see why the start screen, a dark logo, would have been the wrong moment.",
          "They buy a short, thick cable with it. With a poor one, half of each point is change, and a cut that comes a quarter of a point late already blurs the lot."],
         [item("socket", "use-vga", 1, "The machine has nothing else."), item("cable", "short-shielded", 1, "It lies next to a large motor."), item("count", "count-auto", 1, "Once, over text."),
          item("phase", "phase-hand", 1, "A last touch for the small figures."), item("pattern", "text-page", 1, "The list of results."), item("model", "e2426h", 1, "Nobody moves it.")],
         [("Beats counted", "2,200"), ("Blurred points", "none"), ("Pictures a second", "60, plenty here")]),
    case("new-office", "Forty desks, and a drawer of old cables", "An office buys forty of these monitors for new laptops. Somebody finds a box of blue cables and wants to save the money.",
         ["The laptops have HDMI. To use the blue cables each would need an adapter that turns numbers into a wave, so that the monitor can guess the numbers again. That is forty chances of "
          "a blurred band, and 60 pictures a second where the monitor can do 120.",
          "An HDMI cable costs a few dollars. This office should throw the blue ones away. If none of its machines has a blue socket, it doesn't need a monitor with one either and can choose by "
          "stand and price alone."],
         [item("socket", "use-hdmi", 40, "Both ends have it."), item("adapter", "no-adapter", 40, "Nothing in between."), item("model", "e2426hs", 40, "People of different heights share desks.")],
         [("Blurred points", "none, and nothing to set"), ("Pictures a second", "120"), ("Blue cables used", "none")]),
]
