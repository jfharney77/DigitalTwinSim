"""What there is to choose around Dell's Ansible modules, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("file", "The file", "How the wish is written down.", "It is believed word for word", ["file"],
             option("one-file", "One file for all servers", "Short, and everybody is alike.", "One wrong word reaches everybody."),
             option("file-per-role", "One file for each kind of server", "Databases and web servers get their own.", "A mistake stays within its kind. There are more files to keep in order.")),
    category("servers", "The list of servers", "Who the file is for.", "A server that is not on the list is never looked at", ["fleet"],
             option("written-list", "A list kept by hand", "A text file with names.", "Fine for a few dozen. New servers are easily forgotten."),
             option("ome-list", "Taken from OpenManage Enterprise", "An add-on asks Dell's console for the list.", "It is only as complete as what the console has found.")),
    category("modules", "What is set", "Each kind of setting has a module of its own.", "Most look before they change; not all do", ["looking", "changing"],
             option("bios", "BIOS", "Way of starting, power profile and the like.", "Takes a restart. A full reset of the BIOS reports a change every time and so breaks the rule."),
             option("users", "Accounts", "Says which accounts are present or absent.", "No restart. Passwords must not stand in the file in plain letters."),
             option("network", "Network of the iDRAC", "Addresses, names and the time server.", "A wrong address cuts off the way by which it could be put right."),
             option("firmware", "Firmware", "Brings the server's built-in programs to a wanted version.", "Often needs a restart.")),
    category("trial", "Trying it out", "A run that only reports.", "It tells you how many would change, not whether that is wise", ["looking", "count-different"],
             option("check-first", "A trial before each real run", "A minute's work.", "An unexpectedly large number is the warning."),
             option("straight-in", "Straight to the real run", "Quicker.", "The first sign of a mistake is a server that restarts.")),
    category("moment", "When a change takes hold", "One line in the file.", "Left out, it means now", ["moment", "restarts"],
             option("at-once", "At once", "Done when the run is done.", "The server restarts while people use it."),
             option("next-restart", "At the next restart", "Nobody is disturbed.", "The server stays different until somebody restarts it, and that can take months."),
             option("window", "In a time window", "For instance Sunday at two.", "Somebody should look on Monday whether it worked.")),
    category("way", "The way to the servers", "Whom the program speaks with.", "Each needs its own account", ["computer"],
             option("each-idrac", "Each server's iDRAC", "Straight to the small computer inside each server.", "No other product needed."),
             option("through-ome", "OpenManage Enterprise", "One console that speaks with all of them.", "Worth it where the console is already in use.")),
    category("pace", "How many at a time", "The only brake once a run has started.", "Five unless told otherwise", ["five"],
             option("five-each", "Five", "What Ansible does by itself.", "200 restarts take up to 13 hours."),
             option("one-then-many", "One, then ten, then the rest", "A line in the file sets the size of each batch.", "The first server shows whether the file was right.")),
]
