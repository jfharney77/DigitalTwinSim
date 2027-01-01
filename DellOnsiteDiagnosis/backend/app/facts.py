"""What the Onsite Diagnosis twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: A year in the story, all illustrative.
FAULTS = 10
NEED_A_PART = 7
#: Hours of one's own people for each fault.
HOURS = {"expert": 2.0, "assistant": 4.0}
HOURS_SERVICE = 0.25
#: By telephone: faults for which the first part was the wrong one, and faults that
#: stay open, first among those that need no part and then among those that do.
WRONG_PART = {"expert": 1, "assistant": 3}
STAYS_OPEN = {"expert": (0, 0), "assistant": (1, 1)}
#: How often Dell says no to the branch that calls for everything.
REFUSED = 4

_READ = "2026-12-30"
_SD = ("Dell, Onsite Diagnosis, service description, version 3.1, November 2021",
       "https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-global-onsite-diagnostic-service-EN.pdf")
_SHEET = ("Dell OnSite Diagnosis data sheet, January 2025",
          "https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/onsite_diagnosis_data_sheet.pdf")
_PAGE = ("Dell, Specialty Support Services for Infrastructure, Ireland", "https://www.dell.com/en-ie/lp/dt/specialty-support-services-for-infrastructure")

FACTS = [
    from_dell("Dell still offers it: \"Skip phone-based troubleshooting and have a Dell-certified technician dispatched directly to your site.\" The page names no price.", *_PAGE, _READ),
    from_dell("It is meant for customers who lack the time, the knowledge or the staff to look for a hardware fault themselves, and for places far away or without a network. The technician works with Dell's people at the other end of a line. "
              "Read in a copy from 2026-11-12.", *_SHEET, _READ),
    from_dell("If the first visit shows that a part is needed, the technician orders it, and there is a second visit: \"An onsite technician will return to the Customer's site to replace the dispatched part\". This and the next four facts "
              "were read in a copy from 2026-11-20.", *_SD, _READ),
    from_dell("It is sold as an addition to a ProSupport contract. Without an active contract for repairs on the spot the parts aren't free.", *_SD, _READ),
    from_dell("The first visit comes within four hours on the same business day or on the next business day, depending on what was bought, and during business hours.", *_SD, _READ),
    from_dell("\"Dell reserves the right to refuse service if Dell reasonably believes that the Customer is overusing\" it.", *_SD, _READ),
    from_dell("The place has to lie within 100 miles by road of a Dell service location, or 160 km. In Europe, the Middle East and Africa it is 150 km.", *_SD, _READ),
    worked_out("Ten faults at 2 hours are 20 hours for somebody who knows the server, and 40 at 4 hours for somebody who doesn't. A quarter of an hour to ring up and open the door is 2.5 hours in the year. All seven faults that need a part then take two visits."),
    illustrative("Ten faults a year, seven of which need a part. The hours on the telephone. That an expert orders the wrong part once and a shop assistant three times, and that two of the assistant's faults stay open."),
    illustrative("That a branch which calls for every trifle is refused four times, and that those four needed a part. Dell doesn't publish where its patience ends."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellOnsiteDiagnosis.md, and why.
CHANGES = [
    "The shop assistant on the telephone does a little better than in the spec, 5, 3 and 2 in place of 2, 6 and 2. Otherwise nearly every part ordered by telephone would have been wrong. Both are invented figures.",
    "The tour's question is about what the branch gains and not about why the technician comes twice, because its answer has to be the signature step, and the second visit has been seen before that.",
    "The spec asks whether the technician brings common parts along. The service description knows only the order after the first visit and the second visit, so the twin shows that.",
    "The contract text found is from 2021. Dell's current page still offers the service and gives no newer text.",
    "The price of the service was not found. How much a server's own fault report shortens all this is left to the twin about ProSupport for Infrastructure.",
]
