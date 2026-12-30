"""What there is to choose around a P5525QC, and what each choice does to the leads."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("computer", "The room's computer", "The choice this twin is about.", "The holder takes a small Dell desktop and nothing else that Dell names", ["holder", "shelf", "outlet"],
             option("micro", "A Dell Micro desktop in the holder", "OptiPlex Micro or Dell Pro Micro.", "Three leads go behind the screen. Ask Dell which models fit; the pages read don't list them."),
             option("tower", "A tower or another make", "Stays outside.", "Keeps its own mains lead, and the holder stays empty."),
             option("no-computer", "None", "Visitors bring their own.", "The fewest leads of all, and nothing to mend.")),
    category("inputs", "Ways into the screen", "Two HDMI, one DisplayPort, one USB-C.", "One picture at a time, unless the screen is set to split", ["picture-in", "usb-c"],
             option("usb-c-lead", "USB-C lead on the table", "Picture, USB and up to 90 W.", "One lead for a guest."),
             option("hdmi-lead", "HDMI lead on the table", "Picture only.", "For older laptops. They need their own charger in the wall.")),
    category("remote", "Looking after the screen", "From another office, over the network.", "The network port serves the screen and not the computer", ["net-port", "net-1"],
             option("networked", "Its own network lead", "Switch it, check it, update it.", "The second network lead in the count."),
             option("unmanaged", "No network lead", "One lead fewer.", "Somebody has to walk to the room.")),
    category("mounting", "Where the screen stands", "300 x 400 mm mounting holes.", "Dell says that qualified people should hang it", ["screen"],
             option("wall-mount", "On the wall", "The tidiest.", "Leave enough room to slide the holder out. Check that before drilling."),
             option("cart", "On a cart", "Goes from room to room.", "One mains lead matters most here. The network leads have to be unplugged each time.")),
    category("lock", "Keeping the computer in", "A slot for a cable lock.", "Lock sold separately", ["lock-slot"],
             option("locked", "Cable lock", "For rooms that anyone can enter.", "The key has to be found when the computer fails."),
             option("unlocked", "No lock", "Faster to mend.", "Faster to take away, too.")),
    category("mains-safety", "Guarding the one lead", "It feeds screen and computer.", "Not part of the product", ["mains-1", "inlet"],
             option("covered-socket", "A covered or marked socket", "Cheap, and it stops the cleaner.", "The first thing to do after moving the computer in."),
             option("small-ups", "A small battery supply", "Time to shut the computer down.", "Size it for the screen as well, up to 300 W, plus the computer.")),
]
