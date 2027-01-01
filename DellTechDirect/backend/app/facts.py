"""What the TechDirect twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's two times, in minutes for one fault.
FORM_MIN = 3
CALL_MIN = 27

#: The example month.
FAULTS = 100
FAMILIAR = 80
NOT_COVERED = 5
#: Of the faults the help desk has not seen before it guesses half right, and a call's questions catch seven of ten wrong guesses.
ODD_GUESSED_RIGHT = 0.5
CAUGHT_BY_QUESTIONS = 0.7
#: What the bad rule of step five gets right.
RULE_RIGHT = 60

_SELF = ("Dell TechDirect, self-dispatch and APIs",
         "https://www.dell.com/support/contents/article/product-support/self-support-knowledgebase/technologies-and-tools/techdirect/self-dispatch-and-apis")
_TD = ("Dell TechDirect", "https://www.dell.com/en-gb/lp/dt/tech-direct")
_FTD = ("Dell Fast-Track Dispatch terms", "https://i.dell.com/sites/doccontent/shared-content/services/en/Documents/fast-track-dispatch.pdf")
_BASIC = ("Dell Basic Hardware Service description", "https://i.dell.com/sites/csdocuments/legal_docs/en/us/basic-hardware-service-commercial-sd-en.pdf")

FACTS = [
    from_dell("\"It can take up to 3 minutes to create a self-dispatch request in TechDirect versus an average 27 minutes when you call Technical Support.\" The page does not say whether waiting in the queue is "
              "part of the 27.", *_SELF, "2026-12-30"),
    from_dell("Free training has to be passed before the first order. A program can order as well, through one of three interfaces: warranty, support and parts.", *_SELF, "2026-12-30"),
    from_dell("Most laptops, desktops and servers in warranty are covered. Most storage and all data protection products are not.", *_SELF, "2026-12-30"),
    from_dell("Firms that do the repair themselves can be paid for the work, for a fee of $1,500 a year.", *_SELF, "2026-12-30"),
    from_dell("On a call Dell goes \"through a series of troubleshooting steps to help diagnose the issue\" before it sends a part.", *_BASIC, "2026-12-30"),
    from_dell("The terms of Fast-Track Dispatch, a Dell programme of the same kind, measure firms by repeat orders and by parts that turn out to have been fine. Dell may ask for a new test or end the contract. Parts "
              "ordered online come on the next business day at the earliest. That these terms hold for TechDirect as well was not found.", *_FTD, "2026-12-30"),
    from_dell("One customer says that TechDirect \"cut the time in half\" for repairs. It is one voice and not a measurement.", *_TD, "2026-12-30"),
    worked_out("100 calls of 27 minutes are 45 hours. 100 forms of 3 minutes are 5. With 80 forms and 20 calls it is 13."),
    illustrative("100 faults a month, 80 of them seen before. Of the other 20 the help desk guesses half right, and a call's questions catch seven of ten wrong guesses. Dell gives no figure for how often either way "
                 "sends the wrong part. The step in which a program orders by itself is made up as well, and so are the two buyers."),
]

#: What was built differently from product_specs/DellTechDirect.md, and why.
CHANGES = [
    "The signature beat is the step in which the help desk sorts its faults, and not the one in which everything goes by form, because the question before it asks which faults to order by form.",
    "The spec gives 90 and 97 right parts as two loose numbers. The twin gets both from one rule: 80 faults are familiar and always right, and of the 20 odd ones half are guessed right and a call catches "
    "seven of ten wrong guesses.",
    "The spec asked what happens to a firm that orders wrongly too often. The terms of Fast-Track Dispatch answer that for a programme of the same kind. They do not name TechDirect, and the page says so.",
    "No picture is shown, as this batch has none.",
]
