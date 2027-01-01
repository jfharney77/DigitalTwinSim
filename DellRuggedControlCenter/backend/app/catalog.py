"""What there is to decide about Stealth Mode, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("ticks", "What is ticked", "The choice this twin is about.", "Nine boxes, and the button reaches no others", ["list"],
             option("all-nine", "All nine", "Dark, quiet and off the air.", "Nothing can reach the user by radio either."),
             option("all-but-mobile", "All but the mobile network", "Dark and quiet, and still in touch.", "The masts still hear it, so it is a choice and must be a known one."),
             option("seen-and-heard", "Only screen, lamps, speaker and fans", "Hides the laptop from people nearby.", "All five radios stay on.")),
    category("display", "The screen", "The only entry with a level.", "Off, or a level chosen beforehand", ["screen"],
             option("screen-off", "Off", "No light at all.", "The user can't see what the laptop is doing."),
             option("screen-dim", "A very dim level", "Readable close up in full darkness.", "It is still a light, and somebody close can see it.")),
    category("restart", "After a restart", "A separate switch in the program.", "Without it a restart brings everything back", ["restart-switch"],
             option("stay-dark", "Stay dark", "The chosen functions stay off after a restart.", "Dell recommends it, with the program set to start by itself."),
             option("come-back", "Come back lit", "A restart ends the mode.", "Easier for an office laptop, and wrong for a night watch.")),
    category("trigger", "The button", "Dell's laptops have programmable buttons.", "One must be given this job before it does anything", ["button"],
             option("one-button", "One button for the mode", "The same button starts and ends it.", "Tell every user which one it is."),
             option("no-button", "No button for it", "Nobody can start the mode by accident.", "The right choice where nobody works in the dark.")),
    category("owner", "Who fills in the list", "The list is filled in long before it is needed.", "One wrong list is copied to every laptop", ["list", "button"],
             option("admin-list", "The administrator, and locked", "The same list on every laptop.", "Users can't untick a box, and can't add one that was forgotten."),
             option("user-list", "Each user", "Everyone sets their own.", "Every laptop has to be checked by itself.")),
    category("check", "How to check it", "Looking at the laptop proves only half.", "A dark laptop says nothing about its radios", ["eye", "ear", "receiver"],
             option("read-list", "Read the list again", "Costs a minute.", "Do it after every update of the program, since the list may change."),
             option("with-receiver", "Test with a receiver", "Shows what is really on the air.", "Needs equipment and someone who can use it.")),
]
