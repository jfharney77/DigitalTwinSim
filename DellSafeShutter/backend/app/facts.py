"""What the SafeShutter twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story's working day, 08:00 to 16:00, drawn as cells of five minutes. Illustrative.
DAY_MINUTES = 480
CELL_MINUTES = 5
DAY_STARTS = 8 * 60
#: Minutes of video calls in the story, and of a program that uses the camera with no call. Illustrative.
CALL_MINUTES = 90
PROGRAM_MINUTES = 5

_READ = "2026-12-30"
_BLOG = ("Dell blog, how the SafeShutter webcam balances convenience and privacy",
         "https://www.dell.com/en-au/blog/how-the-dell-safeshutter-webcam-balances-convenience-and-privacy/")
_CAMERAS = ("Dell, guide to laptop cameras", "https://www.dell.com/en-us/lp/hmc-laptop-cameras")
_STUCK = ("Dell article 000219930, camera shutter fails to open on the Latitude 9440, changed 19 May 2026",
          "https://www.dell.com/support/kbdoc/en-in/000219930/det-g&")
_LOGIN = ("Dell article 000213185, shutter can't be opened for Windows login, changed 8 December 2026",
          "https://www.dell.com/support/kbdoc/en-us/000213185/latitude-9330-and-latitude-9430-camera-shutter-cannot-be-opened-for-windows-login-facial-recognition")
_PREMIUM = ("Dell Pro 14 Premium fact sheet, March 2026",
            "https://www.delltechnologies.com/asset/en-us/products/laptops-and-2-in-1s/selling-competitive/dell-pro-14-premium-laptop-fact-sheet.pdf")
_STUDY = ("Study of a smart webcam cover, Proceedings of the ACM IMWUT, 2021", "https://yuxiwu.com/pubs/imwut21_smartwebcamcover.pdf")

FACTS = [
    from_dell("The shutter \"knows when to automatically open or close by syncing to your video conferencing applications\", and only \"if you give it permission\".", *_BLOG, _READ),
    from_dell("F9 turns the camera off and F4 the microphone, through \"a security-hardened, hardware-controlled circuit\", and both \"override software settings\".", *_BLOG, _READ),
    from_dell("A light turns on when the camera is in use, and an audible click says that it has closed.", *_BLOG, _READ),
    from_dell("The shutter came with the Latitude 9420 and 9520.", *_BLOG, _READ),
    from_dell("Dell's guide to laptop cameras still lists SafeShutter: \"Block camera with automated privacy shutter when not in use\". It says that such features are on select models and names none.",
              *_CAMERAS, _READ),
    from_dell("The same guide lists the simple slider beside it, as a camera shutter that is moved by hand.", *_CAMERAS, _READ),
    from_dell("On the Latitude 9440 the shutter could lock shut after some time. A newer camera driver and a press of F9 bring it back.", *_STUCK, _READ),
    from_dell("The Dell Pro 13 Premium and the Latitude 9330 and 9430 also have a camera shutter that the laptop has to open by itself: with older basic software it stayed shut at the Windows login. "
              "The article doesn't use the name SafeShutter.", *_LOGIN, _READ),
    from_dell("The sheet for the Dell Pro 14 Premium of 2026 lists a camera shutter and doesn't say what moves it.", *_PREMIUM, _READ),
    from_other("Of 200 people asked in a study, 61.5% could remember forgetting to cover their laptop's camera again after using it.", *_STUDY, "2026-12-31"),
    worked_out("480 minutes less 90 of calls are 390 in which nobody needs the lens. A slider opened at ten and forgotten leaves it bare for 360 minutes, and 270 of those are for nothing."),
    illustrative("The day from 08:00 to 16:00, its three calls of half an hour, the program that takes the camera for five minutes, and the two customers."),
]

#: What was built differently from product_specs/DellSafeShutter.md, and why.
CHANGES = [
    "The question on the tour asks what happens when the call ends, and not how to keep the shutter shut. The answer to a question must be the signature step, and that one is the shutter closing by itself. "
    "F9 has its own step and stop.",
    "In the last step the three calls are drawn in blue, because the lens is covered and the callers see black. The spec didn't show that this is what a forgotten F9 costs.",
    "Which laptops on sale today have the shutter is only partly settled. Dell's camera guide still offers it without naming a model, so the options tell the buyer to ask.",
    "What the shutter does when a program without permission turns the camera on was not found. The map says so, and no step shows it.",
    "Whether the light is in the same circuit as the camera was not found either. Dell's text says only that it is on while the camera is in use.",
    "That a permitted program can open the shutter without a call follows from Dell's text, which speaks of programs for video calls. No page describes the case.",
]
