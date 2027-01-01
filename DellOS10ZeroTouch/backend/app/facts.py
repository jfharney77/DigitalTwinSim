"""What the OS10 zero-touch twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's time limit for an answer.
GIVE_UP_MINUTES = 5
#: The invented hall.
SWITCHES = 40
MINUTES_BY_HAND = 15
#: What it takes to write the file and set up the two servers, once.
PREPARE_MINUTES = 120

_GUIDE = ("Dell SmartFabric OS10 User Guide 10.5.0, page 107 (copy at manualowl.com)", "https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=107")
_NEXT = ("Dell SmartFabric OS10 User Guide 10.5.0, page 108 (copy at manualowl.com)", "https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=108")
_NEWER = ("Dell SmartFabric OS10 User Guide 10.5.6, zero-touch deployment",
          "https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/smartfabric-os-user-guide-10-5-6/dell-smartfabric-os10-zero-touch-deployment?guid=guid-95ca07a2-2bcb-4ea2-84ef-ef9d11a4fa0e&lang=en-us")
_RULE = ("Security rule V-269885 for Dell OS10 routers, STIG Viewer", "https://www.stigviewer.com/stigs/dell_os10_switch_router/2024-12-11/finding/V-269885")
_RFC = ("RFC 2131, Dynamic Host Configuration Protocol, section 4.4.1", "https://freesoft.org/CIE/RFC/2131/30.htm")

FACTS = [
    from_other("It is on by itself when a switch with OS10 from the factory starts for the first time. The switch asks on all its ports, and the address server must answer "
               "with option 240, the place of a script. Without that answer it gives up after five minutes.", *_GUIDE, "2026-12-30"),
    from_other("The script names up to three files: an operating system, a list of settings and a program to run at the end. At least one is needed. The switch restarts "
               "once at most, nobody can type settings while it runs, and it works only with IPv4.", *_GUIDE, "2026-12-30"),
    from_other("The order \"reload ztd\" starts it again and deletes the settings the switch starts with, after a yes. After a finished run the status shown is \"disabled\".",
               *_NEXT, "2026-12-30"),
    from_dell("The later guide for version 10.5.6 still has the chapter and lists the orders reload ztd, show ztd-status, ztd cancel, ztd start and ztd stop. Only its list of contents "
              "could be read.", *_NEWER, "2026-12-30"),
    from_other("A rule for American government networks says that a router in an operational network must not have zero-touch deployment on, because files on their "
               "way over the network can be caught and changed.", *_RULE, "2026-12-30"),
    worked_out("40 switches at 15 minutes each are 10 hours with a cable. Preparing the servers takes 2 hours once, so the two ways cost the same at 8 switches."),
    from_other("A device may get answers from several address servers. The rule book for them lets the maker decide which one it takes, and names the first to arrive as an example.", *_RFC, "2026-12-31"),
    illustrative("That the switch takes the answer that arrives first. The pages read don't say how OS10 chooses, or whether it can check who wrote the script."),
    illustrative("The hall with 40 switches, the 15 minutes for each by hand, the 2 hours of preparation, the wrong digit, and the laptop."),
]

#: What was built differently from product_specs/DellOS10ZeroTouch.md, and why.
CHANGES = [
    "The spec has the switches give up and then start once more. The guide doesn't say that a switch asks again by itself after giving up, so the missing line is shown as "
    "what would happen without it, and not as the first act of the same morning.",
    "The spec's column of minutes at a switch is 0 on every step. The twin shows the hours that typing would have taken beside it, 10 for 40 switches.",
    "Which of two answers wins is not in the guide pages read. The twin draws the laptop as the first to answer and says that this is assumed.",
    "Months later the feature is started again with the order reload ztd, because the guide shows it as disabled after a finished run.",
]
