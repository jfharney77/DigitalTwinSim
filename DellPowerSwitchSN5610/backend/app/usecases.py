"""One buyer the shared buffer serves well, and one who can't lean on it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("storage-hall", "Storage for a film studio", "Editing machines read from a set of storage servers, and now and then two answers arrive at once.",
         ["Most of the time every port runs far below its speed. Sometimes two storage servers answer the same editing machine in the same moment, and that one port jams. By the twin's "
          "rule it may hold 80 MB, which covers a pile-up of 0.8 ms at full speed.",
          "The jams come one or two at a time and at different ports, and that is what one shared buffer is good at. A buffer with a wall would have given each of them 40 MB "
          "and left the rest idle.",
          "The studio still switches on marking. The buffer buys less than a thousandth of a second, and a longer jam needs senders that slow down."],
         [item("speeds", "two-400", 32, "The storage servers and the editing room's switches."), item("cables", "optics", 32, "The rooms are far apart."),
          item("sharing", "alpha-one", 1, "Jams are rare and lonely."), item("lossless", "marking", 1, "For jams that outlast the buffer."), item("software", "sonic", 1, "Dell's own."),
          item("model", "sn5610", 1, "Two supplies may fail.")],
         [("One jammed port may hold", "80 MB"), ("Its share fills in", "0.8 ms"), ("Verdict", "a good fit")]),
    case("gpu-hall", "A GPU cluster that talks in chorus", "Hundreds of GPUs exchange results at the same instant, by design.",
         ["Here many ports jam together, every few milliseconds, because all GPUs finish a step at the same time. With 32 ports jammed each may hold 4.8 MB, and that is full in "
          "0.05 ms.",
          "This buyer should not choose the switch for its buffer. No buffer of this size helps against 32 jams at once. What helps is slowing the senders in time, with "
          "marking and pausing on every server and switch, and spreading the traffic so that fewer ports jam.",
          "The switch may still be right for its speed. The size of the buffer should not be what decides it."],
         [item("speeds", "two-400", 64, "128 GPUs at 400G."), item("cables", "copper", 64, "The servers stand beside the switch."), item("sharing", "alpha-low", 1, "Keep room for the next jam."),
          item("lossless", "marking", 1, "The first thing to act."), item("lossless", "pause", 1, "The last resort, so that nothing is lost."),
          item("software", "cumulus", 1, "From the maker of the chip."), item("model", "sn5610", 1, "For its speed.")],
         [("Each of 32 jammed ports may hold", "4.8 MB"), ("Its share fills in", "0.05 ms"), ("Verdict", "buy it for speed, slow the senders")]),
]
