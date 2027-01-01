"""Two people with a question about their network. Sampling answers only one of them. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("slow-nights", "Slow nights at a hospital's archive", "Every night the line between two buildings is full, and nobody knows with what.",
         ["The line runs at 10 Gb/s and is full for hours. 26 seconds give 1,000 samples, and an hour gives more than 130,000. By then the shares are known to a quarter of a point, far more exactly than anybody needs.",
          "So the usual rate stays as it is. The answer is a list of the largest senders. If the backup is on top with 70 percent, it can be moved to another hour, and that settles it without buying a faster line."],
         [item("system", "os10", 2, "One switch at each end."), item("rate", "few", 1, "The line is busy."), item("strip-length", "usual-strip", 1, "Who and what is enough."), item("collector", "one-collector", 1, "On a server that is there already.")],
         [("Good enough after", "26 seconds"), ("Load for the samples", "about 0.04 Mb/s")]),
    case("one-visitor", "Was somebody here last night?", "A law firm finds a strange name in a list and wants to know whether that computer sent anything last night.",
         ["sFlow was on all night, and it won't help. A visitor who sent 20 packets is in the samples once in about 1,640 nights. An empty result would prove nothing, and that is the dangerous part, because it looks like good news.",
          "Even at the finest setting, 1 in 4,096, the chance is only 1 in about 200. This firm needs the log of its firewall, which writes down every attempt. sFlow is still worth turning on for the question of who fills the line."],
         [item("other-way", "logs", 1, "They note every attempt."), item("other-way", "mirror", 1, "For the next night, on the one line that matters."), item("rate", "few", 1, "For the daily picture only."), item("collector", "one-collector", 1, "For the daily picture only.")],
         [("Chance in the samples", "0.06%"), ("Where to look", "the firewall's log")]),
]
