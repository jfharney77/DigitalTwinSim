"""What there is to choose around Cloud Tier, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("what", "Which backups to send", "The choice this twin is about.", "Only pieces that nothing at home needs come free", ["old", "home"],
             option("living-servers", "Old backups of servers that are still running", "Most pieces are shared.", "Little room comes free, and the cloud fills up."),
             option("closed-projects", "Projects that nobody backs up any more", "Hardly anything is shared.", "Nearly all of it comes free. Start here.")),
    category("age", "The age rule", "From how many days on a backup leaves.", "Set for each group of backups", ["rule", "old"],
             option("after-14-days", "After 14 days", "Much goes up.", "The youngest of them are the ones most like last night's."),
             option("after-a-year", "After a year", "Only what is kept for the auditors.", "Less traffic, fewer fetches.")),
    category("estimate", "Ask before you send", "The box can work out how much would come free.", "The figure is not the size the cloud needs", ["home", "twice"],
             option("estimate-first", "Run the estimate", "One command, nothing is moved.", "Do it for each group of backups and send the ones that pay."),
             option("just-send", "Send and see", "Quick to set up.", "The first bill is the estimate.")),
    category("sweeping", "The clean-up", "It alone makes room at home.", "It takes strength from the box while it runs", ["cleanup"],
             option("weekly", "Weekly, Tuesday 06:00", "The setting it comes with.", "Move before Tuesday, or wait a week for the room."),
             option("after-moving", "Straight after a move", "Room today.", "The box is busy for hours.")),
    category("unit", "Cloud units", "Where the moved backups live.", "Two at most, and they share nothing with each other", ["cloud"],
             option("one-unit", "One", "Everything up there is shared among itself.", "One provider."),
             option("two-units", "Two, with two providers", "Not tied to one of them.", "What both need is stored and paid for a third time.")),
    category("fetching", "Reading an old backup", "It happens rarely and always in a hurry.", "Providers usually charge for reading", ["old", "cloud"],
             option("recall", "Fetch it home first", "Works everywhere.", "Needs room at home, and time."),
             option("direct", "Read it where it is", "No room needed.", "From version 7.7, with Amazon or Dell's ECS.")),
    category("instead", "Other ways to get room", "The cloud is one of several.", "Compare them for each terabyte won at home", ["bill-home", "bill-cloud"],
             option("more-shelves", "More disks for the box", "New pieces are shared with everything there.", "Bought once, and it stays one place to look."),
             option("shorter-keeping", "Keep backups for less time", "Costs nothing.", "Frees only what nothing newer needs, by the same rule.")),
]
