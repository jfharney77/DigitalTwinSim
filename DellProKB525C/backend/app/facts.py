"""What the KB525C twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The four touch keys and the two meeting programs they were made for.
KEYS = ("microphone", "camera", "share", "chat")
PROGRAMS = ("Zoom", "Teams")
PAIRS = len(KEYS) * len(PROGRAMS)
#: The last day of Microsoft's way in for other makers' keys and buttons.
TEAMS_LAST_DAY = "2026-06-30"
#: Keys for which Dell names a Teams shortcut.
SHORTCUTS = {"camera": "Ctrl+Shift+O", "microphone": "Ctrl+Shift+M", "share": "Ctrl+Shift+E"}
PROGRAMMABLE = 15

_KB = ("Dell support article 000438619, retirement of the Teams third-party API",
       "https://www.dell.com/support/kbdoc/en-us/000438619/upcoming-retirement-of-microsoft-teams-third-party-api-integration-for-dell-collaboration-keyboards")
_SETUP = ("Dell support article 000221475, touch controls and Microsoft Teams",
          "https://dell.com/support/kbdoc/en-us/000221475/dell-premier-collaboration-keyboard-touch-controls-not-working-with-microsoft-teams")
_SHOP = ("Dell Pro Silent Wired Collaboration Keyboard, KB525C",
         "https://www.dell.com/en-us/shop/keyboards-mice/apd/dell-pro-silent-wired-collaboration-keyboard-kb525c-us-english/dwhmf/-")
_GUIDE = ("Dell KB525C user's guide, on a price site", "https://gzhls.at/blob/ldb/7/3/1/f/3bb33f9d42eb8a7ada9bc83fc4ee1bebc132.pdf")
_MICROSOFT = ("Microsoft message MC1266901, retirement of legacy meeting and call control APIs", "https://mc.merill.net/message/MC1266901")

FACTS = [
    from_dell("The way in that Dell's keys used in Teams ends on 30 June 2026. After it the keys for microphone, camera, share and chat \"no longer function during a Microsoft Teams "
              "meeting\". They still work in Zoom. The article was last changed on 12 August 2026.", *_KB, "2026-12-30"),
    from_dell("From version 2.3.0.x on, Dell's program no longer supports the touch keys in Teams.", *_KB, "2026-12-30"),
    from_dell("Dell's advice is three Teams shortcuts on programmable keys: camera, microphone and share. They work only while the Teams meeting is the active window.", *_KB, "2026-12-30"),
    from_dell("The link to Teams had to be switched on in Teams and allowed in the first meeting. It did \"not work with Teams on the web\". The keys serve one meeting program at a time. "
              "Written for the sister model KB900.", *_SETUP, "2026-12-30"),
    from_dell("$34.99, up to 15 programmable keys, one cable for USB-C with an adapter for USB-A. \"Microsoft Teams support for the collaboration touch controls is supported only through 30 "
              "June 2026.\" Read from a copy of 2026-10-19.", *_SHOP, "2026-12-30"),
    from_other("Dell's program has to be \"installed and running\". Zoom must be the desktop program, version 5.9.3 or later: \"control keys are not supported for the Zoom web browser version\". The keys light up "
               "\"after successfully joining\" a meeting.", *_GUIDE, "2026-12-30"),
    from_other("Microsoft announced it for the Teams desktop program on Windows and Mac: \"external applications or devices will no longer be able to control Teams meeting or calling "
               "functionality\".", *_MICROSOFT, "2026-12-30"),
    worked_out("Four keys and two meeting programs are 8 pairs. Four of them ended on one day. Three of those four can be replaced by a shortcut; Dell's list has none for chat."),
    illustrative("The twin assumes that the Teams shortcuts pass through Dell's program because the keys were given them there, and Windows hands them to whatever window is in front."),
    illustrative("The dates of the meetings in the story, the colleague at the other end, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellProKB525C.md, and why.
CHANGES = [
    "The spec asked whether another way in to Teams has been opened since. Dell's article was changed as late as 12 August 2026 and names only the shortcuts, so the fourth step stands. "
    "Its text still speaks of the date as coming; no page that reports the day itself was found.",
    "The spec knew the browser limit only for Zoom. A Dell article on the sister model says the same of Teams on the web, so the third step holds for both.",
    "Dell's own program dropped the Teams keys as well, from version 2.3.0.x. The spec didn't have that; it is in the text of the fourth step.",
    "The order of the touch keys on the map is not that on the keyboard, where they stand in a row above the letters. They are stacked here so that each key's line can be followed.",
    "Whether a Teams user sees a message when a dark key is pressed is on no page read. The twin says only that nothing happens in the meeting.",
    "No picture is compared: the spec saw no address for the drawing in Dell's guide.",
]
