"""What there is to choose for the sound of a meeting room, and what each choice asks for."""

from __future__ import annotations

from twinkit.oneidea import category, option

_DISCS = ["disc-end", "disc-mid"]

CATALOG = [
    category("model", "The speakerphone", "With a cable or without.", "Each needs one thing from the people in the room", _DISCS,
             option("wired", "SP325, with a cable", "Always ready.", "Needs the laptop near the middle of the table."),
             option("wireless", "SL525, without a cable", "Lies anywhere, and also works with a phone.", "Needs somebody who charges it. It costs more.")),
    category("seat", "The laptop's seat", "The choice this twin is about, and it is free.", "The speakerphone lies at most 75 cm from the laptop", ["laptop-end", "laptop-mid"],
             option("seat-end", "At the end", "By the door or the screen.", "Fine for up to eight people. At a table for ten, two aren't heard."),
             option("seat-middle", "In the middle", "The speakerphone reaches both ends.", "Good for up to twelve seats on the twin's table."),
             option("seat-fixed", "A computer built into the end wall", "It can't move at all.", "The wrong place for a speakerphone on a short cable.")),
    category("table", "The table", "Its length decides whether any of this matters.", "2.5 m in every direction, by Dell's sheet", ["table"],
             option("desk", "A desk for one", "Everything is within an arm's length.", "The cable never matters."),
             option("round-four", "A table for four", "Everybody is near.", "Any seat will do for the laptop."),
             option("long-ten", "A long table for ten", "4.6 m.", "The laptop belongs in the middle."),
             option("long-fourteen", "A long table for fourteen", "6.4 m.", "One speakerphone isn't enough, wherever it lies.")),
    category("plug", "The plug", "How it is joined to the laptop.", "One free USB socket on the laptop", ["laptop-end", "laptop-mid", "power"],
             option("usb-c", "USB-C", "The plug on the cable.", "Power and sound in one."),
             option("usb-a", "USB-A, with the adapter", "For older computers.", "The adapter is in the box and is easily lost.")),
    category("room", "The room", "Hard walls throw voices back.", "The 2.5 m says nothing about how clear a voice is", ["table"],
             option("soft", "Carpet, curtains, a soft ceiling", "Voices stay clear further away.", "The circles in this twin are fair."),
             option("bare", "Glass and bare walls", "The room answers back.", "Even seats at 1.5 m sound hollow. The twin of the wireless model works this out.")),
]
