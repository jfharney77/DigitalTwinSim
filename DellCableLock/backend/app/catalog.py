"""What there is to choose around a cable lock, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("kind", "The kind of lock", "The choice this twin is about.", "A lock fits only the slot it was made for", ["wedge-locks", "standard-locks", "spare-locks"],
             option("wedge-only", "Wedge locks for everything", "One thing to order.", "$24.99 each. Laptops and docks are held, monitors never."),
             option("counted", "Two kinds, counted by slot", "200 and 100 for 100 desks.", "$8,297 for 300 things. Somebody has to look into the slots first."),
             option("universal", "Locks with heads to change", "One kind that fits both slots.", "$38.99 each, $11,697 for 300. About $3,400 more than counting, and nothing to get wrong.")),
    category("opening", "How it is opened", "With a key or with a number.", "Somebody has to keep track of either", ["bill"],
             option("with-number", "A number to dial", "No key to lose.", "The locks in this story are of this kind."),
             option("with-key", "A key", "One key for each lock.", "For an office, look for locks that also open with a master key. Dell's list has some, from $32.99 to $57.99.")),
    category("laptop-side", "The laptop", "What slot the next one has.", "A slot can't be added later", ["laptop", "laptop-slot"],
             option("has-wedge", "With a wedge slot", "Most of today's laptops.", "Older ones may have the standard slot. Look before you order."),
             option("has-none", "Without any slot", "Some very thin devices and tablets.", "A locked drawer, a locked room or a locking case made for it.")),
    category("dock-side", "The dock", "The one thing that takes either.", "One lock in either slot is enough", ["dock", "dock-wedge", "dock-standard"],
             option("both-slots", "A dock with both slots", "WD19 series, WD22TB4, WD25, SD25.", "The place for any lock that is left over."),
             option("no-lock-on-dock", "Leave the dock unlocked", "Saves 100 locks.", "A dock is small and fits into a coat pocket, too.")),
    category("monitor-side", "The monitor", "The longer slot.", "Only a lock with a T holds in it", ["monitor", "monitor-slot"],
             option("t-bar", "A standard lock", "$32.99 in Dell's list.", "The T is pushed in and turned."),
             option("leave-loose", "Leave it loose", "A 27-inch screen is hard to hide.", "A decision some offices make on purpose. It should not be made by an order of the wrong locks.")),
    category("fitting", "Putting it in", "The moment at which cases get scratched.", "Never by force", ["laptop-slot", "monitor-slot"],
             option("by-the-book", "Gently, with the right head", "A click, and it holds.", "One owner had to loosen the anchor with the tool first, which the manual didn't say. His lock still wobbled a little."),
             option("with-force", "Harder", "A scratch, and no lock.", "Dell says that it can damage the case and doesn't secure the device.")),
]
