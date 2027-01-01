"""What there is to choose around a certificate that runs out."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("way", "Who renews", "The choice this twin is about.", "The automatic way needs the iDRAC Datacenter license", ["servers", "person"],
             option("automatic", "The server itself", "No work after the setup.", "And nobody who sees the pages any more."),
             option("own-script", "A program of your own", "Goes through all servers once a round.", "Works without the function. Somebody has to write it and look after it."),
             option("by-hand", "Somebody by hand", "1 minute and 48 seconds for each server.", "Fine for twenty servers once a year.")),
    category("life", "How long a certificate lasts", "Inside a company one may choose.", "Only the public web has to follow the 47 days", ["life"],
             option("a-year", "About a year", "One round a year.", "A stolen one is good for a year too."),
             option("short", "47 days", "What the public web will have by 2029.", "Eight rounds a year, which by hand is 240 hours for 1,000 servers.")),
    category("office", "The issuing office", "The computer that signs.", "Every server depends on it", ["office"],
             option("one-office", "One", "Simple.", "If it stops, the clock is running."),
             option("two-offices", "Two that cover for each other", "One may stop for a night or a month.", "Twice the care for a machine that must never be stolen.")),
    category("language", "How the servers ask", "The language between iDRAC and office.", "See the release notes for your iDRAC", ["status", "office"],
             option("scep", "SCEP", "Since iDRAC9 version 4.00.00.00, for example with Microsoft's NDES.", "Well known, and old."),
             option("acme", "ACME", "Named on Dell's page beside the other.", "Look up which iDRAC version has it.")),
    category("watching", "Who looks", "The part that is easily forgotten.", "Not included in the function", ["alarm", "status"],
             option("daily-check", "A check every morning", "Reads the status of all iDRACs and asks the office for a sign of life.", "Somebody has to read the result."),
             option("nobody-looks", "Nobody", "Costs nothing for years.", "This is the step with the closed office.")),
    category("margin", "How early the servers ask", "The days left when a new one is requested.", "Dell's pages don't say when an iDRAC asks", ["closed"],
             option("early", "Weeks before the end", "A long closure does no harm.", "Each certificate is used for a shorter time."),
             option("late", "Days before the end", "Fewer renewals.", "A long weekend with a closed office is enough for trouble.")),
]
