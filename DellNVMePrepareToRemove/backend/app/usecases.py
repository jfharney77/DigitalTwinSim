"""Two buyers: one who installs the helper beforehand, and one who shouldn't rely on it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("remote-hands", "200 servers and a technician who comes once a week", "A web firm changes about two fast drives a month in a building in another town.",
         ["The firm's administrators sit far away and the technician stands at the rack. The administrator stops what uses the drive and presses the button. The lamp shows the technician which of eight "
          "equal drives it is and that it may come out. No other sign is as hard to misread.",
          "All of this hangs on the helper. The firm puts it into the image that every new server gets, and a report lists once a month where it isn't running.",
          "In this twin one write in ten was on its way. In a busy shop that would be the last orders, and nobody would find out until a customer asks."],
         [item("way-out", "ask-first", 2, "Twice a month."), item("helper-program", "installed", 200, "In the image for new servers."), item("host", "linux", 200, "File system unmounted first."),
          item("use", "data-idle", 1, "Copies are on other servers."), item("drive-kind", "nvme-direct", 8, "In each server."), item("queue", "queue-empty", 1, "Checked before the technician drives off.")],
         [("Writes lost", "0 of 1,000"), ("Downtime", "none"), ("Has to be done before", "install the helper")]),
    case("one-server", "One server in a dentist's practice", "A single server with two fast drives, and one of them holds the operating system.",
         ["The drive with the system can't be released this way at all, and the other holds the practice's only data. For a swap once in several years the server can be shut down on a Saturday.",
          "That is slower and safer. Nothing is on its way in a server that is off, and nobody has to remember whether the helper was installed.",
          "So this buyer doesn't need the button. A backup is worth more here, because a pulled drive is only one of the ways to lose the newest work."],
         [item("way-out", "shut-down", 1, "On a Saturday."), item("helper-program", "missing", 1, "Nobody needs it here."), item("host", "windows", 1, "One server."),
          item("use", "boot", 1, "Refused by the button."), item("drive-kind", "nvme-direct", 2, "Both on the processor."), item("queue", "queue-empty", 1, "Doesn't matter with the server off.")],
         [("Writes lost", "none"), ("Downtime", "part of a Saturday"), ("Money better spent on", "a backup")]),
]
