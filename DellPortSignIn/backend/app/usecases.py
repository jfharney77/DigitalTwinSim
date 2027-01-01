"""Two offices with the same rule and different printers. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("insurance-office", "An insurer with 100 sockets on one floor", "Visitors walk past open sockets every day, and the auditors have noticed.",
         ["On the first morning 62 laptops are in after two seconds, and nobody notices anything. At the printers people stand for a minute and a half and call the help desk.",
          "The firm measures its laptops. The slowest needs 40 seconds. So the wait is set to 45, and the printers save half of their time without one laptop being locked out. A wait of 10 would have put eight people outside "
          "every morning.",
          "The larger part of the money goes into a second sign-in server. With one alone, a single failed computer would keep 100 devices out on a Monday."],
         [item("wait", "wait-45", 1, "Longer than the slowest laptop."), item("proof", "certificate", 70, "One for each laptop."), item("silent", "by-address", 25, "All printers and cameras are on the list."),
          item("servers", "two-servers", 1, "The rule is worth no more than the server."), item("where", "every-socket", 1, "After the list was complete.")],
         [("In when the wait is over", "95 of 100"), ("Strangers outside", "5 of 5"), ("Printers wait", "45 s and not 90")]),
    case("warehouse", "A warehouse with 60 scanners and four laptops", "Nearly everything here is silent, and it is locked up anyway.",
         ["Sixty scanners and label printers can't answer the question. With this rule every one of them would wait and then be let in by its number, so the question itself would do the work for four laptops.",
          "One sign-in server stands in another town, over a line that fails now and then. Each time it did, a scanner that was unplugged and plugged in again would stay dark, and the trucks would wait.",
          "This buyer shouldn't turn it on everywhere. The two sockets in the visitors' room get the rule. For the scanners a fixed address at each socket, set in the switch itself, needs no server at all."],
         [item("wait", "wait-10", 1, "No slow laptops in the visitors' room."), item("proof", "password", 4, "Four laptops, known by name."), item("silent", "open-socket", 60, "Locked building, and no server needed."),
          item("servers", "one-server", 1, "Enough for two sockets."), item("where", "public-rooms", 2, "Only where strangers come.")],
         [("Sockets that ask", "2"), ("Scanners that depend on the server", "none"), ("Better for the rest", "a fixed address in the switch")]),
]
