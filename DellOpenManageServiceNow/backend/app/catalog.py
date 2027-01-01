"""What there is to decide around the link, and what each choice leaves to people."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("scope", "What is linked", "The choice this twin is about.", "Each list needs a connection of its own", ["link", "console", "dell-cases"],
             option("nothing-linked", "Nothing", "Tickets are typed in by hand.", "In the example 10 of 40 faults agree."),
             option("console-only", "The console", "Every fault gets a ticket.", "The 12 with a case at Dell don't show it."),
             option("console-and-dell", "The console and Dell's cases", "All lists say the same.", "Needs Dell's gateway service to be set up as well.")),
    category("alerts", "Which alerts make a ticket", "Rules in the link.", "Critical alerts and warnings by default", ["link", "help-desk"],
             option("critical-warning", "Critical and warning", "The setting it comes with.", "A noisy month makes many tickets."),
             option("filtered", "Only some of them", "Chosen by kind of server, message or service tag.", "What is filtered out is seen in the console only.")),
    category("urgency", "How urgent a ticket is", "Set by the link when it opens the ticket.", "People can set it otherwise", ["help-desk"],
             option("as-delivered", "As delivered", "High for critical alerts, medium for warnings.", "Every critical alert then looks equally urgent."),
             option("own-urgency", "The firm's own", "Another urgency and impact for each kind.", "Somebody has to agree on it first.")),
    category("seen", "Marking an alert as seen", "What the console shows once the ticket exists.", "Needs an account with administrator rights", ["console", "password"],
             option("mark-seen", "Mark it", "The server team sees that it has been passed on.", "Seen doesn't mean repaired."),
             option("leave-unseen", "Leave it", "The console shows it as new.", "Two teams may start on the same fault.")),
    category("interval", "How often it looks", "A schedule in the link.", "15 minutes by default, or on demand", ["clock"],
             option("quarter-hour", "Every 15 minutes", "Early enough for a broken part.", "The console can still warn the server team at once."),
             option("on-demand", "When somebody asks", "Useful right after a repair.", "Not a way to run a help desk.")),
    category("watching", "Who watches the link", "The part that is easily forgotten.", "No page read says whether it reports its own failure", ["password", "help-desk"],
             option("weekly-test", "A test fault every week", "If no ticket appears, the link is broken.", "Takes a minute and needs a name on the rota."),
             option("nobody", "Nobody", "Works until the password runs out.", "Then an empty list looks like a good week.")),
]
