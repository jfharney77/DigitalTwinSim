"""Two offices that buy the same keyboard, one for its keys and one in spite of them. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("zoom-office", "An office that meets in Zoom", "A design studio with twenty desks holds all its meetings in the Zoom program.",
         ["Every gate is open here. Dell's program goes on each PC with the rest of the software, Zoom runs as a program, and all four keys light up in every meeting. The keyboard does what the box "
          "says.",
          "Two habits are worth teaching. A meeting opened in the browser leaves the keys dark, so join in the program. And look at the light before you say something the others should not hear.",
          "The studio should also know that the way in belongs to Zoom. It is open today because Zoom keeps it open."],
         [item("program", "zoom-desktop", 20, "Where all four keys work."), item("software", "ddpm-on", 20, "Part of the standard PC."),
          item("free-keys", "own-jobs", 20, "Free for other things."), item("mute", "touch-key", 20, "Lit when it is heard."), item("connection", "usb-c", 20, "New laptops."),
          item("model", "kb525c", 20, "$34.99 each.")],
         [("Touch keys that work", "4 of 4"), ("Depends on", "Dell's program and Zoom")]),
    case("teams-office", "An office that meets in Teams", "An insurer with two hundred desks uses Microsoft Teams and nothing else.",
         ["For this office the four keys do nothing. They worked until 30 June 2026, and nothing the insurer installs can bring them back. What is left is a quiet keyboard with a cable, and 15 keys that "
          "can be taught shortcuts.",
          "Three shortcuts help in part. The microphone key then mutes while the Teams window is in front, and people in a meeting often have another window in front. That is the moment when somebody "
          "believes they are muted and are not.",
          "This buyer should look for the mute switch on a headset, which sits at the microphone, and choose the keyboard for its price and its quiet keys. A plain one may do as well."],
         [item("program", "teams-desktop", 200, "Fixed by the company."), item("software", "ddpm-on", 200, "Only for the shortcuts."), item("free-keys", "teams-shortcuts", 200, "Microphone, camera, share."),
          item("mute", "headset-switch", 200, "Works in whatever window is in front."), item("connection", "usb-a", 200, "Older PCs."), item("model", "kb525c", 200, "For typing, not for the four keys.")],
         [("Touch keys that work", "0 of 4"), ("Replaced by a shortcut", "3, with Teams in front"), ("Mute with", "the headset")]),
]
