"""What there is to choose in Dell Client Device Manager, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("first-group", "Who goes first", "The PCs that meet a new update on its first day.", "Useful only if it holds some of every kind", ["first-group"],
             option("few-mixed", "About 5%, from all departments", "Fifty of a thousand.", "Finds a fault that hits one PC in eight. One that hits a single PC in a thousand will probably slip through."),
             option("larger-mixed", "10 to 20%, by model", "Some of each model and each program.", "Finds rarer faults, and more people have a bad day when there is one."),
             option("it-only", "Only the IT department", "Easy to ask, quick to help.", "They rarely use the programs the others depend on.")),
    category("waiting", "Days for the others", "How old an update must be before they see it.", "0 to 45 days", ["large-rule"],
             option("no-wait", "0 days", "Everybody at once.", "Fastest for good updates and for bad ones."),
             option("one-week", "7 days", "A shorter wait.", "Good updates and urgent ones come sooner, and IT has half the time to notice a bad one."),
             option("two-weeks", "14 days", "The figure in this story.", "Enough if somebody reads the calls within two weeks."),
             option("longest", "45 days", "The most Dell allows.", "Very quiet, and a security repair is six weeks late unless IT steps in.")),
    category("kinds", "Kinds of update", "Which updates a PC takes at all.", "Security, critical, recommended and optional can each be left out", ["update", "urgent-repair"],
             option("everything", "All kinds", "Nothing is forgotten.", "The most changes, and the most chances of a fault."),
             option("needed-only", "Security and critical only", "Fewer changes.", "The waiting days still count for them, as far as Dell's list says.")),
    category("stopping", "Stopping an update", "What IT does when the calls come in.", "A blocked update is skipped, not removed", ["block-list", "help-desk"],
             option("block-one", "Block that one", "The rest go on arriving.", "PCs that already have it must be put right one by one."),
             option("longer-wait", "Raise the days", "One change for all updates.", "Buys time, and delays the good ones too.")),
    category("security", "The security part", "The second half of the program.", "Takes over from Dell Trusted Device", ["urgent-repair"],
             option("with-security", "Installed as well", "Checks the PC's firmware for known holes.", "Tells IT which PCs the waiting rule is leaving open."),
             option("updates-only", "Updates alone", "Less to look after.", "Nobody is told how urgent a waiting repair is.")),
    category("calls", "While somebody is in a video call", "When an update may start.", "Teams, Zoom and Avaya are recognised", ["first-group", "large-group"],
             option("pause", "Pause during calls", "Dell's brochure names it.", "A PC that is always in calls gets its updates late."),
             option("night", "Install at a fixed hour", "Nobody is disturbed.", "Laptops that are closed at that hour miss it.")),
]
