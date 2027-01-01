"""What the PowerVault ME5284 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The box as Dell describes it.
DRAWERS = 2
PER_DRAWER = 42
PER_ROW = 14
DISKS = DRAWERS * PER_DRAWER
FULL_KG, EMPTY_KG = 135, 64
#: Dell's two times, in seconds: how long a drawer may stay open, and how long a released disk has to stop turning.
LIMIT_S = 120
STOP_S = 30

#: The story's own times, in seconds: pull the drawer out, take one disk out and put one in, push the drawer back.
OPEN_S = 10
SWAP_S = 20
SHUT_S = 10
FORGOTTEN_S = 300

_DRAWERS = ("ME52xx Series Owner's Manual, 5U84 enclosure drawers",
            "https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/5u84-enclosure-drawers?guid=guid-d3ea0beb-99f1-45ed-aa1c-35843eae54e5&lang=en-us")
_OPENING = ("ME52xx Series Owner's Manual, Accessing the drawers of a 5U84 chassis",
            "https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/accessing-the-drawers-of-a-5u84-chassis?guid=guid-c755106b-a38c-457b-8f9f-a9566a947703&lang=en-us")
_REPLACE = ("ME52xx Series Owner's Manual, Replacing a DDIC in a 5U enclosure",
            "https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/replacing-a-ddic-in-a-5u-enclosure?guid=guid-d6723edb-d2df-4390-a9d5-8c542867fead&lang=en-us")
_REMOVE = ("ME52xx Series Owner's Manual, Removing a DDIC from a 5U enclosure",
           "https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/removing-a-ddic-from-a-5u-enclosure?guid=guid-90fca99c-5c37-4e97-b680-bdaa0b8bfd60&lang=en-us")
_LIGHTS = ("ME52xx Series Owner's Manual, ME5284 drawer LEDs",
           "https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/me5284-drawer-leds?guid=guid-4fc0d8eb-7192-4fc0-bfb3-7a82cd4735de&lang=en-us")
_CORE = ("ME52xx Series Owner's Manual, 5U84 enclosure core product",
         "https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/5u84-enclosure-core-product?guid=guid-eac41728-2b3c-43cd-ac1f-d7eabfecd179&lang=en-us")
_REAR = ("ME52xx Series Owner's Manual, 5U84 enclosure rear panel",
         "https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/5u84-enclosure-rear-panel?guid=guid-28d5a096-cbc0-45bc-a70d-9a157c6a9ecf&lang=en-us")
_TECH = ("ME52xx Series Owner's Manual, Technical specifications",
         "https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/technical-specifications?guid=guid-4030ebcc-5687-4783-962b-7c968b40266f&lang=en-us")
_SHEET = ("Dell PowerVault ME52xx spec sheet",
          "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/powervault-me52xx-spec-sheet.pdf")
_ADAPT = ("PowerVault ME5 Administrator's Guide, ADAPT reconstruction",
          "https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_ag/adapt-reconstruction?guid=guid-a1a419e5-4e5b-4a2e-886a-3bc80e496227&lang=en-us")
_SPARE = ("PowerVault ME5 Administrator's Guide, ADAPT",
          "https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/adapt?guid=guid-8e800f7c-0e67-41fa-aaec-cd2cc976b983&lang=en-us")
_WAIT = ("PowerVault ME5 Administrator's Guide, Spares",
         "https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/spares?guid=guid-e84c3178-af97-46c7-9623-877735b0b24d&lang=en-us")
_FILL = ("PowerVault ME5 Series Owner's Manual, Populating drawers",
         "https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_om/populating-drawers?guid=guid-eed8d7aa-eee3-4475-b192-fccfc13b0b55&lang=en-us")
_SHOP = ("PowerVault ME5284, Dell shop", "https://www.dell.com/en-us/shop/ipovw/powervault-me5284")

FACTS = [
    from_dell("Drawers \"must not be left open for longer than two minutes\", or \"airflow and cooling will be compromised\". A drawer has 42 slots, and a disk can be changed "
              "\"while the enclosure is in operation\".", *_DRAWERS, "2026-12-30"),
    from_dell("Changing a disk \"must be completed within two minutes of opening a drawer\". The limit holds while the box is switched on.", *_OPENING, "2026-12-30"),
    from_dell("Disks \"can be replaced without halting I/O to the disk groups\". A released disk needs 30 seconds to stop turning before it is lifted out. If the box gets too hot, it may "
              "\"automatically shut down or restart\". The new disk has to be of the same type and at least as large.", *_REPLACE, "2026-12-30"),
    from_dell("\"Remove a DDIC only if a replacement DDIC is available.\" DDIC is Dell's name for a disk in its carrier. Shutting a drawer with a slot left empty can also cause cooling problems.", *_REMOVE, "2026-12-30"),
    from_dell("An amber light on the drawer's front, and one on the disk, show which disk has failed. Another light watches \"the cabling between the drawer and the back of the enclosure\".", *_LIGHTS, "2026-12-30"),
    from_dell("84 disks in two drawers, 14 to a row.", *_CORE, "2026-12-30"),
    from_dell("Two controllers, always both. If one fails, the other carries on alone. Two power supplies, and fan modules at the back.", *_REAR, "2026-12-30"),
    from_dell("The full box weighs up to 135 kg and the empty one 64 kg. It is 222.3 mm high and 981 mm deep, and runs on 200 to 240 V.", *_TECH, "2026-12-30"),
    from_dell("At least 28 disks. With three more boxes of 84, up to 336. 32 GB of memory. ADAPT is \"distributed erasure coding that reduces rebuild times when drive failures occur\". "
              "The ME5212 is the smaller box with 12 disks at the front, the ME5224 the one with 24.", *_SHEET, "2026-12-30"),
    from_dell("With ADAPT, \"reconstruction will start immediately without waiting for replacement of the failed disk\". A new disk in the same slot is taken in without being asked. The guide is the one for "
              "the first ME5 boxes.", *_ADAPT, "2026-12-30"),
    from_dell("ADAPT keeps free room spread over all disks. By default it is as large as the two largest disks together. From the same older guide.", *_SPARE, "2026-12-30"),
    from_dell("The older rules, such as RAID 6, use a spare disk that waits. \"If no compatible disk is available, reconstruction cannot start.\" From the same older guide.", *_WAIT, "2026-12-30"),
    from_dell("Disks are added in whole rows of 14, from the front of a drawer to the back, and one drawer may be only one row ahead of the other. From the manual for the first ME5 boxes.", *_FILL, "2026-12-30"),
    from_dell("Hard disks from 4 to 24 TB and SSDs up to 7.68 TB, four kinds of connection to servers. The shop's page was last seen on the date given here.", *_SHOP, "2026-12-18"),
    worked_out("The disks of a full box weigh about 135 minus 64, 71 kg. Half of that, 35.5 kg, slides out with a drawer."),
    worked_out("The ME5212 has 12 large disks at the front of a box two units high. Five units would hold 30 that way, and the drawers hold 84."),
    worked_out("That the other 41 disks of an open drawer go on working follows from Dell's words: the drawer has to come out for the change, and the servers don't have to stop for it. Dell doesn't "
               "put it as a number of disks."),
    worked_out("One disk takes 10 seconds to pull the drawer out, 30 to wait, 20 to swap and 10 to shut: 70 of the 120 seconds. Each further disk, one after the other, adds 50."),
    illustrative("The 10, 20 and 10 seconds, the days of the story, the drawer that is forgotten for five minutes, the times it takes to fetch a disk, and the two buyers. That the failed disk's data has been "
                 "written again by the next morning is also the story's own. Dell gives no time for it."),
]

#: What was built differently from product_specs/DellPowerVaultME5284.md, and why.
CHANGES = [
    "The spec had two minutes and one drawer at a time down as things to check. The ME5284's own manual gives the two minutes. It says nothing about opening both drawers, so that rule was left out.",
    "The spec lets the rebuild start when the drawer shuts. Dell's guide says that with ADAPT it starts as soon as the disk fails, on free room that the other disks keep. So the twin has the data safe "
    "again before anybody opens the drawer, and gives no time for it because Dell doesn't.",
    "With both drawers shut the spec's ledger has 42 in the open drawer. Here all 84 count as shut in, and disks move to the second row only when a drawer is out.",
    "A step was added for the 30 seconds in which a released disk stops turning. They take a quarter of the two minutes.",
    "The last step gives no temperature. Dell says only that a box that gets too hot may shut down or restart by itself.",
    "Open: how long a drawer should stay shut before it may be opened again. No page gives it.",
]
