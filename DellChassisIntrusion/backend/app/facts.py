"""What the chassis intrusion twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The row of servers in this story: ten years, cut into half-years, and one opening of a lid in each.
YEARS = 10
HALVES = 2 * YEARS
#: The half-years, counted from 0, in which the plug was out when the lid was opened.
PLUG_OUT = (10, 12, 14, 15, 17, 19)
#: Assumed life of a coin cell, in years. Dell gives none.
CELL_YEARS = 5

_MESSAGES = ("Dell support 000136481, How to troubleshoot chassis intrusion errors", "https://www.dell.com/support/kbdoc/en-uk/000136481/poweredge-r&")
_CELL = ("Dell support 000227413, Coin-cell (CMOS) battery changes", "https://www.dell.com/support/kbdoc/en-us/000227413/poweredge-coin-cell-cmos-battery-changes")
_PAPER = ("Dell EMC PowerEdge cyber resilient security, white paper", "https://dl.dell.com/manuals/common/dell-emc-poweredge-cyber-resilient-security.pdf")
_FORUM = ("Dell community, R7525 chassis intrusion detection", "https://dell.com/community/en/conversations/rack-servers/dell-r7525-chassis-intrusion-detection/65f22142b93cd3723ca37a18")
_SPARE = ("Dell support 000227359, CMOS battery customer replaceable and basic warranty handling",
          "https://www.dell.com/support/kbdoc/en-bn/000227359/cmos-battery-customer-replaceable-and-basic-warranty-handling")

FACTS = [
    from_dell("Two messages: \"The chassis is open while the power is on\" (SEC0031) and \"The chassis is open while the power is off\" (SEC0033).", *_MESSAGES, "2026-12-30"),
    from_dell("Detection works \"even when no AC power is available\". A server opened on its way \"generates an entry in the iDRAC Lifecycle log after power is supplied\".", *_PAPER, "2026-12-30"),
    from_dell("When mains power is removed, a coin cell keeps the detection and the clock going.", *_CELL, "2026-12-30"),
    from_dell("If the cell is flat, the log says so after the next start: \"until the coin-cell battery is replaced, chassis intrusion detection may not work when main input power is removed\". It is filed as information and not "
              "as a warning (BAT0022).", *_CELL, "2026-12-30"),
    from_dell("Before that there is a warning at about 2.7 volts and a critical message at about 2.6. On older firmware a flat cell showed itself after a restart as a lost clock and lost settings.", *_CELL, "2026-12-30"),
    from_dell("Changing the cell \"requires an outage window\".", *_CELL, "2026-12-30"),
    from_dell("It is a CR2032 from any shop. With a basic contract the customer changes it once the server is older than a year.", *_SPARE, "2026-12-30"),
    from_dell("A badly seated cover or bezel, or a loose cable, also sets the alarm off. On some servers the switch sits on the card riser.", *_MESSAGES, "2026-12-30"),
    from_dell("A Dell moderator, on the R7525: \"there isn't an option\" to turn the detection off.", *_FORUM, "2026-12-30"),
    worked_out(f"Of {HALVES} openings {HALVES - len(PLUG_OUT)} happen with the plug in and {len(PLUG_OUT)} with it out. If the cells are never changed, all {len(PLUG_OUT)} fall in the years after they went flat."),
    illustrative(f"The row of servers, its {HALVES} openings in {YEARS} years, when they happened, and that a cell lasts {CELL_YEARS} years. Dell gives no life for it. In a server that always has mains it may well last longer. The two customers on the use-case page are made up too."),
]

#: What was built differently from product_specs/DellChassisIntrusion.md, and why.
CHANGES = [
    "The spec says that a flat cell is reported like a trifle about the clock. That holds for older firmware. Since 2024 and 2025 the log names the detection itself, but files the message as information. The twin tells it that way, and the notice on "
    "the map no longer shows a clock.",
    "The openings are spread over ten years, one in each half-year, so that the map can show each opening above the state of the cell at that time. The six with the plug out fall in the second half.",
    "In step 4 the cells are changed in the seventh year, a year after they went flat, and not in the third. One opening falls into the gap, as in the spec.",
    "The question about the time is partly settled: for an opening without power the entry is written when power returns. Whether it also gives the time of the opening isn't said anywhere, so the twin says that it isn't known.",
    "Open: how long a cell lasts, and whether several openings during one time without power are noted once or each. The twin has one opening at a time.",
]
