"""What there is to choose around a sealed delivery, and what each choice leaves open."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("seals", "Seals", "Ordered with the PCs, for a fee.", "In North America only, says Dell's sheet", ["sealing", "pallets", "boxes"],
             option("both-seals", "Box tape and pallet seals", "One inside the other.", "Ten looks for ten good pallets, and 50 more for each that was opened."),
             option("tape-only", "Box tape alone", "Says the most about each PC.", "In this story it takes 500 looks to know as much."),
             option("no-seals", "None", "Ordinary tape and wrapping.", "Whoever opens a box can close it again.")),
    category("looking", "The look at the door", "Your side of the bargain.", "Has to happen before the unpacking", ["checker", "door"],
             option("before-unpacking", "A fixed step on arrival", "No pallet is unpacked until somebody has signed.", "Write down who looked, and when."),
             option("when-time-allows", "When there is time", "Works on quiet days.", "On the busy ones the strips are in the bin first.")),
    category("broken", "What to do about a broken seal", "Decide it before one arrives.", "Dell's sheet gives no steps", ["checker", "known"],
             option("set-aside", "Set the pallet aside and look at the boxes", "Fifty looks answer most of the question.", "Take a picture of the strip first."),
             option("send-back-pallet", "Refuse the pallet", "Safest, and slow.", "Ask your Dell contact beforehand how that would go.")),
    category("inside", "What is inside the box", "A seal can't see it.", "Only a check of the parts can", ["boxes", "factory"],
             option("parts-check", "Comparison with the factory's list", "Dell calls it Secured Component Verification.", "The cloud form is offered worldwide, also without seals."),
             option("no-parts-check", "Trust the whole tape", "Enough for most offices.", "Says nothing about what happened before the tape went on.")),
    category("drives", "The drives", "What may be on them on arrival.", "An extra of its own", ["boxes"],
             option("wiped-drive", "Wiped before delivery", "By the standard NIST SP 800-88.", "A drive that can't be wiped is destroyed."),
             option("as-built", "As they leave the factory", "The usual way.", "Most companies load their own system anyway.")),
    category("truck", "The truck", "Another layer around the pallets.", "For loads that go to one customer", ["port", "customs"],
             option("numbered-bolt", "A numbered bolt on the doors", "You compare the number on arrival.", "Dell describes it for trucks loaded for one customer. It is not one of these seals."),
             option("shared-truck", "A truck shared with other goods", "The doors open many times.", "The pallet seal is then the outermost one you can trust.")),
]
