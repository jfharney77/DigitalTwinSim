"""What the PowerProtect Backup Services twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Days Microsoft holds a mailbox after its licence is withdrawn.
HOLD_DAYS = 30
#: Days the copies can still be fetched, free of charge, after the contract for them ends.
FETCH_DAYS = 30
#: Share of the active licences that Druva lets leavers have for nothing.
FREE_SHARE = 0.10

#: The company in the story.
PEOPLE = 1000
LEAVERS = 100
RETURNERS = 10
#: People to one square on the map.
PER_CELL = 10

_MS = ("Microsoft 365 admin help, Remove a former employee, step 6",
       "https://learn.microsoft.com/en-us/microsoft-365/admin/add-users/remove-former-employee-step-6")
_SHEET = ("Dell PowerProtect Backup Services for Microsoft 365 data sheet",
          "https://www.delltechnologies.com/asset/en-hk/products/data-protection/technical-support/dell-powerprotect-backup-services-for-microsoft-365-data-sheet.pdf")
_PAGE = ("Dell, PowerProtect Backup Services", "https://www.dell.com/en-uk/dt/apex/cyber-data-protection/backup-services.htm")
_TERMS = ("Dell service offering description, PowerProtect Backup Service",
          "https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/powerprotect_backup_service_serviceofferingdescription.pdf")
_PRESERVE = ("Druva help for Dell customers, Auto-preserve behaviour",
             "https://dell-help.druva.com/en/articles/11549916-auto-preserve-behavior-change-when-changing-provisioning-from-google-workspace-to-azure-ad")
_PROFILE = ("Druva help for Dell customers, Configure a profile for Microsoft 365",
            "https://dell-help.druva.com/en/articles/8831806-configure-a-profile-to-protect-microsoft-365-app-data")
_TIP = ("Druva tip sheet, the cost of Microsoft 365 users who have left",
        "https://www.druva.com/content/dam/druvaincprogram/collateral/tip-sheet/tipsheet-microsoft-365-offboarded-user-cost.pdf")

FACTS = [
    from_other("\"When you remove a license, that user's data is held for 30 days.\" After that the content, \"except for documents stored in SharePoint\", is "
               "permanently deleted and can't be recovered.", *_MS, "2026-12-30"),
    from_other("Microsoft can also keep a mailbox for lawyers. That needs a larger licence, and a hold put on the mailbox before it is deleted.", *_MS, "2026-12-30"),
    from_dell("The service copies mail, files and chats from Microsoft's cloud to its own platform on Amazon's. Data of people who have left can be kept without "
              "more Microsoft licences.", *_SHEET, "2026-12-28"),
    from_dell("It also covers Google Workspace, Salesforce, laptops, servers and databases, and it is offered today.", *_PAGE, "2026-12-30"),
    from_dell("After the contract ends the customer has 30 days to fetch the data at no cost, and can pay for 30 more. Then the provider \"will delete such data\".",
              *_TERMS, "2026-12-30"),
    from_other("Druva runs the platform. When someone is disabled in the company's directory, the service marks the person as preserved and keeps the data under the "
               "customer's own rules. A preserved person \"may continue to consume a Druva license\".", *_PRESERVE, "2026-12-30"),
    from_other("By default a copy is made once a day. Preserved people can be deleted by themselves after a set time, from 30 to 7,305 days.", *_PROFILE, "2026-12-30"),
    from_other("Druva's own offer: preserved people cost nothing up to 10% of the active licences. Whether Dell's contracts say the same was not found.", *_TIP, "2026-12-30"),
    worked_out("900 people stay and 100 leave, 1,000 in all. 10% of 900 active licences is 90 people, so 10 of the 100 leavers would count as paid for. When 10 come "
               "back, 90 are left and 91 are free."),
    illustrative("The company of 1,000, the 100 who leave together, the 10 who come back, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerProtectBackupServices.md, and why.
CHANGES = [
    "The spec had the end of the contract from memory. Dell's service description settles it: 30 days to fetch the copies for free, 30 more for a price, then they are "
    "deleted. The last step now waits those 30 days.",
    "The spec asked how often a mailbox is copied. The help pages for Dell customers say once a day by default, so the prose says that a day's mail can be missing.",
    "Microsoft has a way of its own to keep a mailbox, a hold with a larger licence. The spec doesn't mention it; it is in the options, because an honest buyer should compare.",
    "Druva's offer of free leavers up to 10% was not found in any contract of Dell's. The twin calls it Druva's offer.",
    "Dell's data sheet and product page, Dell's service description and Druva's pages were served as stored copies, some without a date.",
]
