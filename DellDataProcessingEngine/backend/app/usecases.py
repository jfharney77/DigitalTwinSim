"""Two buyers: one with a single huge account, one whose files are all alike. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("retailer", "Two years of sales, every night", "A chain of shops joins its sales to its customers. Whoever pays without a card is booked on one account.",
         ["That one account has a hundred times as many rows as any other piece. With pieces left whole, 19 of 20 workers wait for most of the job. Doubling the workers would "
          "save 5 seconds of 109, and would cost nearly twice as much.",
          "With the engine's check switched on, the same job takes 15 seconds. The firm should look at its nightly report for the longest piece before it buys a single server.",
          "The nightly totals by customer are another kind of work, and the cure isn't described for them. For those it may pay to count the big account in a job of its own."],
         [item("cutting", "two-hundred", 1, "Good enough for this size."), item("oversize", "cut-them", 1, "The account without a card."), item("oversize", "apart", 1, "For the totals by customer."),
          item("workers", "few", 20, "More would only wait."), item("pools", "own-pool", 1, "The shops need the table by six."), item("start", "scheduled", 1, "Every night at two."),
          item("storage", "objectscale", 1, "Sales arrive as objects.")],
         [("With the big piece whole", "109 seconds"), ("With the piece cut", "15 seconds"), ("With 40 workers and no cut", "104 seconds")]),
    case("laboratory", "Ten thousand files of one size", "A laboratory reworks its measurements, and every file has the same length.",
         ["All pieces are alike, so nobody ever waits long, and the check finds nothing to cut. Here more workers really do help: twice as many are finished in about half the time.",
          "But the lab should ask first whether it needs an engine like this one. If a night's files fit into one good server, that server is simpler to run, and there is nothing to "
          "share out. Dell sells the engine through its sales people as part of a larger platform, which is a lot for one laboratory."],
         [item("cutting", "two-hundred", 1, "The files decide the sizes anyway."), item("oversize", "cut-them", 1, "It does no harm, and it never acts."), item("workers", "many", 40, "All of them have work."),
          item("start", "on-request", 1, "When an experiment ends."), item("storage", "powerscale", 1, "The files are there already.")],
         [("Waiting", "almost none"), ("Pieces cut", "none"), ("First question", "would one server do?")]),
]
