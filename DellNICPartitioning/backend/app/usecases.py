"""Two buyers: one whose trouble goes out, and one whose trouble comes in. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("small-office", "Two servers and a storage box", "An engineering office with two servers, one cable each, and guests that are moved once a month for updates.",
         ["When a guest leaves a server for the other, that server's disks used to stall. With four partitions, a guaranteed quarter for each and no upper limit for three of them, that is over for the server that sends.",
          "The server that receives has the same trouble as before. With only two servers the remedy is simple. Both cards hold the partition for moves to half the cable, so neither can flood the other. A move then takes longer, and once "
          "a month that doesn't matter.",
          "Nobody here runs the switch for a living. That is a good reason to put the limit on both cards and leave the switch alone."],
         [item("limits", "limit-move", 2, "On both servers, so that each protects the other."), item("shares", "shares-equal", 2, "A quarter each will do."), item("far-end", "far-sender", 2, "There are only two that can send."),
          item("cables", "one-cable", 2, "As it is today."), item("card", "card-can", 2, "Checked first."), item("faster", "stay-ten", 2, "Nothing to buy.")],
         [("Disks while a guest leaves", "1 Gb/s, all they want"), ("Disks while one comes in", "1 Gb/s, with the limit on both cards"), ("Cost", "slower moves")]),
    case("sixty-hosts", "Sixty servers that move guests all day", "A hosting company where a program moves guests from busy servers to quiet ones, at any hour.",
         ["Here a guest comes in as often as one leaves. Partitions on the cards would solve half of it, the half that is easy to test. The other half shows up as slow disks on a server where nothing unusual was going on.",
          "This buyer shouldn't rely on partitions. It takes a rule at the switch for what goes to each server, made together with the network people, or cards fast enough that a move doesn't fill them. A rule on sixty cards would also work, "
          "until the sixty-first server arrives without it.",
          "At 25 Gb/s a move still takes what it can get, but it is over in less than half the time."],
         [item("far-end", "far-switch", 60, "One rule for each port to a server."), item("faster", "go-25", 60, "Helps in both directions."), item("cables", "two-cables", 60, "Two ports to two switches."),
          item("limits", "limit-open", 60, "Where partitions are used at all."), item("card", "card-can", 60, "The choice of card narrows if partitions are wanted.")],
         [("Partitions alone", "protect what is sent"), ("What is needed", "a rule at the switch"), ("Who has to agree", "the network department")]),
]
