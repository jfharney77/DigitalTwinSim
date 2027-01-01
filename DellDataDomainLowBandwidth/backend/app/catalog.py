"""What there is to choose for a copy between two stores, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("setting", "The function itself", "Set for each copy and not for the machine.", "Both machines need work to spare", ["compare", "rebuild"],
             option("on", "On", "Only differences are sent.", "For a line below 6 Mb/s."),
             option("off", "Off", "Every new piece is sent whole.", "For everything faster.")),
    category("wan", "The line", "It decides who waits for whom.", "Dell's limit is 6 Mb/s", ["wire", "sign"],
             option("thin", "5 Mb/s", "The machines wait for the line.", "Comparing pays."),
             option("fast", "100 Mb/s", "The line waits for the machines.", "Comparing costs time."),
             option("first-seed", "No line at all, for the first copy", "Both stores in one room, then a van.", "1,000 GB over 5 Mb/s would take 444 hours.")),
    category("change-rate", "How much is new each night", "The function can only work on what is new.", "Dell names 96% as the end of its use", ["pile", "known"],
             option("some-new", "95% there already", "50 of 1,000 GB are new.", "Enough to be worth comparing."),
             option("hardly-new", "98% there already", "20 GB are new.", "Over 5 Mb/s they go through in 8.9 hours without any help.")),
    category("likeness", "How alike old and new are", "Nobody can say before it has run.", "The dial has to average 2.00", ["dial"],
             option("much-alike", "Changed files", "Databases and documents that people edit.", "The builders of the function report a further factor of more than 2 for half of their customers."),
             option("little-alike", "Pictures, films and packed files", "New ones look like nothing old.", "The dial stays low, and the function should be off.")),
    category("watching", "Who watches the dial", "A setting like this is easily forgotten.", "Look over several weeks", ["dial", "clock"],
             option("every-month", "A look each month", "The dial and the use of the line.", "Two numbers in the history of copies."),
             option("after-new-line", "A look when the line changes", "The moment at which it turns from help to hindrance.", "Put it on the list for the day of the new line.")),
]
