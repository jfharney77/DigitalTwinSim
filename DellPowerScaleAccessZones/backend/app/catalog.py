"""What there is to decide when several groups of people share one cluster."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("layout", "How the cluster is divided", "The choice this twin is about.", "Up to 50 zones, or 500 for NFS only from OneFS 9.16", ["first-door", "second-door", "zone-wall"],
             option("single-zone", "One zone for everybody", "Simple, and right for one firm with one list.", "With two lists the numbers must be checked against each other first."),
             option("zone-each", "A zone for each firm", "The lists never meet.", "No number has to be changed."),
             option("zones-one-list", "Two zones with the same list", "For two departments of one firm.", "The same number is the same person on both sides, so an overlap does no harm.")),
    category("lists", "Where people are looked up", "Each zone asks its own directory.", "At most one of each kind for a zone, and one Active Directory domain", ["first-door", "second-door"],
             option("unix-list", "A UNIX list, such as LDAP", "Gives every person a number.", "The number is written on the disk, and two lists may use the same one."),
             option("windows-list", "Active Directory", "Gives every person a Windows identity.", "No two people share one. If the directory also holds UNIX numbers, those are written.")),
    category("identity", "What the disk writes down", "One setting for the owner of a file.", "Decide it before the files are written", ["on-the-disk"],
             option("native", "As delivered", "The number if there is a real one, otherwise the Windows identity.", "Dell calls it native."),
             option("sid", "Always the Windows identity", "Dell's advice where zones overlap and ask different directories.", "People without one still need care.")),
    category("sharing", "A folder that both sides want", "The wall has a price.", "Overlap only where data must be shared", ["shared-folder"],
             option("no-sharing", "None", "Each side has its own.", "The cleanest."),
             option("overlap", "One folder in both zones", "Kept once.", "The two lists meet in it. Safe only with the same list on both sides or with Windows identities on the disk."),
             option("two-copies", "A copy for each side", "Kept twice.", "Somebody has to keep the copies alike.")),
    category("admin", "Who runs the cluster", "One zone can see all the others.", "Keep files out of the System zone", ["system-zone"],
             option("system-only", "System for administration only", "Dell's advice.", "Shares and exports go into other zones."),
             option("system-files", "Files in System as well", "Often found on older clusters.", "Moving them later is work.")),
    category("addresses", "How each side comes in", "Addresses belong to a zone.", "The address somebody uses decides which list is asked", ["first-door", "second-door", "first-firm", "second-firm"],
             option("own-names", "A name and addresses for each firm", "Nobody has to know about the other.", "The usual way."),
             option("own-networks", "Separate networks as well", "For firms that may not see each other at all.", "More to set up and to look after.")),
]
