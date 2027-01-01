"""What there is to choose around Cloud Snapshot Manager, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("scope", "How the plan knows its machines", "The choice this twin is about.", "One plan goes by names or by a tag", ["list", "word"],
             option("by-name", "By a list of names", "Exactly these machines.", "Right for a few that never change. Out of date everywhere else."),
             option("by-tag", "By a word on the label", "Whatever carries it, now and later.", "Only as good as the typing.")),
    category("labels", "Who writes the labels", "The word has to be on the machine first.", "The labels live in the cloud, not in this service", ["word", "field"],
             option("by-hand", "People type them", "Quick to begin with.", "Expect capitals, spaces and new spellings."),
             option("by-tool", "The tool that makes the machines", "Every machine is born with the word.", "Somebody has to write it into the tool once."),
             option("by-rule", "A rule in the cloud", "A machine without the word isn't allowed to start.", "Strict. Programmers will ask for exceptions.")),
    category("clouds", "Which cloud", "One screen for all three.", "They read labels differently", ["field"],
             option("amazon", "Amazon", "Machines, disks and several kinds of databases.", "Capital letters count."),
             option("microsoft", "Microsoft Azure", "Machines and stores for files.", "Capital letters don't count."),
             option("google", "Google", "Machines. Tags are called labels here.", "No copies to other regions or accounts through this service.")),
    category("timing", "How often, and how long to keep", "Each plan has its own timetable.", "Every snapshot costs room in the cloud until it's deleted", ["timetable", "snapshots"],
             option("nightly", "Every night, kept for a month", "The usual start.", "At worst a day's work is lost."),
             option("hourly", "Every few hours, kept for a week", "For databases.", "More snapshots to pay for."),
             option("monthly", "Once a month, kept for years", "For the auditors.", "Better moved to cheaper storage.")),
    category("copies", "Where a copy goes", "A snapshot lives in the same cloud as the machine.", "Copies to other regions and accounts aren't offered for Google", ["snapshots"],
             option("same-place", "Nowhere else", "Cheapest.", "Whoever breaks into the account can delete the snapshots too."),
             option("other-region", "Another region or account", "Against a failure in one place, or a stolen account.", "The cloud charges for moving and keeping it."),
             option("data-domain", "A Data Domain in the cloud", "Stores equal parts once.", "Cheaper for copies that are kept long. One more thing to run.")),
    category("checking", "Who looks for gaps", "The nightly report can't show them.", "The report of unprotected machines has to be ordered", ["left-out", "nightly-report"],
             option("weekly-report", "The report of unprotected machines, every week", "Ordered once, then it comes by itself.", "Somebody has to read it."),
             option("nobody", "Nobody", "How it is if nothing is set up.", "You find out on the day you need the backup.")),
]
