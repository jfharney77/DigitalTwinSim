"""What the Unisphere for PowerMax twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's aims, in milliseconds. Silver and Bronze are also floors.
AIM_MS = {"Diamond": 0.6, "Platinum": 0.8, "Gold": 1.0, "Silver": 3.6, "Bronze": 7.2}
#: The longest pause, as a multiple of the held-back rank's own aim.
LONGEST_PAUSE = 5

#: Illustrative: what the array can do and what each group asks for, in thousands of requests a second.
ARRAY_KIOPS = 400
BOOKINGS, SHOP, ARCHIVE = 120, 80, 60
ARCHIVE_COPYING = 333
BOOKINGS_PAYDAY = 240
NIGHT = (20, 10, 60)
#: Illustrative: how long the bookings wait for an answer, in milliseconds.
WAIT_QUIET, WAIT_CROWDED, WAIT_NIGHT = 0.4, 1.2, 0.3

_PAPER = ("Dell EMC PowerMax: Service Levels for PowerMaxOS, H17108.1",
          "https://www.delltechnologies.com/asset/da-dk/products/storage/industry-market/h17108-dell-emc-service-levels-for-powermaxos.pdf")
_PLANNER = ("Dell KB 000022528, How does the Workload Planner function",
            "https://www.dell.com/support/kbdoc/en-us/000022528/how-does-the-workload-planner-function")

FACTS = [
    from_dell("Aims for the answer: Diamond 0.6 ms, Platinum 0.8, Gold 1, Silver 3.6, Bronze 7.2. A sixth rank, Optimized, has no aim. The paper is from "
              "September 2019 and covers PowerMax and VMAX All Flash.", *_PAPER, "2026-12-30"),
    from_dell("With storage-class memory in the array the aims are shorter for two ranks: Diamond 0.4 ms and Platinum 0.6.", *_PAPER, "2026-12-30"),
    from_dell("When a higher rank is at risk, the lower ranks get a delay on their answers. It grows step by step, to \"approximately five times the target "
              "response time of the service level\", and shrinks step by step afterwards.", *_PAPER, "2026-12-30"),
    from_dell("Silver and Bronze also have a lower limit, about 3.6 and 7.2 ms. Diamond, Platinum and Gold have none.", *_PAPER, "2026-12-30"),
    from_dell("Optimized takes what it can get, like Diamond, is never held back for another rank, and should not be mixed with the other ranks.", *_PAPER, "2026-12-30"),
    from_dell("Unisphere judges each group every 30 minutes, over the last four hours and the last two weeks. Both in order is stable, one is marginal, neither "
              "is critical.", *_PLANNER, "2026-12-30"),
    worked_out("The longest pause is about 5 × 3.6 = 18 ms for Silver and 5 × 7.2 = 36 ms for Bronze."),
    worked_out("A group keeps the same number of requests waiting, so when its answers take twice as long it gets half as much done. The archive wants 333 and gets "
               "200, so its answers take 7.2 × 333 / 200 = 12 ms. On payday it gets 80, and they take 30 ms. At the longest pause a group still gets a fifth."),
    illustrative("An array that does 400,000 requests a second, what the three groups ask for, and how long the bookings wait. Bronze gives way before Silver: "
                 "Dell's paper says that lower ranks are held back and not in which order."),
    illustrative("The two firms on the use-case page."),
]

#: What was built differently from product_specs/DellUnispherePowerMax.md, and why.
CHANGES = [
    "The spec's question, how fast an idle array answers Bronze, is answered by the last step. A tour's question has to be answered by the signature beat, so the tour "
    "asks what makes the bookings quick again, and the idle array became the beat about the price.",
    "The spec left open how fast the pause grows. The paper gives no figure, so the pauses of 12 and 30 ms are worked out from how much of its work the archive gets done.",
    "The spec asked for the aims on today's PowerMax 2500 and 8500. Dell's current sheets give none, and Dell's newer pages on it lead to a front page, so the aims stay "
    "those of the 2019 paper and say so.",
    "Whether the lower limits of Silver and Bronze can be switched off is still open. The page tells a firm that sells nothing by rank to leave its groups unranked.",
]
