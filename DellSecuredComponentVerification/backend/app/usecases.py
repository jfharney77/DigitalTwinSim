"""Two buyers: one who gets all of it on the first day, and one who gets a mismatch. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

from .engine import compare
from .facts import LISTED, PARTS

#: The reseller puts all of the memory in.
_match, _bad = compare(range(PARTS["memory"]))

USE_CASES = [
    case("bank", "A bank with its own loading dock", "Forty servers a year come straight from Dell and are opened by the bank's own people.",
         ["Each crate is opened on the dock, the server is put on a bench and the check is run before anything else happens. It takes one person a morning for a delivery. The report goes into "
          "the file of that server.",
          "A match closes the question of the journey for good, and that was the question. The bank does not run the check again after repairs. For those it relies on the log its "
          "technicians keep anyway."],
         [item("licence", "with-licence", 40, "One for each server."), item("route", "direct", 1, "No stops where the crate is opened."), item("program", "from-app", 1, "No system is installed yet."),
          item("order", "mind-order", 1, "A moved part is worth a question too."), item("moment", "on-arrival", 1, "Before anything is changed."), item("record", "keep-log", 1, "They have one.")],
         [("Lines that match on arrival", f"{LISTED} of {LISTED}"), ("Runs for each server", "1")]),
    case("reseller", "An office that buys through a shop", "The shop orders servers with little memory and puts its own in.",
         [f"The servers leave Dell with a signed list. The shop opens them and fits sixteen modules of its own. The check then reports {_bad} mismatches and {_match} matches on the first "
          "day, and it is right.",
          "The office can't tell the shop's memory from anyone else's by this report. It should order the servers with the memory it wants, straight from Dell, or leave the licence "
          "out and spend the money on a shop it trusts."],
         [item("licence", "without-licence", 1, "It would report the shop's own work."), item("route", "reseller", 1, "The memory goes in there."), item("moment", "on-arrival", 1, "Too late here, the crate was opened."),
          item("order", "ignore-order", 1, "No use to them."), item("record", "keep-log", 1, "Ask the shop for the serial numbers of what it fits.")],
         [("Lines that match on arrival", f"{_match} of {LISTED}"), ("Mismatches with no crime", str(_bad))]),
]
