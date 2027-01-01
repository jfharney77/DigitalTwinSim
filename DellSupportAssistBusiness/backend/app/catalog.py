"""What there is to choose around a program that warns, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("act-on", "Which warnings you act on", "The choice this twin is about.", "Dell has its own rule; you decide what you do with a warning", ["rule", "points-3", "points-4"],
             option("act-all", "All of them", "Most dying disks are caught.", "Some healthy ones go with them."),
             option("act-strongest", "Only the strongest", "Fewer needless exchanges.", "More disks die in use.")),
    category("coverage", "Which laptops have it", "A laptop without the program is a laptop without a warning.", "The forgotten ones are often the ones that travel", ["program"],
             option("at-the-factory", "Set up before delivery", "Nobody can forget it.", "Has to be arranged with the order."),
             option("rolled-out", "Sent out by the help desk", "To the laptops it knows.", "Check once a quarter who is missing.")),
    category("forward", "How a warning travels", "From Dell to a person who answers.", "Until somebody answers, nothing is sent", ["mail", "van"],
             option("straight-on", "Straight into a case", "Dell opens it and calls you.", "Fast. Someone still has to pick up."),
             option("held-back", "Held until an administrator has looked", "You see each one first.", "Only as fast as that person.")),
    category("plan", "Service plan", "What the program may do depends on it.", "No warnings with the Basic plan", ["dell"],
             option("basic", "Basic", "Scans, and no warnings ahead of time.", "You hear of a disk when it has failed."),
             option("prosupport", "ProSupport", "Warnings, and a case opened for you.", "The program itself costs nothing extra."),
             option("prosupport-plus", "ProSupport Plus", "Covers accidents too.", "Dearer. For laptops that travel.")),
    category("parts", "What is watched", "Three kinds of part ahead of time, more after the fact.", "No warning ahead of time for memory, fans or cables", ["dell", "points-5"],
             option("ahead", "Disks and batteries", "Hard drives, solid state drives, batteries.", "Before they fail."),
             option("afterwards", "Memory, fans, cables and more", "Reported once they have failed.", "Still faster than waiting for a call.")),
    category("backup-too", "What catches the rest", "Some disks die without a sign.", "No line reaches them", ["points-0"],
             option("nightly-copy", "A copy of the files every night", "Whatever dies, the work is safe.", "The one thing on this page that helps with all 40."),
             option("spare-shelf", "Spare laptops on a shelf", "Back at work in ten minutes.", "Each one is money that lies still.")),
]
