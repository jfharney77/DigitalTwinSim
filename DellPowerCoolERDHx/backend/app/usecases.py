"""Two halls, one with too little cooling and one with plenty. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("old-hall", "An old hall and one new rack", "A research institute wants one rack with eight servers for AI. Its hall is thirty years old, and the air conditioner has 16 kW to spare.",
         ["Eight servers make 64 kW. The hall can take two of them. To run all eight in open racks, the institute would have to spread them over several halls or replace the air conditioner.",
          "A closed rack gives the hall nothing. It needs a water pipe to the roof and a tower there, and the air conditioner stays as it is. In an old building the pipe can be the hard part, so that is where the "
          "institute should ask for the first quote.",
          "The institute can live with a night on which the servers switch off, because a computation can be started again. Before it signs, it should ask Dell how many fans may fail, and test the switching off once."],
         [item("rack", "closed-rack", 1, "The hall can't take more than two servers."), item("source", "with-tower", 1, "No chiller has to be bought."), item("inlet", "class-a3", 8, "All parts checked for 40 °C."),
          item("chips", "air-only", 8, "64 kW, and the rack may take 80."), item("watching", "controller", 1, "Leaks are the new risk in an old hall."), item("failure", "switch-off", 1, "Work can be started again.")],
         [("Heat into the old hall", "none"), ("Servers that run", "8 of 8, where the hall alone allows 2"), ("To ask first", "the pipe to the roof")]),
    case("small-office", "Two servers and a cool room", "An engineering office runs two servers of 8 kW in a room that is well cooled.",
         ["Two servers make 16 kW, and the room can take that. The open rack does the job today without a drop of water.",
          "A closed rack would save this office some electricity in the air conditioner. For that it would need a pipe, a tower and somebody who looks after both, and it would swap a room that forgives an hour without "
          "cooling for a rack that forgives nothing. This buyer should not buy the door.",
          "The picture changes with the third server. Then the room is over its limit, and an ordinary door with the building's chilled water, if there is any, is the next step."],
         [item("rack", "open-rack", 1, "16 kW is what the room can take."), item("source", "with-chiller", 1, "The room's air conditioner, as before."), item("inlet", "class-a2", 2, "The room is at 25 °C."),
          item("chips", "air-only", 2, "Nothing here needs more."), item("watching", "own-system", 1, "A thermometer with an alarm."), item("failure", "switch-off", 1, "The room gives time to react.")],
         [("Servers that run", "2 of 2"), ("Pipes needed", "none"), ("Buy the door", "not before the third server")]),
]
