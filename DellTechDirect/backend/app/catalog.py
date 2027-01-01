"""What there is to choose for a company that wants to order its own spare parts."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("road", "Which faults go by form", "The choice this twin is about.", "The form asks nothing, so your own knowledge is the only check", ["form", "questions", "faults"],
             option("known-only", "The ones you have seen before", "The rest by telephone.", "13 hours and three wrong parts in the example."),
             option("all-form", "All of them", "The fastest way to order.", "Five hours, and ten wrong parts."),
             option("all-phone", "None", "Dell asks its questions every time.", "45 hours, and three wrong parts.")),
    category("training", "Who may order", "Each person takes Dell's free course.", "Nobody orders before passing it", ["course"],
             option("one-person", "One person", "Quickly set up.", "Orders stop when that person is on holiday."),
             option("whole-desk", "Everyone at the help desk", "A few hours each.", "People leave, and the course has to be taken by the next one.")),
    category("how", "Form or program", "An order can come from a person or from software.", "Somebody has to write the rule and read what it orders", ["form", "program"],
             option("by-person", "A person fills in the form", "Three minutes with a head attached.", "The usual way."),
             option("by-program", "A program orders", "No minutes at all.", "Only for faults with a clear sign, and with a limit for each day.")),
    category("fitting", "Who fits the part", "The part comes, and somebody has to put it in.", "Your own people, or a technician from Dell if the warranty has it", ["van"],
             option("own-hands", "Your own people", "The part alone is sent.", "Quick if they sit next door."),
             option("dells-hands", "A technician comes", "The part and the person arrive together.", "Depends on the warranty that was bought.")),
    category("paid", "Being paid for the work", "Dell pays firms that repair for it.", "A fee of $1,500 a year", ["van", "hours"],
             option("no-payment", "Without", "Nothing to pay, nothing to bill.", "Right for most companies with their own laptops."),
             option("with-payment", "With the programme", "Dell pays for each repair.", "Has to bring in more than its fee. Meant for repair firms and very large users.")),
    category("machines", "What is broken", "Not everything can be ordered by form.", "In warranty, and on Dell's list", ["faults", "ring-up"],
             option("laptops", "Laptops and desktops", "Nearly all of them.", "What most orders are for."),
             option("servers", "PowerEdge servers", "Covered, with some special models left out.", "Dell asks for the server's own log."),
             option("storage", "Storage", "Mostly left out.", "Ring up.")),
]
