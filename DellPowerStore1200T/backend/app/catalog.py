"""What there is to choose around a volume in two buildings, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("witness-place", "The witness", "The choice this twin is about.", "It helps only while it is in touch with both arrays", ["witness"],
             option("no-witness", "None", "Nothing to run or to look after.", "If the preferred building is lost, everything waits for a person."),
             option("third-place", "In a third place", "A small server or virtual machine away from both buildings.", "Closes the hole. Needs a third room with its own power and its own network."),
             option("inside-a", "In one of the two buildings", "Tempting when there is no third room.", "It burns with the building it was meant to report on.")),
    category("preferred", "Which side is preferred", "Set when the volume is made, for each volume.", "Can be changed while both sides work", ["flag-a", "flag-b"],
             option("busy-side", "The side with the most work", "Fewest machines to start again when the line breaks.", "The usual choice."),
             option("split-roles", "Some volumes here, some there", "A cut line then stops a part on each side.", "Harder to keep in your head on a bad day.")),
    category("distance", "How far apart", "Far enough that one fire or flood can't reach both.", "At most 5 ms there and back", ["link"],
             option("same-town", "Across town, 10 km", "A tenth of a millisecond for the light.", "One flood may reach both."),
             option("next-town", "The next town, 50 km", "Half a millisecond.", "What this page shows."),
             option("far-away", "800 km", "8 ms for the light alone.", "Not allowed. Use a copy that lags behind.")),
    category("copy-kind", "What kind of copy", "Both arrays can also do it the relaxed way.", "Waiting or losing a little: one of the two", ["volume", "link"],
             option("metro", "The same at every moment", "Metro Volume.", "Nothing is lost, and every write waits."),
             option("lagging", "A little behind", "Copies sent every few minutes.", "No waiting and no limit on distance. The last minutes are gone after a fire.")),
    category("host-paths", "Which array the servers can reach", "Servers can have cables to one site or both.", "Cables to both cost a second network between the sites", ["machines-a", "machines-b"],
             option("own-side", "Only their own", "Simple, and what the map shows.", "When their array stops, the machines have to start again on the other side."),
             option("both-sides", "Both", "Machines can carry on over the long cable when their own array fails.", "Every request then crosses the distance.")),
    category("by-hand", "When a person decides", "Without a witness somebody can tell B to go on. Dell calls it promote.", "Wrong only once is enough", ["array-b", "volume"],
             option("promote", "Promote B after looking", "Someone has made sure that A is really gone.", "Takes as long as it takes to find that person."),
             option("promote-blind", "Promote B at once", "Quick.", "If A was still working, there are now two truths and one of them has to be thrown away.")),
    category("model", "Which PowerStore", "Every PowerStore model can do this.", "Two of them are needed", ["array-a", "array-b"],
             option("p1200t", "1200T", "Two nodes in 2U with 21 slots, and room for more drives in extra boxes.", "The one shown here."),
             option("larger-model", "A larger model", "More processors for more machines.", "Each side should be able to carry everything alone, so size it for all the work and not for half.")),
]
