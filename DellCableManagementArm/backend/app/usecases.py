"""Two rooms full of servers, one that wants the arm and one that doesn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "One server that may not stop", "A hospital keeps its old laboratory system on two servers. The program can't move to another machine while it runs.",
         ["Nobody wants to stop the laboratory for a fan. With the arm the technician pulls the server out, changes the fan and pushes it back, and the laboratory never hears of it.",
          "The guide for these servers allows a fan to be changed while they run, one at a time. The hospital asked before it bought. For another model the answer may be no, and then the arm would save eight of ten "
          "cables and no stop.",
          "The arm goes on the side away from the power supplies. The rack is deep, so the door still closes."],
         [item("rails", "sliding", 2, "The arm needs them."), item("arm", "arm-left", 2, "Away from the supplies."), item("supply", "both-one-side", 2, "Checked on the server itself."),
          item("cables", "short-loop", 2, "Pulled out once on the first day, slowly."), item("rack", "deep-rack", 1, "Door closes over the arm."), item("stop", "must-run", 2, "This decides it.")],
         [("Cables off for a fan", "0 of 10"), ("Stop for a fan", "none"), ("Cost of the arms", "$122.68")]),
    case("web-hall", "Two hundred servers that may", "A web company runs its pages on two hundred equal servers. When one stops, the others take over its visitors.",
         ["A stop costs this company nothing. Its technicians take a server out of the group, pull its four cables and carry it to a bench. Two hundred arms would cost more than $12,000 and carry four cables each.",
          "What they do change every week is power supplies and network cables, and those are at the back. Two hundred arms would hang in front of just that work.",
          "This company should leave the arm out. It spends a little on labels, and it straps the cables to the rack so that the air can pass."],
         [item("rails", "fixed-rails", 200, "Servers are carried to a bench."), item("arm", "no-arm", 200, "The work is at the back."), item("supply", "one-each-side", 200, "One would always be behind an arm."),
          item("cables", "labels", 200, "Four on each server."), item("rack", "shallow-rack", 10, "The door has to close."), item("stop", "may-stop", 200, "The others take over.")],
         [("Cables off for a fan", "4 of 4"), ("Harm done by a stop", "none"), ("Saved by leaving it out", "$12,268")]),
]
