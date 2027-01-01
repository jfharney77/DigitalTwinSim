"""What the SupportAssist for Business PCs twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One company for one year. Invented: Dell gives no figures for right and wrong warnings.
#: The signs of a dying disk are drawn as points from 0 to 5; each table says how many laptops have that many.
DYING = (8, 2, 2, 8, 9, 11)
HEALTHY = (930, 17, 7, 3, 2, 1)
LAPTOPS = sum(DYING) + sum(HEALTHY)
DEATHS = sum(DYING)
#: A part is sent from this many points on.
USUAL_LINE = 3
STRICT_LINE = 4
COVERED_PERCENT = 80
HOURS_SAVED = 641

_PAGE = ("SupportAssist for Business PCs", "https://www.dell.com/en-ie/lp/dt/supportassist-business-PC")
_USER = ("SupportAssist for Business PCs, User's Guide", "https://dl.dell.com/topicspdf/supportassist-business-pcs_Users-Guide3_en-us.pdf")
_ADMIN = ("SupportAssist for Business PCs, Administrator Guide", "https://dl.dell.com/topicspdf/supportassist-business-pcs_Administrator-Guide2_en-us.pdf")
_PAPER = ("SupportAssist for Business PCs, security white paper",
          "https://www.delltechnologies.com/asset/en-hk/services/support/industry-market/supportassist-for-business-pcs-security-white-paper.pdf")
_TEST = ("Principled Technologies for Dell, ProSupport Plus against a manual approach",
         "https://delltechnologies.com/asset/ja-jp/services/support/industry-market/principled-technologies-comparison-report-of-prosupport-plus-vs-manual-approach.pdf")
_GOOGLE = ("Pinheiro, Weber and Barroso, Failure Trends in a Large Disk Drive Population", "https://www.usenix.org/legacy/events/fast07/tech/full_papers/pinheiro/pinheiro_html/")
_TODAY = "2026-12-30"

FACTS = [
    from_dell("Dell on its own warnings: \"it is an indication of risk, not a guarantee that a failure will occur.\" The program costs nothing extra with a ProSupport plan and is run from "
              "TechDirect, Dell's web page for a company's PCs.", *_PAGE, _TODAY),
    from_dell("\"Predictive analysis failure detection includes hard drives, solid state drives, and batteries.\" After a warning \"a Dell Technical Support agent contacts you to ship the "
              "replacement part\". It comes with the ProSupport plans and not with the Basic one.", *_USER, _TODAY),
    from_dell("Parts that have already failed are reported for more kinds: memory, cables, fans, heat sinks and video cards as well. Warnings can be held back until an administrator has looked "
              "at them.", *_ADMIN, _TODAY),
    from_dell("Once every 24 hours the program sends Dell the model and service tag, the use of processor and memory, free disk space and any alerts.", *_PAPER, _TODAY),
    from_dell("In a test that Dell paid for, a scan runs once a week unless you change it. It works out 641 hours saved in a year for 1,000 devices, from ten laptops and without the "
              "repairs.", *_TEST, _TODAY),
    from_other("Google looked at its own hard drives in 2007: of those that failed, more than a third had shown no sign in any of the drive's own counters except heat.", *_GOOGLE, _TODAY),
    worked_out("954 + 28 + 12 + 6 are 1,000 laptops. Of 34 warnings 28 are right, 82%. Of 40 dying disks 28 are seen, 70%."),
    illustrative("Every count of laptops and disks here is invented: 1,000 laptops, 40 dying disks in a year, how many signs each of them shows, and the scale from 0 to 5 points. Dell publishes no "
                 "figures for right and wrong warnings, and no page was found that lets a customer move its rule. What an administrator can do is hold warnings back."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellSupportAssistBusiness.md, and why.
CHANGES = [
    "Two of the spec's open questions are settled by Dell's guides: warnings before a failure cover hard drives, solid state drives and batteries, and the security paper says what is sent each day.",
    "In the last step the mailbox is opened once a month, where the spec had one that nobody reads in August. One month could not cost half of a year's warnings, and unread warnings could not have "
    "led to the six needless exchanges.",
    "The dying disks without any sign are 8 of 40, because a study of real drives found that such disks are common.",
    "The tour's main beat stands on the step with the stricter line, because that is where its question is answered.",
]
