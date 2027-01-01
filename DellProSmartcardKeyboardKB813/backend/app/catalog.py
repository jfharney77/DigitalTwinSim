"""What there is to choose around a keyboard with a card slot, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("setting", "What Windows does", "The choice this twin is about.", "Until someone changes it, nothing happens", ["set-nothing", "set-lock", "set-sign-off"],
             option("do-nothing", "Do nothing", "How Windows comes.", "The card is then only a way to sign in."),
             option("lock-pc", "Lock the PC", "For a desk with one owner.", "The programs keep running behind the lock."),
             option("sign-off", "Sign the user off", "For a PC that several people share.", "Everything is closed. What wasn't saved may be gone.")),
    category("watcher", "The service behind the setting", "A small program in Windows that notices the card.", "Without it the setting has no effect", ["service"],
             option("automatic", "Starts with Windows", "What Microsoft advises.", "Set once for all PCs, together with the setting."),
             option("left-alone", "Left as it is", "Easy to overlook.", "If it isn't running, a setting of \"lock\" locks nothing.")),
    category("card", "The badge", "What goes into the slot.", "The keyboard reads only cards with contacts", ["badge", "slot"],
             option("both-chips", "One badge for doors and PC", "The plan only works with this one.", "It has to hold both kinds of chip if the doors read it from a distance."),
             option("two-cards", "A separate card for the PC", "Cheaper to start with.", "Nobody needs it at the door, so it stays in the slot.")),
    category("doors", "Doors and machines", "What makes people take the badge along.", "Each one that asks for the badge covers an outing", ["door", "canteen", "printer"],
             option("all-doors", "Every way out asks for it", "No outing without the badge.", "Until somebody holds the door open."),
             option("open-plan", "Open doors", "Pleasant, and no help here.", "The badge stays in the slot all day.")),
    category("net", "A second net", "For the time when the badge stays behind.", "It only helps after the time has passed", ["pc"],
             option("screen-timer", "Lock after some idle minutes", "Windows can do it with any keyboard.", "The PC is open until the time is up."),
             option("no-timer", "None", "As in the story here.", "A forgotten badge leaves the PC open until its owner is back.")),
    category("spare-badge", "A forgotten badge", "It will happen.", "Nobody gets in without one, the owner included", ["spare"],
             option("reception", "Reception makes a spare", "In this story it takes an hour.", "The old badge should be blocked for the day."),
             option("password-way", "A password still works", "Quicker.", "Windows watches the card that was used to sign in, so that day no card locks the PC.")),
]
