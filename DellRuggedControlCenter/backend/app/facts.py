"""What the Rugged Control Center twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The nine entries of Dell's list, in the order they are drawn: what can be seen, what can be heard, what is on the air.
SEEN = ("screen", "lamps")
HEARD = ("speaker", "fans")
RADIOS = ("mobile", "wifi", "bluetooth", "gps", "wigig")
FUNCTIONS = SEEN + HEARD + RADIOS
#: GPS only listens. The other four radios send.
SENDS = ("mobile", "wifi", "bluetooth", "wigig")
#: The two entries that nobody ticked in the story. Illustrative.
FORGOTTEN = ("mobile", "bluetooth")

_READ = "2026-12-30"
_MODE = ("Dell Rugged Control Center User's Guide, Stealth Mode",
         "https://www.dell.com/support/manuals/en-us/rugged-control-center/drcc_ug/stealth-mode?guid=guid-98e501fe-6b23-422a-b853-e54c2a2f0c16&lang=en-us")
_LIST = ("Dell Rugged Control Center User's Guide, Modify Stealth Mode settings",
         "https://www.dell.com/support/manuals/en-us/rugged-control-center/drcc_ug/modify-stealth-mode-settings?guid=guid-3b51ea4c-7fe6-4a66-a2e4-169eca23251a&lang=en-us")
_45 = ("Dell Rugged Control Center 4.5 User's Guide, Stealth Mode setting",
       "https://www.dell.com/support/manuals/en-us/rugged-control-center/rugged-control-center_4.5_ug/stealth-mode-setting?guid=guid-3d2054bf-2a1b-4cd0-9791-182fb0b63637&lang=en-us")
_421 = ("Dell Rugged Control Center 4.2.1 User's Guide",
        "https://dl.dell.com/topicspdf/rugged-control-center_users-guide4_en-us.pdf")
_NOTES = ("Dell Rugged Control Center Release Notes",
          "https://dl.dell.com/topicspdf/rugged-control-center_Release-Notes1_en-us.pdf")
_DEAD = ("Dell, Rugged computers in Rugged Stealth Mode can appear to be a no POST or no power issue",
         "https://www.dell.com/support/kbdoc/en-us/000216889/rugged-computers-in-rugged-stealth-mode-can-appear-to-be-a-no-post-no-power-issue")
_PRESS = ("StorageReview, Dell Pro Rugged 13 Extreme and Pro Rugged 14",
          "https://www.storagereview.com/news/dell-pro-rugged-13-extreme-pro-rugged-14-intel-core-ultra-series-3")

FACTS = [
    from_dell("Stealth Mode turns off \"the display, the LED lights, internal speakers, the fan, and all wireless radios\" together. The settings decide \"which "
              "system functions are disabled\".", *_MODE, _READ),
    from_dell("The list has nine entries: speaker, fans, system lamps, screen brightness, mobile network, Wi-Fi, Bluetooth, GPS and WiGig. The screen can be set to a "
              "dim level in place of off. One of the laptop's programmable buttons has to be given this job first.", *_LIST, _READ),
    from_dell("In version 4.5 the mode is off by default. A switch called Persist Stealth Mode on reboot keeps the chosen functions off after a restart. Dell "
              "recommends turning it on, and Launch at Startup with it.", *_45, _READ),
    from_dell("The person who runs the laptops can lock the Stealth Mode settings, so that a user can't change them. Read in the guide for version 4.2.1.", *_421, _READ),
    from_dell("Version 4.7 can't keep the mode's settings when the laptop wakes from hibernation. Newer notes, up to version 4.9 of October 2024, don't mention it.",
              *_NOTES, _READ),
    from_dell("On many rugged Latitudes the key is F9. Owners press it by accident and report a laptop with no power and no picture. Dell's advice is to press F9 "
              "again.", *_DEAD, _READ),
    from_other("The Pro Rugged 13 Extreme and the Pro Rugged 14 of 2026 come with the program.", *_PRESS, "2026-12-29"),
    worked_out("Nine entries: two can be seen, two can be heard and five are radios. GPS only receives, so four of the five radios can be heard by a receiver."),
    worked_out("Without the switch, a restart brings every function back. Dell's page says this only the other way round, by saying what the switch is for."),
    illustrative("Which two entries were forgotten, the night itself, the eye, the ear and the receiver, and the customers on the use-case page."),
]

#: What was built differently from product_specs/DellRuggedControlCenter.md, and why.
CHANGES = [
    "The spec's sixth step, what the laptop does when it gets hot with its fan off, is still open: three editions of the guide and the release notes don't say.",
    "The button carries no name on the map, because its name differs from laptop to laptop. The F9 of Dell's support article is given among the facts.",
    "Added from Dell's release notes: version 4.7 can't keep the mode through hibernation.",
    "The nine entries are from an older edition of the guide. The guide for version 4.5 shows its list as a picture that could not be read as text.",
]
