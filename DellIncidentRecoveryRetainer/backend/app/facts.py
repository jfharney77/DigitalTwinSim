"""What the Incident Recovery Retainer twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The contract's published figures.
HOURS_ON_SALE = (60, 120, 240)
TERM_MONTHS = 12
TO_MEETING_H = 2
TO_HELPER_H = 6
TO_ONSITE_H = 24
BLOCK_H = 4
ONSITE_BLOCK_H = 40
PLANNING_MOST_H = 40

#: The example.
BOUGHT = 120
ATTACK_WORK_H = 46
RETURN_WORK_H = 5
ADVICE_H = 40

_SERVICE = ("Dell Incident Recovery Retainer Service, service description",
            "https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf")
_PAGE = ("Dell, Incident Recovery Retainer Service", "https://www.dell.com/en-us/lp/incident-recovery-retainer-service")
_ON_DEMAND = ("TrustedSec, incident response retainer vs. on-demand", "https://trustedsec.com/resources/business-resources/incident-response-retainer-vs-on-demand")

FACTS = [
    from_dell("60, 120 or 240 hours a year. The page names no price.", *_PAGE, "2026-12-30"),
    from_dell("Three targets, each an average: 2 hours from the call to a first meeting, then 6 hours until someone works from afar, or 24 until someone is on the spot.",
              *_SERVICE, "2026-12-30"),
    from_dell("There are no penalties if a target is missed, and no guarantee that attacks will not happen.", *_SERVICE, "2026-12-30"),
    from_dell("It begins with a one-week look at plans, backups and the network. That takes at most 40 hours, which are counted apart from the others and can't be used for anything else.",
              *_SERVICE, "2026-12-30"),
    from_dell("Work from afar is counted in blocks of at least four business hours, work on the spot in blocks of forty. On the spot costs extra.", *_SERVICE, "2026-12-30"),
    from_dell("Hours that no attack has used may go into planning, readiness and closing gaps that the first week found.", *_SERVICE, "2026-12-30"),
    from_dell("The hours can be used for 12 months from the purchase. \"Any unused quantities cannot be credited/refunded\".", *_SERVICE, "2026-12-30"),
    from_dell("The service \"is intended to be used in one continuous service engagement\". Left-over hours are not for a separate one later, unless Dell agrees.",
              *_SERVICE, "2026-12-30"),
    from_other("Without a contract, help comes after \"hours to days\". The company that says so sells such contracts itself.", *_ON_DEMAND, "2026-12-30"),
    worked_out("2 and 6 hours are 8 from the call to the first helper. 46 hours of work are 12 blocks of four, so 48 are counted, and 5 hours are counted as 8."),
    illustrative("The attack, the hours it takes, the months, and the 40 hours of advice."),
]

#: What was built differently from product_specs/DellIncidentRecoveryRetainer.md, and why.
CHANGES = [
    "In the spec a second, separate alarm uses eight hours in month 8. Dell's terms want one continuous engagement, so here the same attack shows up again in month 6 and the same team goes on.",
    "The spec left the company without a contract without a figure. A page of another incident team says hours to days, so the twin says that, and says that this team sells such contracts too.",
    "The question on the tour is about the first eight hours, because the answer has to follow it directly. The spec's question about the 24 hours that are left is told in the last beat.",
    "A case that takes more hours than are left is answered with a charge of its own. Dell's terms say that further work costs extra, and no price was found.",
]
