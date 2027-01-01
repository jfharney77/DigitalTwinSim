"""What the monitor twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The P2724DEB's own figures, in watts.
PICTURE_W = 26.0
OFF_W = 0.3
MOST_W = 210
#: The day and the laptop in the story.
DAY_HOURS = 24
PICTURE_HOURS = 8
LAPTOP_DAY_W = 30
LAPTOP_AWAKE_W = 15
LAPTOP_ASLEEP_W = 2
BATTERY_WH = 60

_LABEL = ("Dell P2724DEB User's Guide, page 21, at a manuals site", "https://www.manualslib.com/manual/3362214/Dell-P2724deb.html?page=21")
_ARTICLE = ("Dell 000192322, Troubleshooting Dell Monitors with USB Charging Feature", "https://www.dell.com/support/kbdoc/en-in/000192322/dell-u3821dw-monitor-usb-charging-issues")
_U2724DE = ("Dell U2724DE User's Guide, page 70, at a manuals site", "https://manualowl.com/m/Dell/U2724DE/Manual/712782?page=70")
_P2425HE = ("Dell P2425HE User's Guide, page 80, at a manuals site", "https://manualowl.com/m/Dell/P2425HE/Manual/731129?page=80")
_SYNC = ("Dell 000218558, How to Use Dell Power Button Sync for Dell Monitors", "https://www.dell.com/support/kbdoc/en-us/000218558")
_FORUM = ("Dell community, How to disable USB-C charging on Dell U2723QE",
          "https://www.dell.com/community/en/conversations/latitude/how-to-disable-usb-c-charging-on-dell-u2723qe/647f9fc9f4ccf8a8de4b183d")

FACTS = [
    from_other("The P2724DEB uses 0.3 W when it is off and when it is on standby, 0.9 W on standby with a network, 26 W with a picture and 210 W at most. The 210 W are with full brightness and with \"maximum power loading on all "
               "USB ports\".", *_LABEL, "2027-01-01"),
    from_dell("A line in the menu, USB-C charging, has two settings for the time when the monitor is off. On in Off Mode \"allows charge to the personal computer over Type C cable while the monitor power button is turned off.\" Off in "
              "Off Mode doesn't. Dell's article doesn't say which one a new monitor has.", *_ARTICLE, "2027-01-01"),
    from_other("The guide of the U2724DE has the same line in its menu, for up to 90 W.", *_U2724DE, "2027-01-01"),
    from_other("With Dell laptops that have Power Button Sync, the line in the P2425HE's menu can't be chosen, and it is fixed at On in Off Mode.", *_P2425HE, "2027-01-01"),
    from_dell("With Power Button Sync a short press on the monitor's button also sends the laptop on the cable to rest, and a press of ten seconds shuts it down.", *_SYNC, "2027-01-01"),
    from_dell("Owners of a U2723QE report that the line works only while the monitor is off or on standby. Charging can't be stopped while there is a picture.", *_FORUM, "2027-01-01"),
    worked_out("Eight hours at 26 W and 16 hours at 0.3 W are 213 Wh. A laptop that takes 30 W for eight hours adds 240 Wh. If it stays awake, 16 hours at 15 W are 240 more, and the day comes to 693 Wh. A battery of 60 Wh lasts four "
               "hours at 15 W."),
    illustrative("The laptop: 30 W by day, 15 W when it stays awake at night, 2 W when it sleeps, nothing when it is shut down, and a battery of 60 Wh. Losses in the monitor's power supply aren't counted, so real figures are "
                 "higher. A kilowatt-hour at 17 cents. The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellMonitorOffCharging.md, and why.
CHANGES = [
    "For Dell laptops that share their power button with the monitor, the spec says that charging doesn't work. The guide of the P2425HE is clearer: the line in the menu can't be changed, and it stays at On in Off Mode. So one press puts both "
    "to rest, and the cable stays live.",
    "How the line is set on a new monitor was looked for in Dell's article, in two guides and in a forum thread, and isn't there. The twin says that it has to be looked up.",
    "A laptop that sleeps at 2 W was added to the panel, as an example. It is the case in which the menu line does no harm.",
    "The row for the dark hours says \"power on the cable\" and not \"charging\", because in the last step the cable is live and the laptop, which is shut down, takes nothing.",
]
