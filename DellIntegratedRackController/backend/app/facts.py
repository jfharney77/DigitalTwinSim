"""What the Integrated Rack Controller twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The longest the clock can be set to, in seconds.
LONGEST_S = 300
#: The story's own numbers, all illustrative.
SERVERS = 36
SHUTDOWN_S = 90
CLOCK_S = 120
LITERS_PER_MINUTE = 0.5

_POLICY = ("Dell Integrated Rack Controller User's Guide 1.1.0, Policy Settings",
           "https://www.dell.com/support/manuals/en-nz/integrated-rack-controller/irc_1.1.0_ug/policy-settings?guid=guid-54d83a21-3bb4-4934-b765-968ff228684f&lang=en-us")
_POLICY_1_0 = ("Dell Integrated Rack Controller User's Guide 1.0.0, Policy settings",
               "https://www.dell.com/support/manuals/en-us/integrated-rack-controller/irc_1.0.0_ug/policy-settings?guid=guid-54d83a21-3bb4-4934-b765-968ff228684f&lang=en-us")
_SHUTDOWN = ("Dell Integrated Rack Controller User's Guide 1.1.0, Automated System Shutdown",
             "https://www.dell.com/support/manuals/en-nz/integrated-rack-controller/irc_1.1.0_ug/automated-system-shutdown?guid=guid-fb5066c6-c812-489d-9018-52e8f2835833&lang=en-us")
_ABOUT = ("Dell Integrated Rack Controller User's Guide 1.0.0, About Integrated Rack Controller",
          "https://www.dell.com/support/manuals/en-us/integrated-rack-controller/irc_1.0.0_ug/About-Integrated-Rack-Controller?guid=guid-e3a06dc3-62c1-4945-9c71-e98dd5a4a149&lang=en-us")
_PAPER = ("Rack-scale management, protection and automation for AI infrastructure, Dell InfoHub",
          "https://www.dell.com/en-us/infohub/articles/rack-scale-management-protection-and-automation-for-ai-infrastructure-with-dell-integrated-rack-controller")
_SERVICE = ("Dell Integrated Rack Controller Installation and Service Manual, Overview",
            "https://www.dell.com/support/manuals/en-us/integrated-rack-controller/pe_irc_ism_pub/integrated-rack-controller-overview?guid=guid-e7cce43e-3ec7-4db8-9256-ba276cfda1a1&lang=en-us")

FACTS = [
    from_dell("A device of its own, made \"to detect and manage leaks at the rack level\".", *_ABOUT, "2026-12-27"),
    from_dell("\"By default, the active CloseValves policy on IRC turns off the Rack Isolation Valves when it detects a leak.\"", *_POLICY, "2026-12-30"),
    from_dell("\"You can set the watchdog timeout between 0 and 300 s.\" Until it ends, the controller holds its answer back. The page names no default time.", *_POLICY, "2026-12-30"),
    from_dell("\"If the console sends a pet watchdog signal during this time, the countdown resets.\" The page names no limit to how often.", *_POLICY, "2026-12-30"),
    from_dell("\"If the console confirms shutdown is complete, the system resumes its actions immediately.\" Both signals go through a programming interface called Redfish and not through the controller's own web page.",
              *_POLICY_1_0, "2026-12-30"),
    from_dell("From version 1.1 on, the controller can also send shutdown orders to the servers itself. By default these are ForceOff, which stops a server at once. A gentler order can be chosen instead.", *_SHUTDOWN, "2026-12-30"),
    from_dell("The rope sensors know two states, fluid or none. With a cooling unit in the row the controller closes the valve and sends the orders, and with one inside the rack it only sends the orders.", *_PAPER, "2026-12-30"),
    from_dell("It is fitted at height 24 of an IR7000 rack or height 40 of an IR9000, with a drip tray, leak sensors, a valve cable and a power part.", *_SERVICE, "2026-12-30"),
    illustrative("36 servers, 90 seconds until the last of them has saved its work and switched off, one after another at an even pace, and a clock set to 120 seconds."),
    illustrative("A leak of half a liter a minute, the same as in this course's IR7000 twin. The valves are counted as closing in no time."),
    worked_out("90 seconds at half a liter a minute are 0.75 liters. 120 seconds are 1 liter, and 300 are 2.5."),
]

#: What was built differently from product_specs/DellIntegratedRackController.md, and why.
CHANGES = [
    "The user's guide 1.1.0 was read as well as 1.0.0. The clock, its 0 to 300 seconds and both signals are the same in it. Release notes for 1.2.0 exist, and their page was empty when it was opened.",
    "The third row of the ledger is called 'stopped in the middle of work' and not 'cut off from water'. It then holds however a server stops: by its own protection, or by the ForceOff that version 1.1 can send.",
    "Two pages of the 1.1.0 guide name different defaults: closing the valves, and closing them and forcing the servers off. The twin shows the first, and the options name both.",
    "The guide names no limit to how often the console may start the count again. So the rule that the valves always close within the time that was set holds only without such signals. The panel has a console that "
    "asks for more time, to show it.",
    "Servers switch off one after another at an even pace, so the third step already shows some of them off, and too short a clock catches the rest.",
    "The 36 servers are drawn as one block above the controller. In the rack there are servers above it and below it.",
    "Dell's page doesn't name the dark rope that lies in loops in the tray on its photo, so it isn't outlined as the leak sensor.",
]
