"""What the PowerCool eRDHx twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's limits for the closed rack.
MAX_KW = 80
WARMEST_WATER = 36
#: The warmest air that servers of class A3 may breathe.
WARMEST_AIR = 40
#: Eight servers of 8 kW, which warm the air by 20 degrees on its way through.
SERVERS = 8
SERVER_KW = 8
RISE = 20
#: The hall: a room at 25 °C that can take 16 kW from this rack.
ROOM_C = 25
ROOM_KW = 16
#: How far the cooler brings hot air towards the temperature of the water. Set so that Dell's own limit
#: comes out: with water of 36 °C the air in front of the servers is at 40 °C.
REACH = RISE / (WARMEST_AIR + RISE - WARMEST_WATER)

_RACKS = ("Dell integrated rack scalable systems",
          "https://www.dell.com/en-us/infohub/articles/dell-integrated-rack-scalable-systems-simplified-reliable-efficient-liquid-cooling-for-modern-data-centers")
_BLOG = ("Dell, Cut AI cooling costs with Dell PowerCool eRDHx", "https://www.dell.com/en-us/blog/cut-ai-cooling-costs-with-dell-powercool-erdhx/")
_SHOP = ("Dell power and cooling for servers", "https://www.dell.com/en-us/shop/servers/sf/poweredge-power-cooling-servers")
_CLASS = ("Lenovo ThinkSystem SR655, ASHRAE class information", "https://pubs.lenovo.com/sr655/thermal_info")
_TOWER = ("Bureau of Energy Efficiency, India, Cooling towers", "https://www.beeindia.gov.in/sites/default/files/3Ch7.pdf")
_DRYER = ("EnergySage, How many watts does a hair dryer use?", "https://www.energysage.com/electricity/house-watts/how-many-watts-does-a-hair-dryer-use/")

FACTS = [
    from_dell("Up to 80 kW from one rack, with water of 36 °C and air for the servers as class A3 allows.", *_RACKS, "2026-12-30"),
    from_dell("The rack is \"completely enclosed\", and fans \"recirculate that now-cooler air back to the front of the rack\".", *_RACKS, "2026-12-30"),
    from_dell("The water may be 32 to 36 °C and can come from a cooling tower. Ordinary rear doors rely on chillers for water of 20 °C.", *_RACKS, "2026-12-30"),
    from_dell("Up to eight dense AI servers in a rack with this door, and two in a rack cooled by air. The blog names two dates for the start of sales, December 2025 and April 2026.", *_BLOG, "2026-12-30"),
    from_dell("Dell's claim: up to 60 percent less energy for cooling.", *_SHOP, "2026-12-30"),
    from_other("Class A3 allows air of 5 to 40 °C in front of a server. Class A2 stops at 35 °C. The page is from another maker, and the classes are the same for all.", *_CLASS, "2026-12-30"),
    worked_out("In the closed rack the air settles where the cooler takes out just what the servers put in. The cooler here brings hot air five sixths of the way towards the water. That figure was chosen "
               "so that Dell's limit comes out, water of 36 and air of 40. The air in front is then always 4 degrees warmer than the water: 38 °C with water of 34."),
    worked_out("The same cooler in an open door, with a room of 25 °C and water of 34 °C, takes 9.2 of the 20 degrees out, or 46 percent of the heat. With water of 20 °C it takes all of it."),
    from_other("A cooling tower can't cool water below the wet-bulb temperature, which is high when the air is hot and damp. The water usually stays 2.8 to 5.5 degrees above it. In the guide's example it is 32.2 °C.",
               *_TOWER, "2026-12-31"),
    from_other("A hair dryer uses 1,500 to 2,000 watts.", *_DRYER, "2026-12-31"),
    worked_out("A server of 8 kW gives off as much heat as four hair dryers of 2 kW, and eight servers as much as 32."),
    illustrative("The eight servers of 8 kW, the 20 degrees by which they warm the air, the room at 25 °C that can take 16 kW, and the two customers."),
]

#: What was built differently from product_specs/DellPowerCoolERDHx.md, and why.
CHANGES = [
    "The spec assumes a cooler that gets 80 percent of the way to the water, and then Dell's own limit of 36 °C water gives 41 °C air and not 40. The twin sets the cooler so that Dell's limit comes out. "
    "The air in front of the servers is now 38 °C with water of 34, and not 39. The open door catches 46 percent, and not 44.",
    "Added a step with a hot week, in which the tower's water rises to 36 °C and the rack is at its limit.",
    "The spec had no page for class A3. A maker's page now gives 5 to 40 °C.",
    "Open: whether the door has spare fans, and what the rack does when a fan or the water fails. The Dell pages that were read say nothing about it, so in the last step all fans stop.",
]
