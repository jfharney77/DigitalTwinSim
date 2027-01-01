"""What there is to choose around a KB525C, and what each choice means for its four meeting keys."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("program", "The meeting program", "The choice that decides about the four keys.", "Made by the office and not by the keyboard", ["zoom-door", "teams-door", "zoom-meeting", "teams-meeting"],
             option("zoom-desktop", "Zoom, as a program", "All four keys work.", "Version 5.9.3 or later."),
             option("teams-desktop", "Teams, as a program", "The four keys have been dark since 30 June 2026.", "Three shortcuts can stand in while the Teams window is in front."),
             option("in-browser", "Either one in the browser", "The keys stay dark.", "Dell's program can't reach a web page.")),
    category("software", "Dell's program", "Display and Peripheral Manager, free of charge.", "Has to run whenever the keys should work", ["dell-program"],
             option("ddpm-on", "Installed and running", "The first gate is open.", "On a company PC somebody in IT has to allow it."),
             option("ddpm-off", "Not installed", "The keyboard types and the four keys are dark.", "Enough for somebody who never meets online.")),
    category("free-keys", "The 15 free keys", "Ordinary keys that can be taught another job.", "Taught in Dell's program", ["programmable", "front-window"],
             option("teams-shortcuts", "Three Teams shortcuts", "Microphone, camera and share.", "They only reach Teams while its window is in front."),
             option("own-jobs", "Jobs of your own", "Open a program, a page or a folder.", "Needs no meeting program to agree.")),
    category("mute", "Where you mute yourself", "The question behind the whole keyboard.", "The nearer to the microphone, the surer", ["devices", "key-microphone"],
             option("headset-switch", "A switch on the headset or laptop", "Sits at the microphone itself.", "Works in every program and in the browser."),
             option("touch-key", "The touch key", "Handy, and lit when it can be heard.", "Look at the light before you trust it."),
             option("on-screen", "The button in the meeting", "Always there.", "Needs the mouse and the right window.")),
    category("connection", "Cable", "One cable, no batteries.", "Fits USB-C, and USB-A with the adapter in the box", ["keyboard", "letters"],
             option("usb-c", "USB-C", "Straight into a newer laptop.", "Take the adapter off."),
             option("usb-a", "USB-A", "For older PCs and hubs.", "Leave the adapter on.")),
    category("model", "Other keyboards with the same keys", "Dell sells the four keys on more than one.", "The end of Teams support holds for all of them", ["key-microphone", "key-camera", "key-share", "key-chat"],
             option("kb525c", "KB525C", "With a cable, $34.99.", "The one on this page."),
             option("kb900", "KB900, or KM900 with a mouse", "Without a cable.", "The same four keys, and the same date in Teams.")),
]
