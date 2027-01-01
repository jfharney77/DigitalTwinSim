"""Two rooms, one that suits the monitor and one that doesn't quite. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("room-for-five", "A room for five", "A design office turns a store room into a place for calls. The table is two metres long.",
         ["Every chair is within three metres of the screen, so everybody who is seen is also close enough to be heard. The framing program finds all of them. Nobody has to think about where to sit.",
          "One cable goes to the laptop and charges it. Before this there were a screen, a camera on a clamp and a speaker, each with its own cable. At $1,149.99 the monitor replaces all three."],
         [item("seats", "within-three", 5, "The table is short."), item("framing", "group-framing", 1, "All five are within its range."), item("microphone", "built-in", 1, "Enough at this size."),
          item("cable", "usb-c", 1, "One cable for everything."), item("shutter", "shutter-closed", 1, "Between meetings."), item("room", "room-for-four", 1, "What the monitor is made for.")],
         [("Within 3 m", "5 of 5"), ("Other devices", "none")]),
    case("room-for-eight", "A room for eight with a long table", "A law firm has a table of three and a half metres and wants the same monitor at its end.",
         ["Three of the eight sit beyond the microphones' three metres. The picture is fine, and that is the trap. The clients at the other end see eight clear faces and don't know why three of them are hard to follow.",
          "The people can move forward, and then all eight are within range. Two of them sit right in front of the screen, and the zoom has to stay off. It works, if somebody remembers it at every meeting.",
          "The better answer is a speakerphone in the middle of the table, chosen in the meeting program in place of the monitor's own microphones. A buyer who needs one anyway should also price a screen without microphones."],
         [item("seats", "far-end", 3, "Where the last ones sit."), item("framing", "full-view", 1, "Everybody stays in the picture."), item("microphone", "table-speakerphone", 1, "Within reach of all eight."),
          item("cable", "usb-c", 1, "One cable to the monitor."), item("room", "room-for-eight", 1, "Longer than the microphones reach.")],
         [("Within 3 m of the monitor", "5 of 8"), ("With a speakerphone on the table", "8 of 8"), ("In the picture", "8 of 8")]),
]
