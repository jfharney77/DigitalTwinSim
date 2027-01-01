"""Two buyers with the same number of cables and very different packets. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("trading-firm", "A trading firm with short messages", "An exchange and its members send each other prices, orders and answers, day in, day out.",
         ["A price is a few dozen bytes. With its address it comes to a packet of 100 to 200. At 128 bytes the Z9664F-ON would carry 12,077 Gb/s at the most and the SN5400 all 25,600.",
          "On a quiet day neither figure is reached. The buyer pays for the worst minute of the year, when everybody sends at once and every packet is small. In that minute a switch that runs out of packets drops them, with half its "
          "cables empty, and the usual displays of busy cables show nothing wrong.",
          "They should still ask for a test with their own traffic. The sheet's number is for ideal packets."],
         [item("model", "sn5400", 2, "Two, so that one may fail."), item("sizes", "tiny", 1, "100 to 200 bytes."), item("ports", "split-100", 32, "128 servers at 100G."), item("buffer", "buffer-160", 1, "For the burst at the opening."),
          item("software", "sonic", 1, "The usual choice."), item("power", "copper-cables", 1, "Everything is in one room.")],
         [("Average packet", "about 128 bytes"), ("Z9664F-ON at best", "47% full"), ("SN5400", "full")]),
    case("backup-store", "A storage network with large packets", "A hospital group copies pictures and backups between its halls at night.",
         ["The packets have 9,000 bytes. To fill all 64 cables it takes 0.4 billion of them a second. Either switch could read many times that.",
          "For this buyer three times as many packets a second bring nothing at all. The choice should fall on the price, the buffer, the software their people know, and the delay. If those speak for the SN5400, good. The 33.3 billion "
          "should not."],
         [item("model", "z9664f", 2, "Or the other, if it is cheaper."), item("sizes", "bulk", 1, "9,000 bytes."), item("ports", "whole-400", 64, "Between halls."), item("buffer", "buffer-114", 1, "Look here first, when many send to one."),
          item("software", "sonic", 1, "The same in all halls."), item("power", "optics", 1, "The halls are apart.")],
         [("Packets needed", "0.4 billion a second"), ("Difference between the two", "none"), ("Look at", "price, buffer, software")]),
]
