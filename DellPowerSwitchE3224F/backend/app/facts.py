"""What the E3224F-ON twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The machine's published counts.
FIBRE_PORTS = 24
PLUG_REACH_KM = 10
PLUG_USD = 730

#: The rule for copper.
COPPER_M = 100

#: The example: a works site with 24 outposts.
OUTPOSTS = 24
NEAR = 6
FAR = OUTPOSTS - NEAR
SOCKETS_IN = 14
PLUGS = FAR * 2

_SHEET = ("Dell PowerSwitch E3200-ON series spec sheet",
          "https://www.delltechnologies.com/asset/en-ca/products/networking/technical-support/dell-powerswitch-e3200-specsheet.pdf")
_SHOP = ("Dell, PowerSwitch E3224F-ON", "https://www.dell.com/en-us/shop/ipovw/networking-e3224f-on")
_PLUG = ("Dell, SFP 1000BASE-LX transceiver, 10 km",
         "https://www.dell.com/en-us/shop/dell-networking-transceiver-sfp-1000base-lx-1310nm-wavelength-10km-reach/apd/407-bboo/networking")
_SHORT = ("Dell New Zealand, SFP 1000BASE-SX transceiver, 550 m",
          "https://www.dell.com/en-nz/shop/dell-networking-transceiver-sfp-1000base-sx-850nm-wavelength-550m-reach-kit/apd/407-bbor/networking")

FACTS = [
    from_dell("24 sockets for 1 Gb/s over fibre, four for 10 Gb/s and two for 100 Gb/s. One rack unit high.", *_SHEET, "2026-12-30"),
    from_dell("The sheet lists power over the cable for two sister models with copper sockets, 30 W a socket on the E3248P-ON and 90 W on the E3248PXE-ON. For this one it lists none.",
              *_SHEET, "2026-12-30"),
    from_dell("One supply of 550 W, a second one can be added. 230 W at most.", *_SHEET, "2026-12-30"),
    from_dell("Dell's shop lists the E3224F-ON without a price and without a note that it is ending.", *_SHOP, "2026-12-30"),
    from_dell("Dell's plug for 10 km is listed at $730, and the E3200-ON series is on its list of switches.", *_PLUG, "2026-12-30"),
    from_dell("Dell has a shorter plug too, for 550 m. No price in American dollars was found for it.", *_SHORT, "2026-12-30"),
    from_other("Network cable of copper reaches 100 m at most. Over fibre only the data travel: power needs copper wires, and there are cables with both in one sheath.",
               "Security Magazine, Extending the reach of PoE", "https://www.securitymagazine.com/articles/91944-extending-the-reach-of-poe-powered-devices-100-meters-is-no-longer-the-limit", "2026-12-31"),
    from_other("A camera for copper cable needs a small converter at the far end of a fibre, and the converter \"still needed a local source of power\".",
               "Security Magazine, Extending the reach of PoE", "https://www.securitymagazine.com/articles/91944-extending-the-reach-of-poe-powered-devices-100-meters-is-no-longer-the-limit", "2026-12-31"),
    illustrative("That the cameras in this story are made for copper cable, as the converters suppose."),
    worked_out("18 far outposts need 18 of the 24 sockets and a plug at both ends of each fibre, 36 in all. At $730 each that is $26,280, before any trench is dug."),
    illustrative("The site, its 24 outposts, how many are near, the electrician's 14 sockets and the two power failures."),
]

#: What was built differently from product_specs/DellPowerSwitchE3224F.md, and why.
CHANGES = [
    "A sixth step was added, in which the whole street loses its electricity. It shows most clearly what the battery in the house does and doesn't reach.",
    "The copper switch beside this one is Dell's E3248P-ON, the sister model on the same sheet with 30 W a socket.",
    "The converter at the far end of a fibre is mentioned in words and isn't a block. It needs electricity as the camera does, so it changes nothing in the count.",
    "The price of the 550 m plug is still open. Dell's New Zealand page has one with tax in local dollars and says sold out, so no saving is worked out.",
    "The older name N3224F-ON is left out, because the link between the two names is only inferred.",
]
