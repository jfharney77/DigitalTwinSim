"""One buyer who has to throw the key away, and one who should keep it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("stockbroker", "A stockbroker with a law to follow", "A brokerage of 80 people must keep its trading records so that nobody can alter them.",
         ["The rule the firm falls under, SEC 17a-4(f), asks for storage from which even the owner can't remove a record. The strict mode is made for it, and the firm's lawyer has confirmed that it applies.",
          "The firm first builds a small test cluster and runs all its tools against it for a month. Two of them need root and are replaced. Only then is the real cluster set up, and in the strict mode from "
          "the first minute.",
          "It holds the records and nothing else. The ordinary files stay on another store, so nobody will wish for root later."],
         [item("which-mode", "strict-mode", 1, "Required by law."), item("lock-length", "by-law", 1, "Confirmed by the lawyer."), item("what-goes-in", "records-only", 1, "Nothing else belongs there."),
          item("daily-work", "roles", 6, "Six people, six roles."), item("trial", "test-cluster", 1, "One month."), item("second-copy", "strict-pair", 1, "In another building.")],
         [("Who can delete a record early", "nobody"), ("Tools replaced", "2"), ("Way back", "none, and none needed")]),
    case("sounded-safer", "A clinic that thought it sounded safer", "A clinic fears blackmail by hackers and wants the strictest lock there is.",
         ["No law asks the clinic for the strict mode. It wants its patient files to survive a stolen password. That is a good wish, and there are ways to it that can be undone.",
          "In the ordinary mode the clinic can lock folders as well. Root stays, and with it the risk that a thief gets root. The answer to that is a locked copy on a separate backup store, with other passwords.",
          "This buyer should keep the key. With the strict mode, every tool that needs root would fail from the first day, and in three years, when the clinic wants to rearrange its storage, it would have to buy a "
          "second cluster."],
         [item("which-mode", "ordinary-mode", 1, "No law asks for more."), item("lock-length", "by-law", 1, "For patient files."), item("what-goes-in", "records-only", 1, "Finished files only."),
          item("daily-work", "roles", 3, "Root is used as little as possible."), item("trial", "test-cluster", 1, "Still a good idea."), item("second-copy", "one-place", 1, "Plus a locked backup store elsewhere.")],
         [("Can change its mind", "yes"), ("Second cluster needed later", "no"), ("Still to watch", "root's password")]),
]
