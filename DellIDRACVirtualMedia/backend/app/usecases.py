"""Two people with a server far away, one of whom should leave the disc on the laptop. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("one-server", "One server, from the office next door", "A small firm's administrator sets up one new server, two floors below.",
         ["The laptop hangs on the same network as the server, by cable. The 6 GB don't cross any slow line, so the disc on the laptop is as quick as one on a share would be.",
          "A share would be more work here than it saves. Somebody would have to set it up, copy the file and remember to disconnect it. The one rule is to leave the laptop open and plugged in until the "
          "installation has finished.",
          "The administrator chooses the drive for the next start only. After that the server goes back to its own disks, whatever is in the drive."],
         [item("road", "own-laptop", 1, "Nothing to prepare for a single server."), item("line", "same-building", 1, "The file never leaves the house."),
          item("licence", "enterprise", 1, "Without it there is no virtual drive."), item("age", "newer", 1, "A new server."), item("order", "once", 1, "The next start only."),
          item("afterwards", "disconnect", 1, "Closing the window does it.")],
         [("The disc comes from", "the laptop"), ("The laptop is needed", "until the end")]),
    case("ten-servers", "Ten servers, from home", "Someone at home has to install ten new servers in a data centre by Monday.",
         ["From the laptop each server would read the 6 GB over the home line, for 40 minutes. One after the other, that makes 6 hours and 40 minutes in which the lid may not be shut. Starting them "
          "together doesn't help, since all ten would share the same line.",
          "With a share the file crosses the line once, in 40 minutes. After that the laptop can go. The ten servers read it in the data centre, a minute each if the road there carries 800 megabits a second. "
          "Every server needs a licence that allows it.",
          "The price comes at the end. Ten discs are now in ten drives and stay there. The list for Monday needs one more line for each server: take the disc out."],
         [item("road", "file-share", 10, "One copy for all ten."), item("line", "home", 1, "Used once, for the copy."), item("licence", "enterprise", 10, "One for each server."),
          item("age", "newer", 10, "New servers."), item("order", "once", 10, "So that a forgotten disc does no harm."), item("afterwards", "disconnect", 10, "The last line on the list.")],
         [("From the laptop", "6 hours 40 minutes"), ("By way of the share", "50 minutes"), ("Discs to take out", "10")]),
]
