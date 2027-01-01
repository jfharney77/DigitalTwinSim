"""The tour: from the number on the underside to the line on the form that changes the name."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-line-on-a-form"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past a used laptop, to find two years of repairs that somebody has already paid for.",
            standard="Seven stops from a laptop's service tag to the form that makes its repair contract usable again.", expert="Service tag, owner of record, transfer."),
    beats=[
        beat("the-number", "Every laptop has a number", "A number on the underside", ["laptop", "tag"], dict(
            novice="This is a laptop, drawn as a block, with its first owner on the left and its next owner on the right. On its underside is a label with seven letters and digits. Dell "
                   "calls it the service tag.",
            standard="A laptop between its first owner and its second. Its service tag, seven characters on the underside, names this one machine.",
            expert="The asset and its service tag."), ms=20_000),
        beat("the-card", "Dell keeps a card", "A card at Dell with the same number", ["card", "month-strip"], dict(
            novice="Dell has a record with the same number, drawn as a card. The strip at the bottom shows the repairs that were bought with the laptop: 36 months, one square for each.",
            standard="Under the same number Dell has a record, with the contract on it. Here that is 36 months of repairs, the strip at the bottom.",
            expert="Asset record with a 36-month entitlement."), whole=True),
        beat("all-in-order", "The first year", "Bought new", ["first-owner", "repair-service", "month-strip"], dict(
            novice="In the first year everything fits. The first owner rings up, Dell looks at the card, and a technician comes.",
            standard="In the first year card and owner agree, and every month is open to the person who has the laptop.",
            expert="Owner of record equals holder."), whole=True, ms=20_000),
        beat("sold", "Sold, and Dell wasn't told", "Sold after a year", ["holder", "card-name", "month-strip"], dict(
            novice="Now the laptop is sold. Compare the two boxes in the middle, one above the other. The laptop is in the second owner's hands, in yellow. The card below doesn't agree. And 24 "
                   "squares have turned orange: paid for, and open to nobody.",
            standard="The laptop is sold. The hands above are yellow and the card below is blue, and the 24 months that are left are open to nobody.",
            expert="Holder changed, record didn't. 24 months stranded."), whole=True, ms=27_000,
             question=question(L, dict(novice="You buy this used laptop with two years of repairs left in it. What do you need most from the seller besides the laptop?",
                                       standard="What does the buyer need most from the seller besides the laptop?", expert="What must the buyer get from the seller?"),
                               [(dict(novice="The original box with its stickers", standard="The original box", expert="Original packaging"), False),
                                (dict(novice="The name and address under which it was first bought", standard="The name and address of the first purchase",
                                      expert="Previous owner of record"), True),
                                (dict(novice="The password for the seller's Dell account", standard="The password for their Dell account", expert="The seller's account login"), False)],
                               dict(novice="Dell's form asks for them, and without them it can't be finished. The number you can read off the laptop yourself.",
                                    standard="The transfer form needs the previous owner's details. The service tag is on the laptop.",
                                    expert="Previous-owner details are mandatory on the transfer; the tag is on the unit."))),
        beat(SIGNATURE_STEP_ID, "One line on a form", "One form, and the name changes", ["form", "card-name", "month-strip"], dict(
            novice="The seller fills in two lines that only they know, their name and their address as they gave them to Dell. The buyer fills in the rest. Two weeks later the name on the card "
                   "turns yellow, and the orange squares turn green. Nobody bought anything. The repairs were in the laptop all the time, and one line on a card kept them shut.",
            standard="Name and address from the seller, the rest from the buyer. Within ten business days the card names the second owner and 23.5 months are open. Nothing was bought, and "
                     "no month was added.",
            expert="Transfer processed in 10 business days: 23.5 months usable, zero added."), whole=True, ms=36_000),
        beat("another-country", "The other thing on the card", "The second owner moves abroad", ["card-country", "repair-service", "month-strip"], dict(
            novice="A card also has a country on it. If the laptop moves abroad, the repairs are shut away again, although the name is right.",
            standard="The contract holds only in the country of purchase. After a move abroad the same months are idle again.",
            expert="Country of sale governs. Stranded again."), whole=True),
        beat("the-price", "What it can't do", "A second form, for the new country", ["form", "card-country", "month-strip"], dict(
            novice="A second form can bring the contract along, if this kind of repair exists in the new country. The grey squares show the price of every delay: months go by whether anybody "
                   "can use them or not. And if nobody knows the first owner, no form helps. Try that under the map on the first page.",
            standard="A second transfer moves the contract, where the service exists there. Months lost to waiting don't come back, and with an unknown first owner there is no transfer at "
                     "all. The panel under the map shows both.",
            expert="International transfer, availability permitting. The term keeps running; no previous owner, no transfer."), whole=True, ms=28_000),
    ],
)
