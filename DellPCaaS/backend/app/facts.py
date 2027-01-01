"""What the APEX PC as a Service twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The fleet drawn here (illustrative), and how long a laptop can work in all, in months.
LAPTOPS = 100
LIFE = 72
#: How long a bought laptop is kept, and how long a rented one stays (months).
KEPT_WHEN_BOUGHT = 54
CONTRACT = 36
#: Twenty people leave after two years; ten laptops are forgotten for a year (illustrative).
LEAVERS, LEAVE_AT = 20, 24
FORGOTTEN, FORGOTTEN_MONTHS = 10, 12
#: Share of returned systems made ready and used again, in percent: Dell's claim for February 2024 to January 2025.
USED_AGAIN = 96
#: Dollars a month for one laptop with its accessories, rounded from the study's model company.
RENT = 50

_PAGE = ("Dell APEX PC as a Service", "https://www.dell.com/en-us/lp/pcaas")
_BROCHURE = ("Dell APEX PC as a Service brochure",
             "https://www.delltechnologies.com/asset/no-no/solutions/business-solutions/briefs-summaries/PC_as_a_Service_Brochure.pdf")
_STUDY = ("Forrester, The Total Economic Impact of Dell APEX PC as a Service, May 2025", "https://tei.forrester.com/go/dell/ApexPCaaS")
_TERMS = ("Dell, service description for APEX PC as a Service (Indonesia)",
          "https://i.dell.com/sites/csdocuments/Legal_Docs/en/id/dell-apex-pc-as-a-service-pcaas-sd-id.pdf")
_LEASE = ("Dell Financial Services, lease terms", "https://i.dell.com/images/us/segments/bsd/ena/lease%20terms.pdf")

FACTS = [
    from_dell("One price for each month covers the PC, accessories, setting up, help and taking back. \"At the end of the contract, the customer may renew the contract or return the "
              "equipment to DFS\", Dell's finance arm.", *_PAGE, "2026-12-30"),
    from_dell("\"96% of all systems returned to Dell Financial Services gained a second life by being refurbished and reused\", February 2024 to January 2025. Systems here means PCs, "
              "workstations, servers and storage together. Contracts run for 1 to 5 years.", *_BROCHURE, "2026-12-30"),
    from_dell("Giving back some machines early is called Flex-Down. It is possible after the middle of the contract, for a share that is fixed when it is signed, and not in every "
              "country.", *_TERMS, "2026-12-30"),
    from_dell("In Dell's lease terms a contract whose machines are not sent back goes on \"on a continuing month-to-month basis\", at the same rent, until they are delivered. The "
              "return has to be announced 90 days ahead.", *_LEASE, "2026-12-30"),
    from_other("A study paid for by Dell and Verizon models a company that rents 4,000 devices with 8,000 accessories for 36 months at about 2.42 million dollars a year. Its rented devices "
               "are 18 months newer on average than owned ones.", *_STUDY, "2026-12-30"),
    worked_out("100 laptops x 72 months is 7,200. Bought and kept for 54 months they work 5,400. Rented they work 36 months each here and then 96% of the other 36 at a second desk: "
               "3,600 + 3,456. 2,420,000 / 4,000 / 12 is about 50 dollars a month for each laptop with two accessories."),
    illustrative("100 laptops, six years in which a laptop can work, 54 months for a bought one, the 20 people who leave, and the ten forgotten laptops."),
    illustrative("That a second owner keeps the laptop until it is six years old. Nobody publishes how long they do, and the result hangs on it."),
]

#: What was built differently from product_specs/DellPCaaS.md, and why.
CHANGES = [
    "The spec did not find on what terms machines can go back early. Dell's service description says: after the middle of the contract, for a share agreed at signing, and not in every "
    "country. Month 24 of 36 is allowed, and the step says that the 20 had to be agreed beforehand.",
    "That the rent goes on until the machine has arrived is no longer a guess. It stands in Dell's lease terms, read for the United States and not in a contract for this very service.",
    "Dell's 96% covers all returned systems, servers and storage among them, and not only laptops. The facts say so.",
    "The study says that rented devices are 18 months newer on average, and not that new ones come 18 months sooner. The 50 dollars include two accessories for each laptop.",
]
