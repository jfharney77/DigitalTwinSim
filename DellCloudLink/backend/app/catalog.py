"""What there is to choose around a keeper of keys, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("networks", "Which networks are approved", "The choice this twin is about.", "Every address outside the list waits for a person", ["fence", "moved", "check"],
             option("narrow", "Only the ranges in use", "The list is short and exact.", "Each move has to be announced first."),
             option("wide", "Everything the company owns", "Nobody ever waits.", "A stolen copy finds an open door more easily.")),
    category("locations", "Approved places", "A second question besides the address.", "No check at all if the group has none", ["check"],
             option("no-place", "None", "The address alone decides.", "Simple."),
             option("one-vcenter", "One VMware or cloud account", "The machine must run where it belongs.", "Checked again from time to time while it runs.")),
    category("copies", "Copies of a machine", "What happens when a second one with the same past calls.", "By default a copy waits", ["waiting", "machines"],
             option("copies-wait", "Leave them waiting", "Dell's default.", "A person sees every copy."),
             option("copies-start", "Let them start", "For firms that make machines by copying.", "Then a thief's copy inside the fence starts too.")),
    category("placement", "Where CloudLink itself lies", "The keeper must not be locked in with the keys.", "One outside, on disks that are not encrypted", ["center", "spare", "storage"],
             option("own-disks", "On disks of its own", "Starts without anyone's key.", "One small machine more."),
             option("two-sites", "Two, in two places", "Each can answer for the other.", "The one to choose."),
             option("on-its-storage", "On the storage it unlocks", "Saves a machine.", "After a power cut nothing starts.")),
    category("disks", "What is encrypted", "The disk a machine starts from, or only those with data.", "The check before the start needs an encrypted system disk", ["machines", "storage"],
             option("boot-and-data", "Both", "The machine can't even begin without a key.", "Needs the Enterprise or Azure edition for the check at the start."),
             option("data-only", "Data only", "The machine starts, its data stay shut.", "Easier to repair from a distance.")),
    category("watch", "Who looks at the bench", "Somebody has to say yes.", "Until then the machine does not work", ["person", "waiting"],
             option("by-day", "In working hours", "No extra cost.", "A machine that moves on Friday night waits until Monday."),
             option("round-the-clock", "Day and night", "An answer in minutes.", "Needs people who can tell a colleague's machine from a stranger's.")),
]
