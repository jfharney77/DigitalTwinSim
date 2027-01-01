"""What there is to choose around uplink failure detection, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("group", "The group", "Which cables above decide over which ports below.", "Has to be set up by hand on each switch", ["function", "way-up-left", "left-switch"],
             option("all-servers", "All ports to the servers", "Every server leaves at once.", "Right when all of them have a second cable."),
             option("some-servers", "Only servers with two cables", "Ports with a single cable stay out of the group.", "Those servers keep their neighbours when the way up is gone.")),
    category("partial", "When only some ways up are gone", "Two cables up, and one is cut.", "The remaining cable may be too thin for everybody", ["way-up-left", "ports-off"],
             option("wait-for-last", "Wait for the last one", "As delivered on OS10.", "Nothing is turned off while one way up still works."),
             option("shed-some", "Turn off a set number", "Some servers move to the other switch at once.", "You choose the number. It eases the cable that is left.")),
    category("recovery", "Coming back", "What happens when the way up returns.", "Can be chosen for each group", ["left-switch", "ports-off"],
             option("by-itself", "By itself", "The ports come on again when a way up does.", "No one has to be there."),
             option("by-hand", "By hand", "Somebody turns the ports on.", "For people who want to see first that the repair holds.")),
    category("switches", "The two switches", "Whether they know each other.", "Dell calls the cable between them not a best practice for this case", ["left-switch", "right-switch"],
             option("two-singles", "Two single switches", "They share nothing.", "The case on this page. Without the function a dead way up goes unnoticed."),
             option("joined-pair", "A pair joined by cables (VLT)", "Traffic can cross to the other switch.", "It gets through, and it fills a cable that wasn't meant for it. Dell recommends the function here too.")),
    category("server-cables", "Cables to each server", "What the whole thing rests on.", "With one cable the function has nothing to offer", ["servers"],
             option("two-cables", "Two, working as a team", "One to each switch.", "The server changes over when a light goes out."),
             option("one-cable", "One", "Cheaper by a port and a cable.", "Turning off its port only takes away its neighbours too.")),
    category("ways-up", "Cables up from each switch", "How likely it is that all are gone.", "Two cables in one duct can be cut by one accident", ["way-up-left", "way-up-right"],
             option("two-together", "Two, by the same way", "One may fail.", "A digger or a careless hand takes both."),
             option("two-apart", "Two, by different ways", "One accident takes only one.", "The function then has very little to do, and that is good.")),
]
