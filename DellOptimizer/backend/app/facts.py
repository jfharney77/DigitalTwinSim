"""What the Dell Optimizer twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's setting when nobody has changed it, in minutes, and the example's Windows clock.
WALK_AWAY_MIN = 1
WINDOWS_MIN = 10

#: The example day: two halves of four hours, six breaks, one hour in front of the second screen.
DAY_MIN = 480
HALF_MIN = 240
BREAK_MIN = 15
BREAKS_AT = (45, 90, 195, 285, 360, 435)
BIG_SCREEN_AT = 120
BIG_SCREEN_MIN = 60

_SIX = ("Dell Optimizer 6.0, overview and common questions",
        "https://www.dell.com/support/kbdoc/en-in/000273253/dell-optimizer-6-0-overview-and-common-questions?lang=en")
_WAL = ("Dell KB 000209973, Walk Away Lock",
        "https://www.dell.com/support/kbdoc/el-gr/000209973/dell-optimizer-walk-away-lock-is-a-feature-of-users-presence-detection-module?lang=en")
_FIVE = ("Dell Optimizer, overview and common questions", "https://www.dell.com/support/kbdoc/en-us/000128673")
_MON = ("Dell KB 000299986, presence detection and external monitors",
        "https://www.dell.com/support/kbdoc/en-gb/000299986/dell-optimizer-presence-detection-setting-cannot-be-modified-without-external-monitor-connected")
_HOME = ("My Dell 2.0, user presence detection", "https://www.dell.com/support/kbdoc/en-uk/000198738/my-dell-2-0-user-presence-detect")

FACTS = [
    from_dell("Walk Away Lock locks the computer when the user is not in the sensor's view. It waits 60 seconds unless somebody changes that.", *_SIX, "2026-12-30"),
    from_dell("It also locks with somebody there: when the face is turned \"more than about 90 degrees\" away, when a mask, sunglasses, a beard or a hand hides it, in poor light, or "
              "when the face is off to one side.", *_WAL, "2026-12-30"),
    from_dell("With an outside monitor connected the sensor stays at work unless that is switched off. The setting can be seen only while a monitor is connected. The sensor of the laptop "
              "and one in a monitor or webcam do not work at the same time.", *_MON, "2026-12-30"),
    from_dell("The camera must have the right sensor, and not every model has one. It can also warn when somebody has stood behind you for more than three seconds.", *_FIVE, "2026-12-30"),
    from_dell("In My Dell, the sister program for home laptops, the lock waits while a program plays sound or video, as in a call. For Optimizer no page was found that says so.", *_HOME, "2026-12-30"),
    worked_out("Six breaks of 15 minutes are 90 minutes away. With a wait of ten minutes 60 of them are open, and with one minute 6. An hour with the face turned away is locked for 59 "
               "minutes in the worst case."),
    illustrative("The day of 480 minutes, its breaks, the hour in front of the big screen, the ten minutes of Windows' own clock, and the two buyers. Whoever is at "
                 "the desk is taken to touch a key or the mouse at least every ten minutes. How often people are locked out in real "
                 "life was not found."),
]

#: What was built differently from product_specs/DellOptimizer.md, and why.
CHANGES = [
    "The spec did not know whether an outside monitor changes anything. Dell's article says that detection stays on with a monitor connected unless somebody switches that off, so the "
    "twin's third step holds, and the switch is offered as a way out beside moving the laptop.",
    "The strip of the day is drawn as two halves with one cell for each minute, and time away with the laptop locked is dark, so that it can be told from time at work.",
    "What the camera keeps is still open: none of Dell's five pages read for this says it, and the twin says that it does not know.",
]
