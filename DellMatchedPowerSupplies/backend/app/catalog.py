"""What there is to choose around two supplies and a cupboard, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("output", "Output of the pair", "How many watts each can give.", "Both the same, and one has to carry the server alone", ["left-supply", "right-supply"],
             option("just-enough", "The smallest that carries all", "1,100 W for a server of 900.", "Cheaper, and it works harder on the day that counts."),
             option("one-size-up", "One size more", "Room for more memory or a card later.", "Has to be chosen at the start. Changing later means switching the server off.")),
    category("sameness", "What alike means", "More than the number of watts.", "One difference is enough to be refused", ["alike"],
             option("same-kind", "Same type and output", "What Dell asks for.", "Compare the labels and not the shape."),
             option("older-one", "One from an older server", "Same watts, other generation.", "Refused as well, by Dell's manual.")),
    category("mains", "The two cords", "Where they are plugged in.", "Both at the same voltage", ["left-cord", "right-cord"],
             option("same-voltage", "Two feeds of the same voltage", "One may fail.", "The way to do it."),
             option("mixed-voltage", "One on 120 V, one on 208 V", "Easy to do by mistake.", "From 1,100 W up like supplies then count as unlike, and neither covers for the other.")),
    category("spares", "What lies in the cupboard", "The spare for a Friday evening.", "A wrong spare is no spare", ["cupboard", "spare-same", "spare-strong"],
             option("one-of-each", "One for each kind in use", "Fits whatever dies.", "Three kinds of servers, three spares."),
             option("one-strong", "One strong one for all", "Seems clever.", "It fits every slot and helps in none."),
             option("next-day", "None, but a contract", "The part comes when it is needed.", "Until then the server hangs on one supply.")),
    category("repair", "When one has died", "Which one to touch.", "Never the one that is working", ["left-light", "right-light"],
             option("replace-blinking", "Take out the one that blinks", "As Dell's manual says.", "The server doesn't notice."),
             option("make-a-pair", "Take out the other one", "To make a pair of the new kind.", "Can bring the server down at once.")),
    category("upgrade", "To a stronger pair", "For a server that has grown.", "Needs both supplies and a planned stop", ["server", "spare-strong", "spare-strong-2"],
             option("planned-stop", "Switch it off, change both", "A few minutes, at an hour of your choice.", "Then it starts with two alike."),
             option("while-running", "One after the other", "Without a stop, one thinks.", "The server refuses the first and loses the second.")),
]
