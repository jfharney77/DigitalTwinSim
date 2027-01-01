"""What the Accidental Damage Service twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The contract's rule and the lengths it is offered in.
COVERED_PER_YEAR = 1
YEARS_ON_SALE = (3, 4, 5)

#: The example: one laptop, five years, three mishaps.
YEARS = 5
COFFEE_YEAR = 1
STAIRS_YEAR = 1
CAR_DOOR_YEAR = 4

#: The fleet on the use-case page.
FLEET = 1000
DAMAGED_IN_3_YEARS = 0.106

_CONTRACT = ("Dell Accidental Damage Service, contract for business customers",
             "https://i.dell.com/sites/csdocuments/Legal_Docs/en/ed/clp-accidental-damage-service-commercial-EN.pdf")
_SHEET = ("Dell Accidental Damage data sheet, Europe",
          "https://i.dell.com/sites/csdocuments/Shared-Content_services_Documents/en/dk/AD_Datasheet_EN_EMEA.pdf")
_PLANS = ("Dell, support plans for business PCs", "https://www.dell.com/en-us/lp/sb-support-for-pcs")
_CDW = ("CDW, Dell 5Y Accidental Damage Service",
        "https://www.cdw.com/product/dell-5y-accidental-damage-service-accidental-damage-coverage-5-years/9300510")
_STUDY = ("SquareTrade, laptop reliability study, November 2009", "https://squaretrade.com/htm/pdf/SquareTrade_laptop_reliability_1109.pdf")

FACTS = [
    from_dell("Pays for damage from handling, \"including drops and spills\", and from a surge in the mains.", *_CONTRACT, "2026-12-30"),
    from_dell("\"One Qualified Incident per Supported Product per 12 month period\", counted from the start. A mishap belongs to the period in which it is reported.",
              *_CONTRACT, "2026-12-30"),
    from_dell("An unused case \"does not accumulate or carry over to any subsequent 12 month period\". After the first case in a period, a repair costs extra.", *_CONTRACT, "2026-12-30"),
    from_dell("Never covered: loss, theft, intent, looks only, fire from outside and flood.", *_CONTRACT, "2026-12-30"),
    from_dell("Can't run longer than the laptop's own warranty. If Dell replaces a laptop, it gives one that is at least as good.", *_CONTRACT, "2026-12-30"),
    from_dell("In Europe the data sheet leaves out replacing the whole machine.", *_SHEET, "2026-12-30"),
    from_dell("Of the support plans for business PCs, only ProSupport Plus has it built in.", *_PLANS, "2026-12-30"),
    from_other("Sold for five years, by the title of the offer. Offers for three and four years were seen as titles too. No price was read.", *_CDW, "2026-12-29"),
    from_other("Of more than 30,000 laptops, 10.6% had an accident within three years. The third year is a projection, and the study is from 2009.", *_STUDY, "2026-12-30"),
    worked_out("Five years are five vouchers. 10.6% in three years is about 35 accidents a year among 1,000 laptops, so about 177 of 5,000 vouchers are used in five years."),
    illustrative("The voucher is this twin's picture for one covered case a year. The three mishaps, their dates and the two buyers are made up."),
]

#: What was built differently from product_specs/DellAccidentalDamage.md, and why.
CHANGES = [
    "The spec's guess of one laptop in ten each year was replaced. A study of 30,000 laptops from 2009 found 10.6% in three years, so a fleet of 1,000 uses about 35 vouchers a year and not 100.",
    "The end of the fifth year has a step of its own, so that the last voucher is seen to lapse.",
    "The school is left out as a third buyer. Its case, the same laptops falling again and again, is the first buyer's case many times over.",
    "The contract doesn't say whether the cover goes on after Dell replaces a laptop. The twin says so and doesn't guess.",
    "No price was found, so the twin can't say whether the cover is worth it. It says what to ask.",
]
