"""What there is to decide around signed BIOS settings, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("method", "How a PC knows its owner", "The choice this twin is about.", "The PC's BIOS has to know the procedure for signed orders", ["old-way", "pattern"],
             option("signed", "Sealed orders", "The PC checks a seal.", "Nothing on the PC is secret. Needs a server or the cloud version, and a safe."),
             option("one-password", "One password for all", "Simple to run.", "One copy found on one disk opens every PC."),
             option("own-password", "A password for each PC", "Dell's other tool can do this through Microsoft Intune.", "One found password opens one PC. Somebody has to keep the list.")),
    category("private-key", "Where the stamp lies", "The private key that seals orders.", "It must never be on a PC of the fleet", ["safe"],
             option("own-hsm", "A hardware safe of your own", "The key never leaves the device.", "You buy it, guard it and look after it."),
             option("cloud-hsm", "Your own safe at Microsoft", "What the cloud version uses.", "Managed HSM or Premium Key Vault. Dell has no access to it."),
             option("cert-store", "The server's certificate store", "No extra device.", "The key is only as safe as that server.")),
    category("spare", "A second key", "What is left after a fire or a mistake.", "At most 7 order keys on a PC", ["second-safe", "pattern"],
             option("no-spare", "One key", "Nothing to keep in step.", "Lose it and no order can be sealed."),
             option("one-spare", "Two keys in two buildings", "One can be lost.", "Both patterns have to be on the PCs from the start."),
             option("many-keys", "Three to seven", "A key for each team or region.", "More places to guard, and any one of them can give orders.")),
    category("orders", "What an order says", "Settings below Windows.", "One order is for one PC and works once", ["order", "order-number", "usb"],
             option("usb-off", "No start from USB", "The example here.", "Technicians then need an order of their own before they can repair from a stick."),
             option("other-settings", "Other settings", "Anything Dell Command | Configure can set.", "Try each on a few PCs first."),
             option("remove-keys", "Take the lock off", "A sealed order removes the keys.", "Do it before a PC is sold. It needs the key as well.")),
    category("delivery", "How orders travel", "Any way of sending a small file to a PC.", "The PC has to reach the server when it runs the order", ["desk", "pcs"],
             option("own-server", "A server in the company", "Everything stays in the house.", "PCs away from the office need a way in."),
             option("cloud-service", "The cloud version with Intune", "Sold through Microsoft's marketplace.", "PCs have to be enrolled in Intune.")),
    category("rest", "PCs that can't take part", "Too old, or never switched on.", "100 of 1,000 in this story", ["pcs"],
             option("replace-first", "Replace them first", "The gap closes with the next purchase.", "Costs PCs."),
             option("keep-password", "Keep a password on them", "Better than nothing.", "Use a different one from every password you had before.")),
]
