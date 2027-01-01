"""What the Display and Peripheral Manager twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The ten minutes of the story, in seconds.
WORK_BEFORE = 300
QUESTION = 120
LOADING = 35
LINK_BACK = 25
WORK_AFTER = 120
TOTAL = WORK_BEFORE + QUESTION + LOADING + LINK_BACK + WORK_AFTER

_WIN = ("Dell support, Display and Peripheral Manager for Windows",
        "https://www.dell.com/support/kbdoc/en-au/000287285/dell-display-and-peripheral-manager-for-windows")
_PAGE = ("Dell Display and Peripheral Manager", "https://dell.com/ddm")
_MAC = ("Dell support, Display and Peripheral Manager for macOS", "https://www.dell.com/support/kbdoc/en-us/000201067/dell-display-and-peripheral-manager")
_BACK = ("Dell support, Network KVM cannot resume by itself", "https://www.dell.com/support/kbdoc/en-au/000223601/network-kvm-cli-command-line-cannot-auto-resume")
_SAFE = ("Dell Display and Peripheral Manager, Security Configuration Guide",
         "https://www.dell.com/support/manuals/en-us/dell-display-peripheral-manager/ddpmsecurityconfigurationguide/product-and-subsystem-security?guid=guid-5101b88c-d043-4456-8d74-12ff6c81f11a&lang=en-us")
_OLD = ("Dell P2425HE user's guide, page 72, on a manuals site", "https://manualowl.com/m/Dell/P2425HE/Manual/731124?page=72")

FACTS = [
    from_dell("\"A free Windows application.\" Up to 4 computers form a group. The program has to be on every one of them, and they have to be on the same network. "
              "\"Internet is required for downloads, updates, and Network KVM.\" Files travel encrypted.", *_WIN, "2026-12-30"),
    from_dell("\"Network KVM requires the PCs to be on the same network or connected via USB.\" A company can forbid it.", *_PAGE, "2026-12-30"),
    from_dell("\"Works on supported monitors only.\" Control changes hands when the mouse pointer is moved across to the other computer's screen. The article is the one for "
              "the Mac.", *_MAC, "2026-12-30"),
    from_dell("On each computer a service of the program passes the keys and the mouse on, through ports 5566 and 5567, with 5568 for files. The computers are "
              "introduced to each other with a PIN. The permission runs out after a year.", *_SAFE, "2026-12-30"),
    from_dell("After somebody signed out and in again, the link took 20 to 30 seconds to come back, because the service had to restart. That was on the Mac, and an update "
              "cured it.", *_BACK, "2026-12-30"),
    from_other("\"To enhance security, Network KVM expires the access files every year.\"", *_OLD, "2026-12-30"),
    worked_out("The service runs inside the operating system. While a computer is still asking a question on a black screen, before that system has loaded, there is no service "
               "to receive a key. No page of Dell's says this in words."),
    illustrative("Dell's pages don't say whether the shared keyboard works on the sign-in screen. The twin assumes that it doesn't, which is worth 35 seconds here."),
    illustrative("All times. The 25 seconds until the link is back are the middle of Dell's 20 to 30, from an older version. Also the two customers."),
    worked_out("300 + 120 + 35 + 25 + 120 = 600 seconds. The shared keyboard reaches the second computer for 420 of them and misses it for 180."),
]

#: What was built differently from product_specs/DellDisplayPeripheralManager.md, and why.
CHANGES = [
    "A strip at the top shows the ten minutes twice, once for the program and once for a switch box, so the difference can be seen at a glance.",
    "The spec said without a source that the program is free and that the mouse changes computers at the edge of the screen. Dell's articles say both, the second one for the Mac.",
    "The spec asked whether the internet is always needed. Dell's article names Network KVM among the things that need it, without saying when.",
    "Still open: whether it works on the Windows sign-in screen, and which monitors are supported. The twin says so.",
]
