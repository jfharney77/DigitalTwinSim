"""An office that counted holes first, and a small firm that needs hardly any. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("new-office", "A new office with 100 desks", "An insurer furnishes an open office that visitors walk through, and wants everything held.",
         ["There are 300 things: 100 laptops, 100 docks and 100 monitors. The first idea was 300 of the locks that came with the laptops, for $7,497. They would have held 200 things and left every monitor loose.",
          "Somebody looks into the slots and counts. Wedge for the laptops, standard for the monitors, and either for the docks. The order becomes 200 wedge locks and 100 standard ones, for $8,297, and nothing is left over.",
          "Locks with heads to change would have cost $11,697. In an office where the devices change every year, or where nobody has the time to count, the extra $3,400 would be worth a thought. Here they stay in the budget."],
         [item("kind", "counted", 300, "200 wedge, 100 standard."), item("opening", "with-number", 300, "No 300 keys."), item("laptop-side", "has-wedge", 100, "Looked at, not assumed."), item("dock-side", "both-slots", 100, "They take the wedge locks."),
          item("monitor-side", "t-bar", 100, "The kind that was nearly forgotten."), item("fitting", "by-the-book", 300, "Without a scratch.")],
         [("Held", "300 of 300"), ("Spent", "$8,297"), ("Left over", "none")]),
    case("two-rooms", "A small firm behind a locked door", "Six people work in two rooms that are locked at night, and half of them have tablets.",
         ["The firm asks for a quote for cable locks on everything. Three of the six devices are tablets without a slot. No lock will ever hold those, and none can be added.",
          "For the other three a cable would work. But nobody walks through these rooms who doesn't belong there, and at night the door is locked. What is at risk is the bag on the train, and there is no leg of a desk on a train.",
          "So the firm buys one lock with heads to change for the laptop at the front desk, and a drawer that can be locked for the tablets. The rest of the money is better spent on making sure that a stolen device can't be read."],
         [item("kind", "universal", 1, "For the front desk, whatever stands there next year."), item("opening", "with-number", 1, "Everybody at the front desk knows it."), item("laptop-side", "has-none", 3, "Into the drawer at night."), item("fitting", "by-the-book", 1, "Once.")],
         [("Locks bought", "1"), ("Tablets", "3, in a drawer"), ("Spent on locks", "$38.99")]),
]
