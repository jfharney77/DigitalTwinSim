"""What the 280 W USB-C adapter twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The most the adapter gives, and the most the USB rules know.
ADAPTER_W = 280
RULES_W = 240
#: Amperes at the top of the rules, and at the top of Dell's adapter, both at 48 volts.
RULES_A = 5.0
DELL_A = 5.83
#: Fixed voltages above 20 and what they allow, with the older limit first.
LADDER = {20: 100, 28: 140, 36: 180, 48: 240}
#: What Dell let another maker's adapter give the generation of laptops before this one.
OLD_CAP_W = 96
#: Energy in the battery of the Pro Max 16 Plus and 18 Plus.
BATTERY_WH = 96

_USB = ("USB-IF, USB Charger (USB Power Delivery)", "https://www.usb.org/usb-charger-pd")
_STH = ("ServeTheHome, Dell Pro Max 16 Plus review, page 4",
        "https://www.servethehome.com/dell-pro-max-16-plus-review-intel-nvidia-rtx-pro-5000-blackwell-system/4/")
_NEWEGG = ("Newegg, Dell 280W USB-C GaN AC Adapter", "https://www.newegg.com/p/16J-001J-05061")
_CDW = ("CDW, Dell 280W USB-C GaN AC Adapter", "https://www.cdw.com/product/dell-280w-usb-c-gan-ac-adapter/8514680")
_TRENDS = ("Digital Trends, Dell Pro Max 18 Plus review", "https://www.digitaltrends.com/computing/dell-pro-max-18-plus-review/")
_SPEC = ("Dell Pro Max 16 Plus spec sheet",
         "https://www.delltechnologies.com/asset/en-us/products/workstations/technical-support/dell-pro-max-16-plus-laptop-spec-sheet.pdf")
_KB = ("Dell support 000226078, Dell computers can be purchased without an AC adapter", "https://www.dell.com/support/kbdoc/en-us/000226078")
_RUGGED = ("Dell support 000337535, Rugged laptops with an undersized adapter",
           "https://www.dell.com/support/kbdoc/en-tv/000337535/dell-pro-rugged-laptops-have-power-issues-using-an-undersized-ac-adapter")

FACTS = [
    from_other("The USB rules go up to 240 W. Fixed steps of 28, 36 and 48 volts allow 140, 180 and 240 W. Before 2021 the end was at 100 W, with 20 volts and 5 amperes.", *_USB, "2026-12-30"),
    from_other("Dell's adapter is rated at 5.83 A at up to 48 V, \"40 W (0.83 A)\" above that limit. The reviewer found no other USB-C charger of 280 W and says it \"may as well be a proprietary "
               "Dell power supply\". It measures about 162 x 89 x 23 mm.", *_STH, "2026-12-30"),
    from_other("A shop lists outputs of 5, 9, 15, 20, 28, 36 and 48 volts, and the Pro Max 16 Plus, the Pro Max 18 Plus and the Pro Max with GB10 as the machines for it.", *_NEWEGG, "2026-12-30"),
    from_other("Part 492-BFCX, 184.99 dollars at one American shop.", *_CDW, "2026-12-30"),
    from_other("Under full load the Pro Max 18 Plus takes nearly all of it: \"the 280W adapter barely has headroom left to top up the battery\".", *_TRENDS, "2026-12-30"),
    from_dell("Dell sells the Pro Max 16 Plus with a 165 W or this 280 W adapter. Its battery holds 96 Wh.", *_SPEC, "2026-12-30"),
    from_dell("Dell lets an adapter of another maker give only part of its power to many laptops: \"limiting the maximum wattage for Non-Dell adapters\". For the Precision generation "
              "before the Pro Max the limit is 96 W. The Pro Max itself isn't on that list.", *_KB, "2026-12-30"),
    from_dell("On its rugged laptops, Dell says, the battery keeps emptying on an adapter that is too small, although the adapter is plugged in, and the computer gets slower. A warning says so.", *_RUGGED, "2026-12-30"),
    from_other("A USB-C cable is made for 60 W or for 240 W, and to be certified it \"must be labelled\" with one of the two.",
               "USB-IF, USB-C cable power marking", "https://usb.org/node/596", "2026-12-31"),
    worked_out("48 V x 5.83 A = 280 W and 48 x 5 = 240, a difference of 40 W, one seventh of the whole. 28 x 5 = 140 and 20 x 5 = 100. A battery of 96 Wh gives 40 W for 2.4 hours, and 184 W for about half "
               "an hour."),
    worked_out("That only Dell's own machines get the last 40 W follows from the rules, which have no way to ask for more than 240. Nobody whose test we read has tried it with other makers' laptops."),
    illustrative("The other makers' laptops in the queue, the colleague's charger, and the two customers on the use-case page. That the Dell laptop wants 280 W all the time is the hardest case, not the "
                 "usual one."),
]

#: What was built differently from product_specs/DellUSBCAdapter280W.md, and why.
CHANGES = [
    "The spec let the Dell laptop take 240 W from another maker's charger, to be checked with Dell. No page says what the Pro Max does. A Dell support article says that the generation before it takes only "
    "96 W from such a charger. So the act has a sixth step with that case, and the page says that the Pro Max's own limit isn't known.",
    "The spec's question about two chargers rested on that open point. The question in the tour now asks how much the Dell laptop can draw from Dell's adapter.",
    "In the last two steps the adapter isn't there. The 280 W are then what the laptop wants, as the spec has it, and the ledger's total line says so.",
    "Whether the cable is fixed to the adapter was not found, and the shop's figure of up to 7 A stays unexplained.",
    "Several of these pages were served as stored copies, most of them without a date.",
]
