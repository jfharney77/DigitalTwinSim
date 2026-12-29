"""What there is to choose around PowerPath, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("paths", "How many paths", "Each path is one way from a card to a storage port.", "With two paths, benching one leaves no good spare", ["card-1", "card-2", "switch-1", "switch-2"],
             option("two-paths", "Two paths", "The fewest that survive a cut.", "If one is benched, the server hangs on a single good cable."),
             option("four-paths", "Four paths", "The usual picture, and the one drawn here.", "One can sit on the bench and three still carry the load, a third more each."),
             option("eight-paths", "Eight paths", "For the busiest servers.", "More cables, and more that can go bad without anyone noticing.")),
    category("flaky-check", "What to do with a path that half fails", "The choice this twin is about.", "Any limit lets the faults just above it through", ["powerpath", "limit", "bench"],
             option("check-1000", "Bench it under 1,000 requests per failure", "The figure on Dell's sample screen.", "Whether it is the figure PowerPath ships with was not found. Read it off your own screen."),
             option("check-off", "No check", "The path stays in use until it dies.", "Failures are tried again for as long as nobody looks.")),
    category("ageing", "How long on the bench", "When the ageing period is over, the path is used again.", "0 means that only a person can bring it back", ["bench"],
             option("one-day", "One day", "The default, by Dell's paper.", "A cable that nobody has replaced causes trouble again once a day."),
             option("by-hand", "Until someone resets it", "Set the period to 0.", "Nothing comes back by mistake. A repaired path also stays idle until somebody remembers.")),
    category("reports", "Who hears about it", "A benched path is only half of the job. Somebody has to change the cable.", "Reports to the array need a PowerMax with new enough software", ["array", "port-3"],
             option("array-report", "PowerPath tells the PowerMax", "One port with complaints from many servers is the culprit.", "Needs microcode 5978.444.444 or newer."),
             option("host-only", "Only the server knows", "The mark is on the server's own list of paths.", "Look at it, or the bench fills up in silence.")),
    category("system", "Where it runs", "PowerPath goes on the server and not on the storage.", "Every server needs it. Prices are by quote", ["server"],
             option("linux-windows", "Linux, Windows or Solaris", "PowerPath.", "Sits under the programs, which need no change."),
             option("virtual-hosts", "VMware ESXi or Hyper-V", "PowerPath/VE.", "One installation serves every virtual machine on the server.")),
    category("alternative", "Doing without it", "Every operating system brings multipathing of its own.", "This page did not test them against each other", ["powerpath"],
             option("with-powerpath", "PowerPath", "One behaviour on every system, and reports to the array.", "Has a price. Ask for it before comparing."),
             option("built-in", "The system's own multipathing", "No extra price.", "Linux has a check for paths that fail now and then as well. Find out if yours is switched on.")),
]
