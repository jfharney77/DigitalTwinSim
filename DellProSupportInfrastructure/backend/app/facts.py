"""What the ProSupport for Infrastructure twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The night on the map, in minutes: ten in the evening to ten in the morning.
NIGHT_MIN = 720
START_CLOCK = 22 * 60
#: The one number from the contract.
FOUR_HOURS_MIN = 240
#: The rest is invented.
NOTICE_MIN = 60
CALL_MIN = 150
SHORT_CALL_MIN = 60
EARLY_VAN_MIN = 30
FIT_MIN = 60
PART_LATE_MIN = 240
#: How far away a site may be, from the contract.
LIMIT_KM, LIMIT_EMEA_KM = 160, 150

_PRO = ("Dell, ProSupport for Infrastructure, contract text, version 17, July 2026",
        "https://i.dell.com/sites/csdocuments/legal_docs/en/us/dell-prosupport-for-infrastructure-sd-en.pdf")
_PLUS = ("Dell, ProSupport Plus for Infrastructure, contract text, version 16.5, July 2026",
         "https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-plus-for-infrastructure-sd-en.pdf")
_EXTRA = ("Dell, Specialty Support Services", "https://www.dell.com/en-sg/lp/dt/specialty-support-services-for-infrastructure")

FACTS = [
    from_dell("\"A technician typically arrives on-site within 4 hours after completion of troubleshooting and isolating the issue.\" Day and night, holidays included.", *_PRO, "2026-12-30"),
    from_dell("Next business day is the other choice: \"Following troubleshooting and diagnosis, a technician will typically be dispatched to arrive on-site the next business day.\"", *_PRO, "2026-12-30"),
    from_dell("Four hours are sold only within 160 km by road of a Dell service location in the same country. For Europe, the Middle East and Africa the text says 150 km.", *_PRO, "2026-12-30"),
    from_dell("Depots for the four hours stock the parts that Dell counts as essential. Others may be shipped overnight, and whole machines may not be in stock for the same day.", *_PRO, "2026-12-30"),
    from_dell("A machine can open its own case if Dell's secure connect gateway is set up.", *_PRO, "2026-12-30"),
    from_dell("ProSupport Plus, for the most serious failures: \"dispatch of senior field engineer in parallel with phone-based troubleshooting\". Dell decides when it is needed, and the gateway has to be running.", *_PLUS, "2026-12-30"),
    from_dell("ProSupport Plus also names a repair within 6 hours of sending, within 80 km of certain Dell locations.", *_PLUS, "2026-12-30"),
    from_dell("An extra called Onsite Diagnosis Service lets a customer \"skip phone-based troubleshooting\". Its small print adds that this depends on the contract and the place.", *_EXTRA, "2026-12-30"),
    worked_out("60 minutes to notice, 150 to talk, 240 for the van and 60 to fit the part make 510 minutes: eight and a half hours on a contract for four. With no wait before the call and a talk of 60 minutes it is 360."),
    from_dell("The gateway is \"free software\", and with a support contract it can be set up at no cost. What it has collected about a machine can \"reduce time to resolution when Dell Support gets involved\". Dell gives no figure for that.",
              "Dell, secure connect gateway, questions and answers", "https://www.delltechnologies.com/asset/en-au/services/support/briefs-summaries/secure-connect-gateway-customer-faq.pdf", "2026-12-31"),
    illustrative("That next business day costs least and Plus most is assumed from what each of them promises. Dell's contract texts name no prices."),
    illustrative("How long people take to notice, to talk and to fit the part, when Dell sends the early van, and how late the part is in the last step."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellProSupportInfrastructure.md, and why.
CHANGES = [
    "The spec says that the four hours need Dell's gateway. In the contract that condition belongs to replacing solid-state drives before they fail. For ProSupport Plus the gateway is a condition, and the twin says it only there.",
    "The limit of 160 km isn't only for places outside the US. The text gives it for everyone and 150 km for Europe, the Middle East and Africa.",
    "The signature beat is on the first step of the act, where the four hours are seen to start late, and not on the second. The second shows what to do about it.",
    "No average length for a support call was found, so all times except the four hours are examples. Prices were not found either.",
]
