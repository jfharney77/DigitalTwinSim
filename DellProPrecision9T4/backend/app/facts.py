"""What the Dell Pro Precision 9 T4 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The published test.
MODEL_GB = 129.3
CARD_GB = 96
MEMORY_GB = 256
ONE_CARD_TPS, TWO_CARD_TPS = 30.3, 83.7
ONE_CARD_FIRST_S, TWO_CARD_FIRST_S = 16.2, 3.1
#: A model that fits on one card, from the same test.
SMALL_GB = 60.9
SMALL_ONE_TPS, SMALL_TWO_TPS = 166.9, 170.6
SMALL_ONE_FIRST_S = 1.2

#: Dell's surcharges over the base machine, page of 2026-12-28.
ONE_CARD_USD, TWO_CARDS_USD = 15270, 30820
SECOND_CARD_USD = TWO_CARDS_USD - ONE_CARD_USD

_REVIEW = ("StorageReview, Dell Pro Precision 9 T4 review", "https://www.storagereview.com/review/dell-pro-precision-9-t4-review")
_SHOP = ("Dell Pro Precision 9 T4, Dell shop", "https://www.dell.com/en-us/shop/desktop-computers/spd/dellproprecision9t4pw9t4260")
_PARTS = ("Service manual, major components",
          "https://www.dell.com/support/manuals/en-us/dell-pro-precision-xl-pw9t4260-desktop/dell-pro-precision-9tower-t4-pw9t4260_sm/major-components-of-dell-pro-precision-9-t4-pw9t4260?guid=guid-b3969941-b83a-409c-9ff9-0d71c0f704ce&lang=en-us")

FACTS = [
    from_other("The model MiniMax M2.7, cut to 4 bits, is 129.3 GB, \"more than the 96GB on one RTX PRO 6000\".", *_REVIEW, "2026-12-30"),
    from_other("\"On one card with the remainder in system memory, the T4 generated 30.3 tokens per second for one user.\" The first came after 16.2 seconds. Split across two cards: 83.7 a second, and "
               "3.1 seconds.", *_REVIEW, "2026-12-30"),
    from_other("A model of 60.9 GB, gpt-oss 120B, gave one user 166.9 tokens a second on one card and 170.6 split across two. The first came after 1.2 and 0.7 seconds.", *_REVIEW, "2026-12-30"),
    from_other("With a copy of a model on each card, for many users at once, two cards did 1.85 to 2.02 times the work of one.", *_REVIEW, "2026-12-30"),
    from_other("The machine tested: a Xeon 698X with 86 cores, two 300 W cards of 96 GB, 256 GB of memory in 8 of 16 slots, a 2,400 W supply. About $66,600 as configured.", *_REVIEW, "2026-12-30"),
    from_other("Loading the 129.3 GB model took 40.5 seconds with one card and 27.6 with two.", *_REVIEW, "2026-12-30"),
    from_other("Six slots, two of them Gen5 x16. 16 memory slots, up to 4 TB.", *_REVIEW, "2026-12-30"),
    from_dell(f"From $5,902. One RTX PRO 6000 Max-Q of 96 GB and 300 W adds ${ONE_CARD_USD:,}; two add ${TWO_CARDS_USD:,}. Two cards of 48 GB add $17,900. The 600 W version of the 96 GB card costs the same as the other and is listed singly. The 2,400 W case adds $40. A stored copy of the page from "
              "2026-12-28.", *_SHOP, "2026-12-30"),
    from_dell("The parts and their numbers on the picture.", *_PARTS, "2026-12-30"),
    worked_out("A token took 33.0 ms and now takes 11.9. If every GB on a card takes the same time, the 96 GB on the first card need 8.9 ms, so the 33.3 GB in ordinary memory were taking 24.1 of the 33.0. The same "
               "rule gives about 178 tokens a second for the 60.9 GB model, and the test measured 166.9."),
    illustrative("The twin assumes that the part of a model left in ordinary memory is worked through by the main processor. The review does not say how its software shared the work."),
    worked_out("In the panel, speeds other than the measured ones come from that rule and say \"about\"."),
    illustrative("All 96 GB of a card are counted as free for the model. In practice some is kept back, so a little more than 33.3 GB would wait. This kind of model also doesn't read every part of itself "
                 "for every token; the rule treats it as if it did."),
]

#: What was built differently from product_specs/DellProPrecision9T4.md, and why.
CHANGES = [
    "The spec had no figure for a model that fits on one card and one user. The same review gives one: 166.9 tokens a second on one card and 170.6 on two. The claim that such a model gains almost nothing is "
    "now measured and not reasoned.",
    "The ledger has a row for each card and one for ordinary memory. The review does not say how much went on which card; the twin fills the first card first.",
    "A last step was added: the 60.9 GB model on one card, what the second would add, and the price of the second card, $15,550 on Dell's page. The ledger's total is 60.9 GB there and 129.3 GB everywhere else.",
    "Dell's page lists the 600 W version of the 96 GB card singly and the pair only as the 300 W kind. Whether the supply could feed two 600 W cards was not found.",
]
