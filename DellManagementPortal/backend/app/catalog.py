"""What there is to decide around the portal's passwords, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("password", "BIOS password", "What guards the settings below Windows.", "The rule reaches only PCs that have none yet", ["fleet", "leak"],
             option("own", "One for each PC", "A leak opens one PC.", "Nobody can know them by heart, so the list has to work."),
             option("shared", "One for all", "Easy to remember.", "A leak opens every PC that has it."),
             option("no-password", "None", "Nothing to lose.", "Anyone at the keyboard can change what the PC starts from.")),
    category("old", "PCs that already have one", "The dangerous ones, and the rule passes them by.", "The old password must be known to be removed", ["fleet", "agent"],
             option("by-script", "Remove it with a script", "Quick where all of them share it.", "The script holds the old password while it runs."),
             option("by-hand", "Remove it at each PC", "Works even where nothing else does.", "Minutes for each PC, and somebody has to find them.")),
    category("rights", "Who may open the list", "Set in Microsoft's Intune.", "The portal itself needs Intune administrator rights", ["administrator", "list"],
             option("single-pc", "One PC at a time", "A right of its own, called Read Bios Password.", "For the help desk, through Microsoft's interface."),
             option("whole-list", "The whole list", "A full Intune administrator.", "Such an account is worth as much as the thousand passwords together.")),
    category("copy-choice", "A copy elsewhere", "Microsoft advises one.", "Every used password changes, so a copy grows old", ["copy", "subscription"],
             option("sealed-copy", "A sealed copy, renewed each month", "Outlives the subscription.", "One more secret to guard."),
             option("no-copy", "No copy", "Nothing extra to guard.", "Everything depends on the subscription.")),
    category("leaving", "PCs that leave", "Sold, returned or given away.", "Taking a PC off the management doesn't clear it", ["sold"],
             option("clear-first", "Clear the password, then remove the PC", "The buyer gets a PC that is really theirs.", "The PC has to be online once more and restart."),
             option("remove-only", "Only remove it", "Quicker.", "The password goes along, and one day the buyer calls.")),
    category("manager", "What manages the PCs", "The portal goes with one service.", "Dell PCs for business, managed by Intune", ["subscription", "list", "support"],
             option("intune", "Microsoft Intune", "What the portal is made for.", "Paid for by subscription."),
             option("other-manager", "Something else", "The portal has nothing to show.", "BIOS passwords then need a tool of that maker's.")),
]
