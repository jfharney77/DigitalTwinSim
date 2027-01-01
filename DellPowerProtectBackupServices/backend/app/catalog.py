"""What there is to choose around the backup of a rented mailbox, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("leavers", "A leaver's mail", "The choice this twin is about.", "Microsoft holds it for 30 days without a licence", ["mailboxes", "sand-glass", "licences"],
             option("let-go", "Let it go", "Nothing to pay.", "Right if nobody will ever ask for it. After day 30 it can't be brought back."),
             option("keep-licence", "Go on paying Microsoft", "The mailbox stays as it is.", "One licence for each person who isn't there any more, for as long as the mail is wanted."),
             option("microsoft-hold", "A hold at Microsoft", "The mailbox is kept for lawyers.",
                    "Needs a larger licence, and the hold has to be set before the mailbox is deleted. The mail then lies with Microsoft only."),
             option("preserved-copy", "Keep the copy", "The backup keeps it after Microsoft deletes it.",
                    "A person kept this way may still count against the backup licences. Druva's own offer is free up to 10% of the active ones; ask Dell for the contract's figure.")),
    category("what", "What is copied", "The service covers more than mail.", "Each kind is chosen in the contract", ["copies"],
             option("microsoft-365", "Microsoft 365", "Mail, files, chats and the list of users.", "The case shown here. Documents in SharePoint sites aren't deleted with the person."),
             option("other-services", "Google Workspace or Salesforce", "Other rented programs.", "They have rules of their own for deleting, so the 30 days here don't apply."),
             option("machines", "Laptops and servers", "Computers that the company owns.", "These can fail by themselves, which is the older reason for a backup.")),
    category("how-long", "Keeping rule", "How long the copy stays after somebody has left.", "30 to 7,305 days, or until somebody deletes it", ["keeping-rule"],
             option("one-year", "One year", "Enough for most questions after a handover.", "A dispute in the second year finds nothing."),
             option("ten-years", "Ten years", "For firms whose contracts run that long.", "It is only worth as much as the renewal of the service each time."),
             option("legal-hold", "Until lawyers release it", "People under legal hold are left out of automatic deletion.", "Somebody has to set it, and somebody has to remember it.")),
    category("how-often", "How often a copy is made", "Mail that comes and goes between two copies is missed.", "Once a day unless it is set otherwise", ["copies", "mailboxes"],
             option("daily", "Once a day", "The default.", "Up to a day of mail can be missing."),
             option("on-demand", "One more on the last day", "Started by hand before a licence is withdrawn.", "Costs a minute and has to be on somebody's list for leavers.")),
    category("subscription", "The contract", "What keeps all copies alive.", "30 days to fetch the data after it ends", ["contract"],
             option("renew", "Renew it", "The copies stay.", "The price goes on for as long as the oldest letter is wanted."),
             option("fetch-and-leave", "Fetch the copies, then leave", "Free for 30 days, for a price for 30 more.", "Somebody has to have room for them and a program that can read them."),
             option("let-lapse", "Let it lapse", "Nothing more to pay.", "The copies are deleted, whatever the keeping rule says.")),
    category("region", "Which cloud holds the copy", "The copy is worth more when it isn't in the same hands.", "The service runs on Amazon's cloud", ["backup-cloud", "microsoft"],
             option("second-cloud", "This service, in Amazon's cloud", "Other machines, another firm, other rules.", "Whoever breaks into the Microsoft account doesn't have the copies as well."),
             option("own-building", "A copy in the company's own building", "Made with other software.", "No contract can end it, and somebody has to run the machines.")),
]
