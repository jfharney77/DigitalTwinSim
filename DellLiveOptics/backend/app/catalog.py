"""What there is to choose around a Live Optics run, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("length", "How long it watches", "The choice that decides what the answer is worth.", "4 hours at least and 7 days at most", ["collector", "days"],
             option("run-4h", "4 hours", "The least the program accepts.", "Shows a morning. The nightly backup isn't in it."),
             option("run-24h", "24 hours", "One whole day and night.", "The backup is in it. A month's end is not."),
             option("run-7d", "7 days", "The longest run there is.", "Someone has to choose which seven days.")),
    category("adding-up", "How the numbers are added", "The idea of this page.", "The report does this by itself; a spreadsheet does not", ["sum", "quick"],
             option("worst-hours", "Every server's worst hour", "Quick, and possible with old lists.", "Asks for far too much, and for more the more servers there are."),
             option("same-moment", "The same moment on all servers", "What they really want together.", "Only counts what was watched."),
             option("without-top", "The same moment, busiest 5% left out", "The 95th percentile.", "Fine if those minutes can wait. Look at which minutes they are.")),
    category("reading", "What else to read in the report", "Operations a second are one of four numbers.", "An array that is fast enough can still be too small", ["plan"],
             option("read-write", "Share of reads and writes", "Writing costs an array more work than reading.", "Two arrays with the same number can differ here."),
             option("delay", "How long an operation takes", "What the users feel.", "If it is already long, the old array may be holding the numbers down."),
             option("space", "How full the disks are", "The other half of an order.", "Growth has to be added by hand.")),
    category("results", "Where the results go", "Measurements leave the building only if you let them.", "Decide before the run starts", ["collector"],
             option("stream", "To Dell's Live Optics servers", "Sent every five minutes, for a report on the web.", "Dell or a reseller can be given the report."),
             option("local-file", "Into a file", "Stays with you until you upload it.", "For sites whose servers can't reach the internet.")),
    category("names", "Names in the report", "Server names can say a lot about a company.", "Chosen when the program is started", ["groups"],
             option("real-names", "Keep the real names", "Easy to read.", "Everyone who gets the report sees them."),
             option("random-names", "Random names", "Safe to pass on.", "Somebody has to keep the list of what is what.")),
    category("again", "Runs over time", "One run is one week of a year.", "Every program copy expires after 90 days, so fetch a new one", ["days"],
             option("one-run", "Once, before buying", "Usual, and cheap.", "Rests on the week that was chosen."),
             option("two-runs", "A quiet week and the worst week", "The two are compared by hand.", "Needs patience, and a date in the calendar.")),
]
