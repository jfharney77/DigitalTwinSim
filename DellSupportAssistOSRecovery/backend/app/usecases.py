"""One traveller for whom the files matter, and one office for which they don't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hotel", "A sales person in a hotel", "The laptop doesn't start, the talk is tomorrow at nine, and the slides are only on this laptop.",
         ["If only Windows is damaged, the helper on the drive mends it over a cup of coffee, and the slides are still there. That is the most likely case.",
          "If the drive is going bad, the firmware has to fetch the helper. The hotel's Wi-Fi may ask for a room number on a web page, and Dell's article doesn't say that the firmware can show one. A phone's hotspot is the thing to try.",
          "In the worst case the laptop runs by midnight with a new Windows and without the slides. The lesson is cheap and comes too late: a copy in the company's cloud folder would have made this a small matter."],
         [item("switch", "connect-on", 1, "Check it before the journey."), item("source", "from-drive", 1, "Tried first."), item("source", "from-dell", 1, "If the drive is bad."), item("line-out", "wifi", 1, "By the phone's hotspot."),
          item("repair", "mend", 1, "Keeps the slides."), item("files", "not-copied", 1, "The real problem."), item("keys", "key-unknown", 1, "Ask the office tonight.")],
         [("Laptop runs by morning", "very likely"), ("Slides", "only if the drive can still be read")]),
    case("tidy-office", "An office that keeps nothing on its PCs", "Three hundred PCs. Files live on a server, and the keys in a list.",
         ["For this office every green square and every blue one are worth the same. If a PC makes trouble, somebody has it reset and hands it back before lunch.",
          "What matters here is the last row, the PCs that don't run at all. So BIOSConnect is switched on everywhere, and a cable lies on the workbench. When a drive dies, a new one goes in, and the firmware fetches the rest.",
          "If the office also has machines with Linux or with Qualcomm processors, this won't work for them. They need a stick or another tool, and that should be known before the first one fails."],
         [item("switch", "connect-on", 300, "Set on every PC at the start."), item("switch", "firmware-new", 300, "Part of the monthly updates."), item("line-out", "wired", 1, "On the workbench."), item("repair", "reset-cloud", 1, "The usual cure here."),
          item("files", "copied-before", 1, "On the server."), item("keys", "key-listed", 1, "And tried once a year.")],
         [("Files lost in a reset", "none"), ("PCs that need a repair shop", "about 8 in a hundred")]),
]
