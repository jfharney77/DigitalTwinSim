"""What can be in a slot, and what follows from it."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("empty-slot", "What goes into an empty slot", "The choice this twin is about.", "Dell: a blank in every empty slot", ["slots"],
             option("blank", "A blank", "A plastic frame that closes the slot.", "Costs next to nothing and comes with the server."),
             option("open", "Nothing", "The slot stays open.", "The air takes this way, and the drives beside it get less."),
             option("other-blank", "A blank from an older server", "It may look right.", "The T550's manual says that mixing generations isn't supported.")),
    category("drives", "How many drives", "The fewer there are, the more the blanks matter.", "24 slots in this story", ["slots", "each-drive"],
             option("full", "All 24", "No blank is needed.", "Each drive has the least air here, and it has to be enough."),
             option("some", "Eight of 24", "16 blanks.", "With them, each drive has twice the air of a full server."),
             option("very-few", "Two of 24", "22 blanks.", "Most of the front is plastic. Without it, hardly any air would pass the two drives.")),
    category("warm-server", "When the server gets warm", "The fans turn faster by themselves.", "Power goes with the cube of the speed", ["fans", "fan-power"],
             option("faster", "Let them turn", "Loud, and it costs power.", "Twice as fast takes about eight times the power and doesn't change the shares."),
             option("look", "Look at the front", "See whether something is missing.", "Takes a minute. Dell's article on noisy fans names ten causes, from a missing fan to dust. A missing blank isn't in its list, and looking for one costs nothing.")),
    category("swap", "Changing a drive", "One slot is open for a moment.", "No time limit was found for an open slot", ["slots", "shelf"],
             option("have-it-ready", "New drive in hand first", "Then pull out the old one.", "The slot is open for seconds."),
             option("pull-first", "Pull it out and go and look", "The slot stays open meanwhile.", "Put a blank in until the new drive comes.")),
    category("spares", "Where the spare blanks live", "Every drive that is added sets one free.", "Same generation as the server", ["shelf"],
             option("labeled-box", "In a box with the model's name on it", "Found when a drive is taken out for good.", "Takes up one drawer."),
             option("trash", "In the trash", "Nobody needs it today.", "The next empty slot stays open.")),
    category("second-processor", "Adding a processor", "Blanks and fans belong together.", "Often a fan has to be added as well", ["fans"],
             option("one-processor", "One processor", "Blanks sit in the places of the second one.", "They guide the air just as those at the front do."),
             option("two-processors", "Two processors", "These blanks come out.", "Dell's article says that a fan often has to go in with it.")),
]
