"""What the drive blank twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The server in the story, and how easily air gets through each thing at its front.
#: One drive counts as 1. All three other figures are the story's own, no measurement was found.
SLOTS = 24
DRIVES = 8
THROUGH_DRIVE = 1
THROUGH_OPEN = 4
THROUGH_GRILLE = 8
THROUGH_BLANK = 0

_R650 = ("Dell, PowerEdge R650 Installation and Service Manual", "https://dl.dell.com/topicspdf/poweredge-r650_owners-manual_en-us.pdf")
_NOISE = ("Dell, PowerEdge: How to identify and troubleshoot some common causes of fan noise",
          "https://www.dell.com/support/kbdoc/en-aw/000227912/poweredge-how-to-identify-and-troubleshoot-some-common-causes-of-fan-noise?lang=en")
_R760XA = ("PowerEdge R760xa manual, page 80, at a manuals site", "https://www.manualowl.com/m/Dell/PowerEdge-R760XA/Manual/705342?page=80")
_T550 = ("PowerEdge T550 manual, page 55, at a manuals site", "https://www.manualslib.com/manual/3262237/Dell-E76s.html?page=55")
_ORACLE = ("Oracle Server X8-8 Service Manual, Component Filler Panels", "https://docs.oracle.com/en/servers/x86/x8-8/service-manual/component-filler-panels-and-non-powered-components.html")
_FANS = ("Inverter Drive, Understanding Fan Power Increasing With Speed", "https://inverterdrive.com/HowTo/Understanding-Fan-Power-Increasing-With-Speed")

FACTS = [
    from_dell("\"To maintain proper system cooling, drive blanks must be installed in all empty drive slots.\" And: \"All system bays and fans must always be populated with a component or a blank.\"",
              *_R650, "2027-01-01"),
    from_dell("The same manual lets the R650 run without its cover for no more than five minutes. It gives no time for an open drive slot.", *_R650, "2027-01-01"),
    from_other("The R760xa has the same rule for its blanks.", *_R760XA, "2026-12-30"),
    from_other("So has the T550, and there: \"Mixing drive blanks from previous generations of PowerEdge servers is not supported.\"", *_T550, "2027-01-01"),
    from_dell("When a second processor is added, blanks have to come out and often a fan has to be added. Fans also get louder when a fan or the cover is missing, when a part isn't certified by Dell, when the air can't pass or when the room "
              "is warm. The article doesn't name a missing drive blank as a cause.", *_NOISE, "2027-01-01"),
    from_other("Another maker gives the reasons: such panels \"help control noise, EMI, and airflow\", and a server that runs with an empty slot \"might overheat due to improper airflow\". EMI is radio "
               "noise.", *_ORACLE, "2027-01-01"),
    from_other("Air follows the speed of a fan almost in step, and the power it needs follows the cube of the speed. Twice as fast is about eight times the power.", *_FANS, "2027-01-01"),
    worked_out("Eight drives count as 8, sixteen open slots as 64 and the grille as 8, together 80. So the drives get a tenth of the air, 1.25 parts each. With blanks it is 8 and 8, and each drive gets "
               "6.25 parts, five times as much."),
    illustrative("How much more air goes through an open slot than past a drive was not found anywhere. Four times as much is assumed, a grille that passes as much as eight drives, and a blank that "
                 "lets nothing through."),
    illustrative("The fans are taken to move the same amount of air whatever the front looks like. In a real server more holes also let in somewhat more air, so the loss for the drives would be smaller. What "
                 "is right is the direction and not the size. The two customers on the use-case page are made up."),
]

#: What was built differently from product_specs/DellDriveBlank.md, and why.
CHANGES = [
    "In the spec's fourth step the fans turn five times as hard and make up for everything. By the cube law that would take 125 times the power. Here they turn twice as fast, which costs eight times the power and "
    "still gives the drives less than half of what the blanks would.",
    "The spec doesn't say that its shares hold only if the fans move the same amount of air through any front. The twin says so in its facts and in the overview.",
    "The assumed four times can be changed in the panel to two or eight, so the reader sees that the direction stays and the size doesn't.",
    "For how long a slot may stand open wasn't found. The R650 manual limits running without the cover to five minutes, which is another case and is named as such.",
    "Dell's article on noisy fans was read again. It names many causes and not a missing blank, and the twin says so.",
    "Whether iDRAC notices a missing blank wasn't found either. The twin makes no claim about it.",
]
