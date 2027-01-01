"""What there is to choose around the lock, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("lock-state", "The lock", "On or off, for each server.", "Goes on and off without a restart", ["lock", "servers"],
             option("lock-on", "On", "Nobody changes anything.", "Every useful change begins with taking it off."),
             option("lock-off", "Off", "Everything can be changed.", "By everybody who has the password, and by every script.")),
    category("licence", "Licence", "What iDRAC has to be paid for.", "The lock needs Enterprise or Datacenter", ["lock"],
             option("enterprise", "Enterprise", "Enough for the lock.", "Many servers in a hall have it anyway."),
             option("datacenter", "Datacenter", "Includes the lock too.", "Bought for other reasons, such as more detailed readings."),
             option("basic-licence", "Basic or Express", "No lock.", "Only care and passwords protect here.")),
    category("switching", "How it is switched", "One server or all of them.", "The account needs the rights to control and configure", ["admin", "lock"],
             option("web-page", "On iDRAC's web page", "One server at a time.", "Fine for five servers, tiresome for fifty."),
             option("command-line", "By a command or a script", "All servers at once.", "Whoever holds this script holds all the keys.")),
    category("window", "Evening of maintenance", "When changes are made.", "Dell suggests lock off at the start and on at the end", ["admin", "update", "open-locks"],
             option("planned-window", "Planned, once a quarter", "One round of unlocking each time.", "An urgent update doesn't wait for the quarter to end."),
             option("urgent-window", "At once, for a security hole", "Lock off, update, lock on, today.", "Needs somebody with the password and a list of the servers.")),
    category("count", "Counting afterward", "Whether every lock is on again.", "A forgotten one gives no error", ["open-locks", "servers"],
             option("list-of-locks", "A list of open locks", "Made after every evening.", "Two minutes that make the lock worth having."),
             option("alert-in-log", "An alert from the log", "For changes at an odd hour.", "Has to be set up in iDRAC first.")),
    category("in-the-system", "Tools inside the operating system", "They don't go through iDRAC.", "Not covered by the lock", ["past"],
             option("nic-with-lock", "A network card that keeps the lock itself", "Refuses changes from inside too.", "Only some cards can do it."),
             option("limit-tools", "Few people with full rights on the server", "The other half of the protection.", "The lock doesn't replace it.")),
]
