"""Two buyers: a site that needs this switch, and an office that doesn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("works-site", "A works site with a long fence", "24 cameras, six at the main house and 18 along two kilometres of fence.",
         ["Copper reaches six of them. For the other 18 this switch is the right box: 18 of its 24 sockets are used, and six are left for later. The plugs alone are 36 at $730, which is $26,280.",
          "The plan has to hold a second list, and it is easily forgotten: 18 sockets on the spot, 18 fuses and, for the gate, a battery. The site should ask the electrician and the digger on the same day, so "
          "that the power cable goes into the same trench as the fibre."],
         [item("lines", "copper-line", 6, "Everything within 100 m."), item("lines", "fibre-line", 18, "The rest of the fence."), item("plugs", "lx", 36, "Two for each line."),
          item("local-power", "electrician", 18, "One for each far camera."), item("local-power", "own-battery", 2, "For the two gates."), item("near-switch", "e3248p", 1, "Feeds the six near ones."),
          item("house-power", "two-supplies", 1, "18 lines hang on it."), item("far-end", "converter", 18, "The cameras take copper.")],
         [("Sockets in use", "18 of 24"), ("Plugs", "36, or $26,280"), ("Sockets for the electrician", "18")]),
    case("office", "An office on two floors", "24 cameras and telephones, all of them within 60 metres of the cupboard with the network.",
         ["Nothing here is out of reach for copper. With this switch every one of the 24 would need two plugs, a converter and a socket on the wall, and would go dark with the lights.",
          "A switch with copper sockets that sends power does all of it with one cable each, and one battery in the cupboard covers everybody. This is the wrong switch for them, and its sister with 48 copper sockets is "
          "the right one."],
         [item("near-switch", "e3248p", 1, "Data and power for all 24."), item("lines", "copper-line", 24, "None is longer than 60 m.")],
         [("Beyond 100 m", "none"), ("Sockets for the electrician", "none"), ("Advice", "buy the copper sister")]),
]
