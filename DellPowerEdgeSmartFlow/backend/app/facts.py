"""What the Smart Flow twin rests on, and how each thing is known. Watts and degrees Celsius."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Places for 2.5-inch drives across the front of an R660, and how many the grille takes.
PLACES = 10
GRILLE = 2
#: What the buyer in the story asks of each processor.
WANTED_W = 350

#: The most a processor may draw on air, by the warmest room it is allowed in: (degrees, watts).
#: Dell gives one row for the front with ten places and one for the front with eight and the grille.
ORDINARY_FRONT = ((30, 300), (35, 270), (40, 185))
GRILLE_FRONT = ((30, 350), (35, 300), (40, 205))

_ARTICLE = ("Improved PowerEdge Server Thermal Capability with Smart Flow, Dell InfoHub",
            "https://www.dell.com/en-us/infohub/articles/improved-poweredge-server-thermal-capability-with-smart-flow")
_BLOG = ("Save money with innovative air cooling for your servers, Dell blog",
         "https://www.dell.com/en-us/blog/save-money-with-innovative-air-cooling-for-your-servers/")
_GUIDE = ("Dell PowerEdge R660 Technical Guide, thermal restrictions",
          "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r660-technical-guide.pdf")
_NEXT = ("Dell PowerEdge R670 Technical Guide",
         "https://delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r670-technical-guide.pdf")
_R660 = ("ITPro, Dell PowerEdge R660 review", "https://www.itpro.com/hardware/dell-poweredge-r660-review-power-to-the-rack")
_R760 = ("ITPro, Dell PowerEdge R760 review", "https://www.itpro.com/infrastructure/server-storage/370368/dell-poweredge-r760-review")
_TODAY = "2026-12-29"

FACTS = [
    from_dell("Smart Flow servers \"replace middle storage slots with centralized airflow inlets\". Dell shows it on the R660, R760, R6625 and R7625.", *_ARTICLE, _TODAY),
    from_dell("R660 with ten 2.5-inch places at the front: processors above 270 W only up to 30 °C, and none above 300 W. In a room of up to 40 °C, none above 185 W. "
              "The largest memory modules or two drives at the back lower these limits further.",
              *_GUIDE, _TODAY),
    from_dell("R660 with eight 2.5-inch places, a column Dell heads \"Smart Flow\" in the later of its two tables: above 300 W only up to 30 °C, and none above 350 W. Up to 40 °C, none "
              "above 205 W.", *_GUIDE, _TODAY),
    from_dell("Four processor models (9480, 9470, 8470Q and 6458Q) are sold with liquid cooling only, whatever the front.", *_GUIDE, _TODAY),
    from_dell("Up to four sets of fans, two processors, 32 memory slots, two supplies. At the back, three slots for cards, or fewer and two more drives.", *_GUIDE, _TODAY),
    from_dell("\"The selection of Smart Flow chassis is automatic based on system hardware configuration.\" The page was read in a copy from 2026-10-30.", *_BLOG, _TODAY),
    from_dell("The model after the R660, the R670, still has a column for a SmartFlow front with eight drives.", *_NEXT, _TODAY),
    from_other("On the R660 the grille \"occupies the space for two SFF drive bays\". Two more drives can go into a cage at the back, in place of the middle card slots.", *_R660, _TODAY),
    from_other("With the grille the full 8 TB of memory is allowed at the same limits, 300 W at 35 °C and 350 W at 30 °C.", *_R660, _TODAY),
    from_other("Dell told the reviewer of 15% more air than with ten drives, and 20% less fan power than a standard R660 with eight. How that was measured isn't said.",
               *_R660, _TODAY),
    from_other("On the R760 the grille takes the place of the whole middle cage of eight drives.", *_R760, _TODAY),
    worked_out("Two places of ten are a fifth of the drives. On the R760 it is eight of 24, a third. Two processors of 350 W make 700 W, and of 300 W make 600."),
    worked_out("Dell's tables go by the front that is fitted and have no row for a ten-place front with two places covered. The twin therefore keeps such a server at the limits "
               "of the ten-place front. That a covered place lets in hardly any air is inferred."),
    illustrative("The order, the warm summer and the two spare drives in the story, and the customers on the use-case page. How thick the air is drawn is a sketch, not a measurement."),
]

#: What was built differently from product_specs/DellPowerEdgeSmartFlow.md, and why.
CHANGES = [
    "The spec left open what the ordinary front allows. Dell's technical guide gives it: 300 W up to 30 °C and 270 W up to 35 °C with ten places. Steps 1 and 2 show those numbers in place "
    "of \"less than 350 W\".",
    "In step 5 the two extra drives have no place at the front, as in the spec. The twin adds that a cage at the back can take two, in exchange for card slots.",
    "The spec asked whether the front is still offered on the next models. Dell's guide for the R670 has a column for it. The R770 was not checked.",
    "Whether a server can be rebuilt from one front to the other later was not found. The twin says to decide at the order.",
    "The picture on Dell's blog was not looked at, so it is not shown.",
]
