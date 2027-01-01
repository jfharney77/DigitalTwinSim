"""What the Data Protection Advisor twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The invented firm: machines the backup program knows, machines only in
#: VMware's list, and machines of a branch that is in neither.
TOLD = 360
ONLY_VMWARE = 30
BRANCH = 10
MACHINES = TOLD + ONLY_VMWARE + BRANCH
#: Backups that fail on the first night, and machines that get one after the comparison.
FAILED = 4
GIVEN_ONE = 24

_SHEET = ("Dell Data Protection Advisor data sheet",
          "https://www.delltechnologies.com/asset/en-au/products/data-protection/briefs-summaries/h1767-data-protection-advisor-data-sheet.pdf")
_PAPER = ("Eliminate Risk through Data Protection Monitoring, a 2021 paper on Dell's training site",
          "https://learning.dell.com/content/dam/dell-emc/documents/en-us/2021KS_Steen-Eliminate_Risk_through_Data_Protection_Monitoring.pdf")
_EMPTY = ("Dell support, the report on machines not backed up returns no results",
          "https://www.dell.com/support/kbdoc/en-uk/000019633/backup-vms-not-backed-up-returns-incorrect-data")
_LIST = ("Dell support, articles on Data Protection Advisor", "https://www.dell.com/support/product-details/en-mq/product/data-protection-advisor/resources/articles")
_NEWS = ("StorageReview on Dell Data Protection Advisor",
         "https://www.storagereview.com/news/dell-data-protection-advisor-delivers-visibility-predictability-and-reporting-proactively")

FACTS = [
    from_dell("It collects from PowerProtect Data Manager, Avamar, NetWorker, Data Domain and RecoverPoint, from other makers' programs such as Commvault, NetBackup and "
              "IBM TSM, and from VMware. Its list of ready reports includes \"Virtual Machines Not Protected\".", *_SHEET, "2026-12-30"),
    from_dell("The report Virtual Hosts Not Backed Up \"will list only VMs without any form of backup\".", *_PAPER, "2026-12-30"),
    from_dell("The paper's author also loads the company's own list of equipment, to \"determine assets listed in the CMDB which are not protected\". That report is built by "
              "hand. It doesn't come in the box.", *_PAPER, "2026-12-30"),
    from_dell("Success is shown as a share for each machine. In the paper's example a share under 98% turns orange and under 95% red, and both limits can be changed.",
              *_PAPER, "2026-12-30"),
    from_dell("One report on machines not backed up reads a field that only NetWorker fills in. Pointed at Avamar it finds nothing. Dell: \"The report is functioning as "
              "designed.\"", *_EMPTY, "2026-12-30"),
    from_dell("The newest version in the support list is 19.12 SP3. None of the articles shown there speaks of an end of sale or of support.", *_LIST, "2026-12-30"),
    from_other("It collects the backup programs' settings twice a day unless told otherwise.", *_NEWS, "2026-12-28"),
    from_dell("The data sheet speaks of \"monitoring, alerting and reporting\", and of collecting. Nowhere does it say that the program makes a backup or changes one, and it doesn't say in so many words that it can't.", *_SHEET, "2026-12-31"),
    illustrative("The firm: 400 machines, of which 360 are known to the backup program, 30 only to VMware and 10 to neither. Also the four failures of the first night, the "
                 "24 machines that get a backup, and the two customers."),
    worked_out("356 of 360 jobs is 98.9%. 356 of all 400 machines is 89%. When every job succeeds, the report says 100%, and 360 of 400 machines is 90%."),
]

#: What was built differently from product_specs/DellDataProtectionAdvisor.md, and why.
CHANGES = [
    "The two lists hang side by side with every machine at the same place in both, so a missing backup is seen as a dark square. The map can't draw 360 threads.",
    "The spec calls the inventory report \"Clients not protected\". That name was not found in the paper, so the twin describes the report and does not name it.",
    "The spec asked which reports of this kind come in the box. The data sheet names one, Virtual Machines Not Protected, and says no more about it. For which backup "
    "programs it works is still open, and the twin says that an empty report has to be tested.",
    "No page was found that says the product is withdrawn, and none that promises it to new customers.",
]
