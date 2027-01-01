"""What there is to choose around SafeData with Absolute, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("waking", "How the part gets woken", "The choice this twin is about.", "Without a first contact with the server, nothing comes back", ["seed", "program"],
             option("by-hand", "Install it and go online before storage", "Every laptop is started once.", "A few minutes for each. It works for laptops that wait on a shelf."),
             option("at-factory", "Dell installs the program at the factory", "Ordered with the laptop.", "Saves the work. Ask Dell whether the first contact is made there or only when the laptop is started."),
             option("first-user", "When the user first signs in", "The company's software setup does it.", "Free, and it leaves every boxed laptop unprotected until then.")),
    category("setting", "The BIOS entry", "Three settings, delivered enabled.", "The third can't be undone", ["bios-setting"],
             option("enabled", "Enabled", "The part may be woken.", "This is only permission. It protects nothing by itself."),
             option("disabled", "Disabled", "The part may not be woken.", "Can be enabled again."),
             option("disabled-for-good", "Permanently disabled", "For companies that never want it.", "Nobody can ever switch it back on, the company included.")),
    category("plan", "The plan", "Dell sells three, each with what the one before has.", "Locking and deleting need Control or Resilience", ["console", "server"],
             option("visibility", "Absolute Visibility", "Shows where the laptops are.", "A stolen laptop can be seen and not stopped."),
             option("control", "Absolute Control", "Adds locking and deleting from afar.", "What most owners have in mind when they hear \"stolen laptop\"."),
             option("resilience", "Absolute Resilience", "Adds putting other programs back.", "For companies whose virus protection keeps disappearing.")),
    category("reaction", "When a laptop is stolen", "What the owner does from the web page.", "An order reaches a laptop only when it is online", ["console", "program"],
             option("lock", "Lock it", "The screen shows a message, and the laptop can't be used.", "Can be undone if the laptop turns up."),
             option("delete", "Delete the files", "The company's data is removed.", "Can't be undone. Keep the record of it for the auditor."),
             option("locate", "Only watch where it is", "Useful for the police.", "The data stays on the disk in the meantime. Disk encryption matters here.")),
    category("others", "Other programs to put back", "With the Resilience plan.", "Each has to be chosen beforehand", ["other-programs"],
             option("dell-tools", "Dell Trusted Device and Dell Encryption", "Dell's own safety programs.", "They get repaired or installed again if they go missing."),
             option("third-party", "CrowdStrike, Netskope, Zscaler and others", "From other makers.", "You still need a license from each maker.")),
    category("leaving", "When a laptop leaves the company", "Sold, returned or given away.", "Has to be done in the console, not at the laptop", ["console", "fleet"],
             option("release", "Release it first", "\"Unenroll Device\" in the console.", "Then the next owner is left alone."),
             option("forget", "Wipe it and hand it over", "What people do out of habit.", "The program comes back and reports to the old owner.")),
]
