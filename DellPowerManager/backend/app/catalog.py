"""What there is to choose around Power Manager, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("scope", "Whom a limit covers", "One server or many at once.", "Each server has a lowest and a highest limit it can keep", ["rule-one", "servers"],
             option("one-server", "One server", "A limit in watts for a single machine.", "Fine for a test. Twenty of these are hard to keep track of."),
             option("whole-group", "A whole rack or group", "One rule for all of them.", "The figure shown for a group is the sum of its servers' limits.")),
    category("overlap", "When two rules meet", "What to do with the old rule when a new one comes.", "The lowest limit always counts", ["rule-one", "rule-two", "manager"],
             option("replace-rule", "Take the old rule away", "The new limit counts at once.", "The only way to give a server more than it had."),
             option("stack-rules", "Leave both active", "The lower one counts.", "Good for a strict limit at certain hours. A more generous rule does nothing.")),
    category("hours", "When a rule holds", "Always, or on a timetable.", "Outside its hours the limit is gone, so the plan has to survive without it", ["rule-two"],
             option("always-on", "All the time", "The limit the rack was planned with.", "Has to stay on for as long as the extra servers are there."),
             option("timetable", "Certain hours and days", "For nights or weekends.", "Never use this for the limit that keeps the fuse safe.")),
    category("trouble", "Heat and emergencies", "Rules for a bad day.", "The brake is hard on the work that is running", ["manager", "limiters"],
             option("heat-rule", "A rule that watches the temperature", "Limits come on when it gets too hot.", "Servers slow down while the cooling is repaired."),
             option("brake-slow", "Emergency brake, slow down", "Every server drops to a very low level.", "For running on batteries. Work nearly stops."),
             option("brake-off", "Emergency brake, shut down", "The servers are switched off.", "Saves the most, and somebody has to start them again.")),
    category("licenses", "Licenses", "Two are needed, in two places.", "Without the one in the server there is no limit to set", ["manager", "limiters"],
             option("console-advanced", "OpenManage Enterprise Advanced", "For the console and Power Manager.", "Power Manager comes with it."),
             option("idrac-enterprise", "iDRAC Enterprise or Datacenter", "For the controller in each server.", "The limit is one of the features that this license switches on.")),
    category("margin", "How much of the fuse to promise", "The number the whole plan rests on.", "A server can go over its limit for a moment", ["fuse"],
             option("promise-less", "Leave some free", "Promise ten or eleven of the twelve kilowatts.", "Costs a server or two and buys quiet nights."),
             option("promise-all", "Promise every watt", "Twenty servers at 600 W.", "Nothing is left for the moment before a limit takes hold.")),
]
