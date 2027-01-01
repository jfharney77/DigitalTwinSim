"""What the ownership transfer twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The contract in the story, in months.
TERM = 36
SOLD_AFTER = 12
#: Dell's times for a transfer, in business days.
SAME_COUNTRY_DAYS = 10
OTHER_COUNTRY_DAYS = 15
#: Most devices in one file of the bulk form.
BULK_FILE = 5000

_GUIDE = ("Dell, Ownership Transfer and Dell Product Registration Guides", "https://www.dell.com/support/kbdoc/en-us/000125103")
_BULK = ("Dell, Bulk Ownership Transfer", "https://www.dell.com/support/kbdoc/en-in/000212140/bulk-ownership-transfer?lang=en")
_FORUM = ("Dell Community, Getting onsite service without ownership transfer",
          "https://www.dell.com/community/Latitude/Getting-onsite-service-without-ownership-transfer/td-p/7300672")


def months(business_days: int) -> float:
    """Business days as months, to a tenth: five to a week, 30 calendar days to a month."""
    return round(business_days / 5 * 7 / 30, 1)


FACTS = [
    from_dell("A Dell product bought from a third-party reseller, on a marketplace or at an auction needs a transfer of ownership before the new owner can use what is left "
              "of its warranty.", *_GUIDE, "2026-12-30"),
    from_dell("The form asks for the service tag and for the previous owner's name and address, which Dell calls essential. Either the new or the previous owner can send it. "
              "Dell's own staff can't fill it in for them, and Dell may ask for proof of purchase.", *_GUIDE, "2026-12-30"),
    from_dell("Dell says to allow 7 to 10 business days for a transfer within a country and 15 to another country.", *_GUIDE, "2026-12-30"),
    from_dell("A service contract holds in the country of purchase. Dell moves it when the service exists in the new country. Return to Depot, Complete Care, Same Day and "
              "Parts Only contracts can't always be moved to another region.", *_GUIDE, "2026-12-30"),
    from_dell("Companies can hand over up to 5,000 devices in one file. It asks for the previous owner's name and country, and needs no street address of theirs.", *_BULK, "2026-12-30"),
    from_dell("In Dell's forum a buyer of used laptops asked in 2019 whether repairs come without a transfer, and nobody from Dell said yes or no. One who had lost the "
              "previous owner's details was told that proof of having the machine may be asked for. In 2022 another user wrote that a week of messages had led to nothing.",
              *_FORUM, "2026-12-30"),
    worked_out("10 business days are two weeks, about 0.5 of a month. 15 are three weeks, about 0.7. After a sale at 12 months and a transfer of 0.5, 23.5 of the 36 months are left."),
    from_dell("The guide gives the steps and the times of a transfer and says nothing of money: neither a price nor that it is free.", *_GUIDE, "2026-12-31"),
    illustrative("Three years of repairs, a sale after one year, a later move abroad, the two people and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellOwnershipTransfer.md, and why.
CHANGES = [
    "The spec inferred that repairs need a transfer. Dell's guide says it: the form must be completed to use the remaining warranty, so the twin states it as Dell's rule.",
    "The spec asked whether a friendly voice on the telephone is enough. A question in Dell's forum got no clear answer, so the twin calls the idle months unreachable by Dell's "
    "rule and says that some buyers may still be helped.",
    "The price is shown as not named by Dell, since no page read says that the transfer is free.",
    "Accident cover moving with a laptop inside one country is left open: Dell's guide speaks of it only for moves to another region.",
    "The strip of 36 squares counts a month that has begun as gone, because a square can't be halved. The ledger has the exact figures.",
]
