"""What there is to choose around a PN526, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("pen", "Which pen", "The choice this twin is about.", "A pen writes only where the screen listens for one of its kinds", ["pen", "signal-board"],
             option("pn526", "PN526", "Five kinds of signal, $39.99.", "For a mixed collection of laptops, or one you do not know yet."),
             option("one-kind", "A pen for one kind", "Such as the PN5122W for AES and WGP, or the PN350M for MPP.", "As good as the PN526 where every laptop is of that kind."),
             option("pn579x", "PN579X, already in the drawer", "AES and MPP, changed over by holding both buttons.", "Comes set to AES. Tell people about the buttons.")),
    category("screens", "Which laptops", "The other half of the pair.", "A touch screen without pen support notices no pen at all", ["glass-aes", "glass-mpp", "glass-usi", "laptops-aes", "laptops-mpp", "laptops-usi"],
             option("aes-screens", "Screens for AES or WGP", "Battery up to 12 months.", "Dell's settings program for pens works here."),
             option("mpp-screens", "Screens for MPP", "Battery up to 8 months.", "Dell's settings program does not work with this pen here."),
             option("usi-screens", "Screens for USI", "Chromebooks.", "No settings program either."),
             option("no-pen-screens", "Screens for fingers only", "No pen writes on them.", "Look for pen support in the laptop's data sheet before buying pens.")),
    category("batteries", "Batteries", "One AAAA in each pen.", "A small size that many shops do not keep", ["battery", "months"],
             option("spare-drawer", "A drawer of AAAA batteries", "One for each pen each year, and one more for each pen on MPP.", "An empty pen gives no message, so change them by the calendar."),
             option("as-they-fail", "One when a pen goes quiet", "Nothing to plan.", "Every empty pen looks like a broken one first.")),
    category("tips", "Tips", "The part that wears down.", "Spare tips and a tool are in the box", ["tip"],
             option("box-tips", "The spares from the box", "Enough to begin with.", "Keep the tool that pulls the old tip."),
             option("more-tips", "A further set", "For people who write all day.", "Check that the set is for this pen.")),
    category("buttons", "What the buttons do", "The lower one rubs out, the upper one opens a menu.", "Changed only in Dell's settings program, on AES and WGP laptops", ["button-low", "button-high"],
             option("buttons-default", "As delivered", "Works on every laptop.", "The same everywhere, which suits pens that change hands."),
             option("buttons-own", "Set by each person", "For drawing programs.", "Not on USI and MPP laptops.")),
    category("sharing", "Whose pen it is", "One for each person, or one for each room.", "A shared pen meets every kind of screen", ["pen"],
             option("own-pen", "One for each laptop", "The kind of screen is always the same.", "Here a pen for one kind can do."),
             option("shared-pens", "A box of pens in the room", "Nobody has to know which pen is which.", "This is where five kinds are worth the money.")),
]
