"""Two owners of VMware servers, one with room next door and one without. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("city", "A city with four clusters of eight", "A city's computer department runs 32 servers in four groups and used to update them on four Sundays a year.",
         ["Each group is about 70% full. While one server is away the other seven rise to 80%, and nobody at the counters notices.",
          "The four groups can be done side by side, because each lends its own room. With an hour for each server all 32 are done in eight hours, on a working day, and the Sundays are free.",
          "What the city has to defend is the empty room. Every year somebody will point at 30% of unused servers and want to fill them. The answer is that 12.5% is the price of these quiet "
          "Tuesdays, and that another 12.5% is there in case a server breaks."],
         [item("spare", "two-servers", 4, "One away and one broken, in each group."), item("who", "dells-way", 4, "These clusters are not under Lifecycle Manager."),
          item("mover-mode", "automatic", 4, "Nobody clicks 32 times."), item("list", "own-list", 1, "Tried on a test server first."), item("clusters", "side-by-side", 1, "Four at once, of the 15 that are "
          "allowed."), item("disks", "outside", 1, "On a shared storage box.")],
         [("While one is away", "80% full"), ("All 32 servers", "eight hours"), ("Highest load that works", "87.5%")]),
    case("shop", "A shop with two servers", "A furniture shop runs its till, its stock and its mail on two servers.",
         ["With two servers the neighbour has to take everything. That fits only if each is at most half full. The shop's are at 60%, so four of the twelve machines on each have nowhere to go.",
          "The shop closes at eight in the evening. It can switch off the four machines it needs least, or update after closing time and let everything stop for an hour. Neither needs this program "
          "and its licence for each server.",
          "If it is ever to run day and night, a third server helps more than anything else: with three, two thirds full is enough."],
         [item("spare", "no-spare", 2, "60% on two servers is too much."), item("who", "vmwares-way", 1, "If anything. By hand is fine for two."), item("mover-mode", "by-hand", 1, "Somebody is there anyway."),
          item("list", "dell-list", 1, "Nobody has time to keep a list."), item("clusters", "in-turn", 1, "There is only one."), item("disks", "outside", 1, "One small storage box.")],
         [("While one is away", "120%, which does not fit"), ("Highest load that works", "50%"), ("Better choice", "an hour after closing time")]),
]
