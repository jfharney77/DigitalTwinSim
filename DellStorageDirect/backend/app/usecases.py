"""One firm the direct way was made for, and one it does nothing for. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("night-too-short", "Twenty databases and a short night", "A wholesaler's backup server no longer finishes before the morning shift.",
         ["All twenty databases lie on volumes of one PowerStore. The server carried 2,400 GB a night and was the slowest thing in the chain. Sent straight, only the pieces the store "
          "lacks travel, and with three quarters known that is a quarter of the load.",
          "There are no file shares on this array, so the server can really go. The firm writes that down beside the rule, because the first shared folder someone creates here "
          "will not be saved.",
          "The copies catch a database as if the power had failed. The two largest databases go on writing their own backup once a week."],
         [item("what", "volume-groups", 20, "Data and log of each database at the same second."), item("files", "no-shares", 1, "Checked, and written down."),
          item("control", "by-array", 1, "One array, one rule."), item("rules", "nightly", 1, "The auditors ask for a month."),
          item("store-kind", "dd-machine", 1, "In the other building."), item("app", "own-dump", 2, "For the two that matter most.")],
         [("Through the server", "nothing"), ("Server needed", "no"), ("Watch for", "the first file share")]),
    case("all-in-folders", "Everything is in shared folders", "An architect's office keeps 40 TB of drawings in file shares on the array.",
         ["Nearly nothing here is on volumes. In the panel under the map, set the shares to 2,400 GB: every gigabyte goes through the server as before, and the direct way sends "
          "nothing.",
          "This office should not buy anything for it. A small server and a backup program that reads shares do the whole job. The money is better spent on a second server, because "
          "here the night still depends on one."],
         [item("what", "single-volumes", 1, "One volume, for the door system."), item("files", "keep-server", 1, "It does the real work."),
          item("control", "by-ppdm", 1, "One program for shares and for the one volume."), item("rules", "nightly", 1, "Drawings change by day."),
          item("store-kind", "dd-virtual", 1, "Small enough for software."), item("app", "crash-copy", 1, "Nothing here is a large database.")],
         [("Through the server", "nearly everything"), ("Gain from the direct way", "none"), ("Better spent on", "a second server")]),
]
