"""Two rooms: one where somebody collects the plastic, and one where the blanks wouldn't help. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("half-empty-servers", "Ten servers with eight drives each", "A design office bought servers with room to grow. 160 slots are empty.",
         ["Ten servers with 16 empty slots each need 160 blanks. They came with the servers. Over two years about half of them went missing, a few at each repair.",
          "In the model, eight of 16 slots left open draw two thirds of the air, and each drive gets a third of what it had. Nobody saw a fault. What people noticed was that the room had become louder.",
          "The office orders the missing blanks for the right model and puts a box for them beside the cabinet. Nothing else has to be changed."],
         [item("empty-slot", "blank", 160, "One for each empty slot."), item("drives", "some", 10, "Eight of 24 in each server."), item("warm-server", "look", 1, "Before anybody turns to the fans."),
          item("swap", "have-it-ready", 1, "As a habit."), item("spares", "labeled-box", 1, "With the model's name on it."), item("second-processor", "two-processors", 10, "All of them have two.")],
         [("Empty slots", "160"), ("Air for each drive, half the blanks missing", "about a third, in the model"), ("What is needed", "80 pieces of plastic")]),
    case("full-servers", "Two servers with every slot in use", "A video archive whose servers are loud although nothing is missing.",
         ["Both servers have 24 drives. There is no empty slot, and so a blank would have no place to go. The loudness has another cause.",
          "This owner shouldn't buy blanks. Dell's article on noisy fans is the better place to begin, and a part that isn't certified, dust and a warm room are among the things it names. "
          "Each drive gets the least air in a full server, so the temperature of the room matters more here.",
          "One thing is worth keeping in mind: if a drive is taken out for good, its slot needs a blank from that day on. So two belong in the drawer."],
         [item("drives", "full", 2, "No empty slot."), item("empty-slot", "blank", 2, "Only as a spare."), item("warm-server", "look", 1, "For another cause."),
          item("swap", "have-it-ready", 1, "A full server has the least air to spare."), item("spares", "labeled-box", 1, "With two blanks in it.")],
         [("Empty slots", "none"), ("Air for each drive", "3.1 parts, in the model"), ("Blanks that would help", "none")]),
]
