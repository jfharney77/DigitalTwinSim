"""Two buyers: one whose cables are all alike, and one whose cables nobody can vouch for. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("new-hall", "40 identical servers in a new room", "A university sets up five racks. One team lays all the cables from one drawing.",
         ["Every server's first socket goes to port A, and port A has the lower number everywhere. After 15 seconds all 40 begin to install themselves, and nobody has to stand beside them.",
          "The three swapped ones in this twin are the kind of slip that happens at the end of a long day. The team looks for them by asking the switch after half an hour which groups are still "
          "in fallback, and swaps those cables.",
          "Both switches of the pair have the same setting, since a server's two cables end in different ones."],
         [item("rule", "fallback", 80, "Each port of the 40 pairs."), item("priority", "by-name", 1, "The drawing puts socket 1 on the lowest port."), item("timing", "default-wait", 1, "Tried with one server first."),
          item("switches", "vlt-pair", 1, "Set on both."), item("repair", "swap-cables", 3, "At the rack, in a minute."), item("network", "untagged", 1, "For the installation.")],
         [("Install without help", "37 of 40"), ("After swapping", "40 of 40"), ("Cables in use", "80")]),
    case("grown-room", "A room that has grown for ten years", "A hosting firm reinstalls servers from a distance. Nobody knows which cable goes where.",
         ["If the cables are plugged in at random, fallback opens the wrong port for about half of the servers. With 40 servers that would be 20 trips to the room, and the firm works from another town.",
          "Here the newer function, LACP individual, fits better. Every port that hears nothing works by itself, so it doesn't matter by which one the server asks. It needs OS10 10.5.3.0 or later "
          "on both switches.",
          "If the switches can't be brought up to that version, this firm should first find out where each cable goes, and only then turn on fallback."],
         [item("rule", "individual", 80, "Works whichever way the cables are."), item("switches", "vlt-pair", 1, "Set on both."), item("repair", "change-number", 1, "Only where fallback has to stay."),
          item("network", "untagged", 1, "For the installation.")],
         [("With fallback", "about 20 of 40 stuck"), ("With LACP individual", "none stuck in this model"), ("Needs", "OS10 10.5.3.0 or later")]),
]
