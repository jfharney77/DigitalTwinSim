"""What there is to decide around the switch, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cell-plan", "When the cell is changed", "The choice this twin is about.", "The server has to be switched off for it", ["cell", "years"],
             option("on-a-date", "On a fixed date", "Every four years, say, with other work.", "Nobody has to notice anything."),
             option("on-warning", "When the server warns", "At about 2.7 volts.", "Works if somebody reads warnings about small batteries."),
             option("never", "Never", "Costs nothing until it matters.", "From some year on, whoever pulls the plug leaves no trace.")),
    category("messages", "Which messages are sent on", "The log is in the server. People are elsewhere.", "The entry about a flat cell is marked as information", ["notice", "log"],
             option("send-openings", "Openings", "A mail for each.", "Every repair sends one, and that is a good test."),
             option("send-cell-too", "Openings and the cell", "The line about the flat cell as well.", "Has to be picked out by its code, since it isn't marked as a warning."),
             option("send-none", "None", "The log is read when something has happened.", "By then the cell may have been flat for years.")),
    category("lock", "What holds the lid", "The switch notes and doesn't lock.", "A lock can be opened too, but not without being noticed", ["lid", "switch"],
             option("bezel", "A locked bezel", "Keeps hands off the drives in front.", "The lid is reached from above once the server is pulled out."),
             option("locked-rack", "A locked rack", "Keeps people away from lid and plug.", "Somebody has to keep the key, and a list.")),
    category("who-was-it", "Who was in the room", "The one thing the switch can't know.", "Has to come from somewhere else", ["who"],
             option("door-list", "A list at the door", "Names and times.", "Put beside the log, it says who could have been there."),
             option("camera", "A camera", "Shows what was done as well.", "Rules on privacy apply.")),
    category("false-alarms", "Alarms with nobody there", "The switch only knows open and closed.", "Dell names the cover, the bezel and the cable", ["switch", "lid"],
             option("reseat", "Put the lid on properly", "The usual reason.", "It has to lie flush at every edge."),
             option("check-cable", "Check the switch and its cable", "Press the switch by hand.", "If the message goes away, the cover is to blame.")),
    category("other-watch", "Other kinds of watch", "The switch says that the lid was open and not what was changed.", "Different products", ["server", "log"],
             option("parts-list", "Compare the parts", "Secured Component Verification.", "Finds a part that isn't on the signed list from the factory."),
             option("seals", "Seals for the journey", "Tape and seals on box and pallet.", "For the way to you. The switch is for the years after it.")),
]
