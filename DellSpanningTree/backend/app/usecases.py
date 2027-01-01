"""Two networks with a ring in them. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("school", "Three buildings of a school", "A school joins three buildings with one cable along each side of the yard.",
         ["Here the held cable is no waste. The three together carry 300 Gb/s, the school uses a few, and what matters is that lessons go on when an excavator finds one of the cables. With one tree two cables are in use, and the third takes "
          "over by itself.",
          "The one thing to set is the head. The switch in the main building gets a lower priority, so that an old switch in a classroom can't turn the whole network round. Root guard on the classroom ports closes that door "
          "a second time."],
         [item("tree", "one-tree", 1, "Plenty of speed, and nothing to explain."), item("head", "by-hand", 1, "The main building."), item("guard", "root-guard", 1, "On the classroom ports."),
          item("edge", "edge-port", 1, "For the classroom PCs."), item("speed", "rapid", 1, "As delivered.")],
         [("In use", "200 of 300 Gb/s"), ("After one torn cable", "still 200 Gb/s")]),
    case("render-farm", "A studio that needs every cable", "A film studio moves large files between three rooms all day and has asked why a third of its cables do nothing.",
         ["Two trees help a little. With one head for half of the VLANs and another for the rest, all three cables carry something. But a single large transfer lives in one VLAN, and for it there are still only two cables of the three. In the "
          "half with C as head, room A reaches room B through C.",
          "For this studio the tree is the wrong tool. Two switches joined as a VLT pair look like one to everybody else, so there is no ring to break and no cable to hold back. The tree stays on behind it, as a guard against the "
          "cable that somebody plugs in by mistake."],
         [item("pair", "vlt", 1, "No cable stands still."), item("tree", "one-tree", 1, "As a safety net."), item("head", "by-hand", 1, "One of the pair."), item("guard", "root-guard", 1, "At the edges.")],
         [("With two trees", "300 in use, 200 for each VLAN"), ("With a VLT pair", "nothing held back between the pair")]),
]
