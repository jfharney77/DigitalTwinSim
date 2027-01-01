"""Two companies, of which one needs this and one does not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank", "Forty departments and three makers", "A bank has arrays from three makers, forty departments, and a request for a new array on the table.",
         ["Each maker has a screen of its own, and each screen says that its arrays are nearly full. None of them says how much of that is in use, because an array can't know.",
          "The bank asks both ends for a month. If it looks like the example here, 43% of what was handed out is empty. That will not all come back, but it is enough to put off the "
          "purchase until the bills have done their work.",
          "It sets the quiet time to thirteen months, since a bank has work that is done once a year. The list is shorter, and nobody calls on the last night of December."],
         [item("ends", "both-ends", 1, "The point of the exercise."), item("quiet-time", "thirteen-months", 1, "Yearly jobs are common here."), item("taking-back", "hide-then-delete", 1, "Some owners never answer."),
          item("money", "real-bill", 40, "One for each department."), item("kind", "set-aside", 2, "The two older makers."), item("reports", "full-when", 1, "For the purchase.")],
         [("Purchase", "put off"), ("What decides", "bills, more than lists"), ("Risk", "a quiet volume that is needed")]),
    case("one-array", "One PowerStore and six servers", "An engineering firm has one array, six servers and one person who looks after both.",
         ["The array takes up space only when something is written. Its own screen shows how much that is, and there is little to win back: empty space was never taken from the "
          "disks.",
          "The one person knows all six servers by name and can ask their users over lunch. This firm should not buy the program. A calendar note to look through the volumes twice "
          "a year does the same."],
         [item("ends", "arrays-only", 1, "The array's own screen."), item("kind", "when-written", 1, "Empty volumes take no disks."), item("taking-back", "ask-then-delete", 1, "Six people to ask.")],
         [("Better choice", "no program"), ("Work instead", "two looks a year")]),
]
