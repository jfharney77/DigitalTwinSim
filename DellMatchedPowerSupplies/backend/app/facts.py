"""What the matched-power-supplies twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story's server and supplies, in watts. Illustrative; Dell makes supplies of both sizes.
DRAW = 900
FITTED = 1100
SPARE = 1400

_READ = "2026-12-30"
_R760 = ("Dell PowerEdge R760 Installation and Service Manual, page 325 (copy at manualowl.com)",
         "https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=325")
_R550 = ("Dell PowerEdge R550 manual, page 126 (copy at manualslib.com)", "https://www.manualslib.com/manual/3419857/Dell-2wmyn.html?page=126")
_LINES = ("Dell article 000198364, two supplies at different mains voltages, changed 30 October 2026", "https://www.dell.com/support/kbdoc/en-us/000198364/")
_HELP = ("Dell article 000127944, how to troubleshoot a server power supply, changed 17 September 2026", "https://www.dell.com/support/kbdoc/en-bf/000127944/")

FACTS = [
    from_other("\"If two PSUs are used, they must be of the same type and have the same maximum output power.\" PSU is short for power supply unit.", *_R760, _READ),
    from_dell("A supply that doesn't match flashes green five times when it is plugged into a running server, and turns off. Dell names efficiency, features, health and voltage as reasons.", *_HELP, _READ),
    from_other("\"When correcting a PSU mismatch, replace the PSU with the blinking indicator.\"", *_R760, _READ),
    from_other("\"Swapping the PSU to make a matched pair can result in an error condition and an unexpected system shutdown.\"", *_R550, _READ),
    from_other("\"To change from a high output configuration to a low output configuration or vice versa, you must power off the system.\"", *_R760, _READ),
    from_other("Supplies from older generations of servers don't match, \"even if the PSUs have the same power rating\".", *_R550, _READ),
    from_dell("Two like supplies of 1,100 W or more also count as unlike if one is on 90 to 140 V and the other on 180 to 264 V. Then \"power redundancy is unavailable\", which means that neither covers for the other.",
              *_LINES, _READ),
    from_dell("In a running server only one supply at a time may be taken out. The server lives on the other one.", *_HELP, _READ),
    from_dell("Dell made supplies of 1,100 W and of 1,400 W for the same generation of servers.", *_LINES, _READ),
    worked_out("900 W on two supplies of 1,100 W are 450 W each, 41% of what one can give. On one alone they are 82%, and that is allowed. The spare of 1,400 W would carry them at 64%."),
    illustrative("A server that draws 900 W all the time, what lies in the cupboard, the days of the week, and the two customers."),
]

#: What was built differently from product_specs/DellMatchedPowerSupplies.md, and why.
CHANGES = [
    "The manual says that swapping \"can result in\" a shutdown, and not that it always does. The twin shows the case in which it does, and says so.",
    "Whether a refused supply would step in when the other one dies is not described anywhere that was read. The manual says that it turns off, and the twin takes it to stay off.",
    "The spare of 1,100 W arrives on Monday. In the spec it was there all along, and then nobody would have put the other one in.",
    "The spec asks which servers this holds for. The same words stand in the manuals of the R550 and the R760. For the newest ones, such as the R770, no manual page could be opened, but Dell's general article from September 2026 "
    "says the same without naming a generation.",
    "What the server's own management program reports in the third step was not found. The twin only shows the light on the supply.",
]
