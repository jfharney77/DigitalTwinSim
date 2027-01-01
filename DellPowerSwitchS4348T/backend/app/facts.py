"""What the S4348T-ON twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

PORTS = 48
#: Dell's figures in watts: ordinary use at half load and 25 °C, and the most.
COPPER_W, FIBRE_W = 222, 119
COPPER_MAX_W, FIBRE_MAX_W = 393, 362
#: How far ten gigabits reach on each kind of cable, in metres. Cat 5e isn't made for it.
REACH_10G = {"Cat 6A": 100, "Cat 6": 55, "Cat 5e": 0}
#: The invented building: (kind, metres, how many).
WALLS = (("Cat 6A", 80, 30), ("Cat 6", 40, 6), ("Cat 6", 70, 6), ("Cat 5e", 60, 6))
STORAGE_MACHINES = 4

EXTRA_W = COPPER_W - FIBRE_W
EXTRA_W_PER_PORT = EXTRA_W / PORTS
EXTRA_KWH_A_YEAR = EXTRA_W * 24 * 365 / 1000

_SPEC = ("Dell PowerSwitch S4300-ON Series, Warnings and Specifications", "https://www.dell.com/support/manuals/en-us/networking-s4348ft-on/s4300_on_warnings_pub")
_SHOP = ("Dell, PowerSwitch S4348T-ON product page", "https://www.dell.com/en-us/shop/ipovw/networking-s4348t-on")
_BELDEN = ("Belden, SFP+ and 10GBASE-T compared, 2013", "https://cn.belden.com/blog/sfp-10gbaset-face-off")
_WIKI = ("Wikipedia, Category 6 cable", "https://en.wikipedia.org/wiki/Cat_6A")
_RESELLER = ("Enterasource, a shop, on the S4348T-ON", "https://enterasource.com/dell-powerswitch-s4348t-on-switch")
_READ = "2026-12-30"

FACTS = [
    from_dell("48 copper ports for the ordinary clip-in plug and 6 ports of 100 Gb/s in one rack unit. The sister model S4348F-ON has 48 fibre ports in their place. Both have five fan modules and two supplies, for the mains or for direct current.", *_SPEC, _READ),
    from_dell(f"In ordinary use, with every port half busy at 25 °C: {COPPER_W} W for the copper model and {FIBRE_W} W for the fibre model.", *_SPEC, _READ),
    from_dell(f"At most: {COPPER_MAX_W} W for the copper model and {FIBRE_MAX_W} W for the fibre model.", *_SPEC, _READ),
    from_dell("Dell calls it a \"multi-rate switch with 10 Gigabit Ethernet\". The page doesn't list the lower speeds.", *_SHOP, _READ),
    from_other("A shop writes that such a port \"will happily run 1GbE and, in most implementations, 5G and 2.5G\", and that the list depends on the release of the software. Ask Dell before you count on 2.5 or 5.", *_RESELLER, _READ),
    from_other("A copper port takes 1.5 to 4 W, depending on the distance, and a fibre-type port less than 1 W. A copper link delays the signal by about 2.6 microseconds, a fibre-type link by about 0.3. The figures are from 2013.",
               *_BELDEN, _READ),
    from_other("Ten gigabits reach 100 m on Cat 6A cable and 55 m on Cat 6.", *_WIKI, _READ),
    from_other("Ten gigabits over Cat 5e are \"not supported\", in Intel's table of cables.",
               "Intel, cable requirements for its 10 Gb/s network cards", "https://www.intel.com/content/www/us/en/support/articles/000007404.html", "2026-12-31"),
    from_other("Over 100 m, Cat 5e is good for 2.5 Gb/s and Cat 6 for 5 Gb/s.",
               "trueCABLE, What is NBASE-T", "https://www.truecable.com/blogs/cable-academy/what-is-nbase-t", "2026-12-31"),
    worked_out(f"{COPPER_W} less {FIBRE_W} is {EXTRA_W} W, a little over 2 W for each of {PORTS} ports, and about {round(EXTRA_KWH_A_YEAR, -1):.0f} kWh in a year."),
    worked_out("Of the 48 cables in the story 36 are good enough for full speed: 30 of Cat 6A and the 6 shorter ones of Cat 6."),
    illustrative("The building with 30 cables of Cat 6A, 12 of Cat 6 and 6 of Cat 5e, their lengths, the 18 computers without a ten-gigabit socket, and the four storage machines."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerSwitchS4348T.md, and why.
CHANGES = [
    "Dell's page gives heat figures that are the other way round from its watts, 289 W for copper and 316 W for fibre. The twin uses the watts and leaves the heat out.",
    "No Dell page that was read names the speeds below ten gigabits for this model, so the map says \"slower\" and gives no number.",
    "The reach on Cat 6 had no source in the spec. It now has a page.",
    "No figure exists for a fibre switch with only four busy ports, so on the last step its meter says that it comes on top and shows no number.",
    "Dell gives no figure for a switch whose ports run slower or stand empty, so 222 W stays on every step with the copper switch. It would really be a little less.",
]
