"""Two buyers, one with many servers on shared ports and one with two. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "Thirty servers on one array", "A hospital runs its patient records on thirty servers and a PowerMax.",
         ["A tired optic in one storage port hurts all thirty servers a little. On each of them it looks like a slow morning, and thirty people look for thirty causes.",
          "With PowerPath, each server benches its own path to that port and tells the array. Thirty complaints about one port are hard to miss. The records are quick again before the "
          "optic has been changed, because every server still has three good paths and gives each a third more work.",
          "The price is a daily check. Each morning somebody has to look which paths are on the bench, and send a technician. After a day PowerPath tries them again."],
         [item("paths", "four-paths", 30, "Four for each server."), item("flaky-check", "check-1000", 30, "The same limit everywhere."), item("ageing", "one-day", 30, "The default."),
          item("reports", "array-report", 1, "This is what finds the port."), item("system", "linux-windows", 30, "The records run on Linux."), item("alternative", "with-powerpath", 30, "For the reports.")],
         [("Work left for each good path", "a third more"), ("Culprit", "the port all thirty name")]),
    case("small-office", "Two servers and a PowerStore", "An engineering office has two servers with two cables each.",
         ["Here the arithmetic is less kind. With two paths, benching one leaves a single good cable, and all the work goes over it. That is still better than tripping over a bad one, but there is no "
          "good spare any more.",
          "Both servers run Linux, which has multipathing and a check for unreliable paths of its own. This office should first switch that on, see what it does with a bad cable, and add two "
          "more cables. Then it can ask for a price for PowerPath and see what is left to gain."],
         [item("paths", "two-paths", 2, "What is there today."), item("flaky-check", "check-off", 2, "Nobody has looked yet."), item("ageing", "by-hand", 2, "Two servers can be watched."),
          item("reports", "host-only", 2, "No PowerMax to tell."), item("system", "linux-windows", 2, "Linux."), item("alternative", "built-in", 2, "Try what is already paid for.")],
         [("Good paths after one is benched", "1"), ("First thing to buy", "two cables, not software")]),
]
