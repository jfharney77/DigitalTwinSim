"""Two buyers: one who unpacks new servers, and one whose servers have been at work for years. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("delivery", "Twenty new servers on a pallet", "A hosting firm unpacks twenty equal servers and wants them ready on the same day.",
         ["One person sets the first server and lets it write the file as a clone. That is an hour. The other nineteen get the file over the network, restart, and are done, disks included. By hand it would have been nineteen more hours, with nineteen "
          "chances to forget something.",
          "The clone file is right here, with everything in it. Nothing is on the disks. When all twenty are running, the firm should take one more step: put the clone file away and keep a second one without the disks for everyday "
          "use."],
         [item("kind", "clone", 1, "Made for this."), item("scope", "everything", 19, "The disks are empty."), item("passwords", "hashes", 1, "The same sign-ins everywhere."), item("trial", "one-first", 1, "Then the other eighteen."),
          item("restarting", "orderly", 19, "Nothing is running yet."), item("reach", "script", 1, "Nineteen at once.")],
         [("Work", "1 hour in place of 20"), ("Data lost", "none, there were none")]),
    case("old-fleet", "A hospital's servers that have drifted", "Twenty servers have been running for three years, and a check finds four whose settings differ.",
         ["Nobody should send these four the file from the first day. It would put the settings right and empty four servers. What they need is a file without the RAID part, and a look at the difference first: perhaps the change that was made at "
          "night was a good one, and the model should follow it.",
          "The restart is the second price. Most settings only take effect after one, so each of the four has to be cleared of its work for a short time. With that planned, the correction is harmless.",
          "Before any of this, the hospital checks last night's backup. The configuration file holds settings and brings no patient record back."],
         [item("kind", "basic", 1, "The kind that doesn't erase."), item("scope", "no-raid", 4, "The disks are full."), item("passwords", "no-passwords", 1, "They have not drifted."), item("trial", "with-preview", 4, "A check that costs nothing."),
          item("restarting", "orderly", 4, "One after another."), item("reach", "one-by-one", 4, "Four are few enough to watch.")],
         [("Settings put right", "4 of 4"), ("Data lost with the full clone file", "all of it, on 4 servers"), ("Data lost this way", "none")]),
]
