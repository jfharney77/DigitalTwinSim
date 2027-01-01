"""What there is to choose around SMB encryption, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("first", "The first setting", "Seal the lines of everyone who can.", "Off as delivered", ["encrypt", "sealed-line"],
             option("encrypt-off", "Off", "Everything travels in the open.", "As delivered. Bearable only on a network that nobody else can get into."),
             option("encrypt-on", "On", "Everyone with SMB3 is sealed.", "The others are let in as before. It costs some speed: one administrator gained about 15% by switching it off.")),
    category("second", "The second setting", "What becomes of those who can't.", "No effect while the first is off", ["reject", "open-line"],
             option("reject-off", "Let them in", "Nobody stops working.", "Their files can be read along, and nothing tells you."),
             option("reject-on", "Turn them away", "Nothing can be read along.", "Old servers, scanners and machines stop working on the same day.")),
    category("where", "Where it is set", "For the whole box or for one zone.", "The zone outranks the box", ["main-zone", "side-zone", "reject"],
             option("whole-box", "For the whole box", "One place to look.", "It doesn't count where a zone has a value of its own, even one that nobody ever chose."),
             option("per-zone", "For each access zone", "Different rules for different people.", "More to look after. This is how the old ones get a side door.")),
    category("old-ones", "The old machines", "What to do with the eight.", "None of them can learn SMB3 by a setting on the box", ["scanner", "computers"],
             option("replace", "Replace them", "The only way that ends the matter.", "Dear for a machine in the workshop that is meant to run for 20 years."),
             option("side-door", "A zone with one folder", "They keep working.", "What is in that folder can still be read along."),
             option("go-between", "A newer computer in between", "Takes the files from the old machine by another way and passes them on sealed.", "One more computer to look after, and a short stretch that is still open.")),
    category("check", "How you check it", "Is everything really sealed?", "The setting alone doesn't say", ["computers", "encrypt"],
             option("look-at-setting", "Look at the setting", "Says what is allowed.", "It is on even while eight computers send in the open."),
             option("look-at-sessions", "List the sessions", "isi smb sessions list shows what each connected computer speaks.", "Do it after everybody has connected anew, and again on another day. A scanner isn't always connected.")),
    category("switching", "How you switch", "From one state to the next.", "Old sessions live on for a while", ["sealed-line", "computers"],
             option("gently", "Let them reconnect by themselves", "Nobody is thrown out.", "For a while some are sealed and some aren't. After switching off, one administrator saw old sessions for more than 20 minutes."),
             option("test-first", "On a test share first", "Dell's own advice.", "Shows who complains, before the whole company does.")),
]
