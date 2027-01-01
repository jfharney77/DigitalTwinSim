"""What there is to choose around signing in at a desk, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("sign-in", "How people sign in at a desktop PC", "The choice this twin is about.", "The PIN stays as the way back in every case", ["guard", "room", "pin"],
             option("this-mouse", "This mouse", "A finger, with the protection on.", "Known at one PC only."),
             option("only-pin", "Only a PIN", "Costs nothing.", "Works everywhere the PIN was set up, and others can look over your shoulder."),
             option("security-key", "A security key on the key ring", "A small stick that you carry with you.", "Works at every desk. It can be lost, so everybody needs a spare."),
             option("uncertified", "A reader without a certificate", "Cheaper, and there are many.", "Works only with the protection off, for everybody at that PC.")),
    category("switch", "Who may switch the protection off", "It's a setting for the whole PC.", "Switching it either way deletes fingers and passkeys", ["guard"],
             option("anyone-admin", "Whoever is administrator of the PC", "As Windows comes.", "One annoyed person is enough."),
             option("company", "Only the company's IT", "Set from afar for all PCs.", "Then somebody has to answer when a camera doesn't work.")),
    category("passkeys", "Passkeys made earlier", "They replace passwords on websites.", "Those made without protection are removed", ["account"],
             option("make-again", "Make them again after the change", "A few minutes for each person.", "Plan it for a quiet day, and tell people beforehand."),
             option("synced", "Keep them in a password manager", "They survive a change of PC.", "They are then as safe as that manager.")),
    category("camera", "Signing in with your face", "The other way without typing.", "External cameras aren't supported by the strict sign-in", ["guard", "room"],
             option("built-in-camera", "A camera built into the PC", "Laptops and all-in-one PCs often have one.", "Check that it is made for the strict sign-in."),
             option("no-camera", "No face, only a finger", "What a desktop PC with this mouse does.", "A webcam still works for calls.")),
    category("sharing", "Several people at one PC", "Each has an account of their own.", "The lowest level of protection counts for all of them", ["chip", "people"],
             option("one-each", "One person to a desk", "Set up once and forget it.", "What this mouse is made for."),
             option("shared-desk", "A few people who share a PC", "Each sets up a finger on the same mouse.", "Dell's pages that could be read don't say how many fingers fit."),
             option("no-own-desk", "Nobody has a desk of their own", "A new PC every morning.", "Take a key or a card instead of this mouse.")),
    category("passing-on", "When the mouse gets a new owner", "It may still remember a finger.", "How to empty it isn't on the pages that were read", ["chip"],
             option("remove-first", "Remove the finger in Windows first", "Before it leaves the desk.", "Windows has a button for it in the sign-in options."),
             option("keep-inside", "Give it only to colleagues", "The finger never leaves the chip.", "It's of no use to the next person, and it still doesn't belong to them.")),
]
