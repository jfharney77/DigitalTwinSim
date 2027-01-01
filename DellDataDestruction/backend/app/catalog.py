"""What there is to choose when a room of drives is given up, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("inventory", "The company's own list", "The choice this twin is about.", "It has to be written before the first drive is pulled", ["own-list", "compare"],
             option("by-hand", "Written by hand", "Reliable and slow.", "Somebody opens every server, the lent ones too."),
             option("from-software", "From a management program", "Quick for all servers it knows.", "A drive in a drawer isn't in any program."),
             option("no-list", "None", "Saves days of work.", "Then nobody can ever say that something is missing.")),
    category("way", "What happens to the drives", "Gone, or used again.", "Wiping needs drives that still work", ["shredder"],
             option("shred", "Shred them", "Working or not, any make.", "Nothing is left to sell."),
             option("wipe", "Wipe them", "They can be sold or used again.", "A broken drive can't be wiped and has to be shredded after all.")),
    category("size", "How many at a time", "The service is made for rooms and not for a handful.", "At least 200 pieces, or additional fees", ["table"],
             option("one-visit", "Everything in one visit", "The cheapest way.", "It only works if everything is there on the day."),
             option("second-visit", "A second visit for the rest", "For what turns up later.", "Fees come on top when it is a few pieces."),
             option("collect", "Collect them until it is worth it", "A locked cabinet for what turns up.", "It has to be guarded and listed too.")),
    category("removal", "Getting the drives out", "They have to lie on the table loose.", "Dell does it for a fee", ["table"],
             option("own-people", "The company does it", "Costs only time.", "A good moment to tick them off on the own list."),
             option("dell-pulls", "Dell does it", "Asked for in advance.", "Costs extra.")),
    category("labels", "Drives without a readable number", "Torn or burned labels.", "The number is noted where it can be seen", ["dell-list"],
             option("note-before", "Read the number before", "A working drive tells its number to the server.", "Write it on the drive with a pen."),
             option("just-count", "Let them be counted", "No work.", "Each one hides a missing drive among the open lines.")),
    category("witness", "The person on site", "Somebody from the company has to be there every day.", "They sign for the count", ["signature"],
             option("knows-room", "Someone who knows the room", "Notices when a server is missing.", "Two days of their time."),
             option("whoever", "Whoever has time", "Can count and sign.", "Won't ask where the third server has gone.")),
]
