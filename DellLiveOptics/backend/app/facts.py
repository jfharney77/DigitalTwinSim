"""What the Live Optics twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's example: virtual machines, the sum of their peaks, and the 95th percentile of the added curves, in operations a second.
MACHINES, SUM_OF_PEAKS, ALIGNED_95 = 344, 4_454, 1_219
#: The collector looks every two minutes, for 7 days at most.
MINUTES_BETWEEN_LOOKS, MOST_DAYS = 2, 7
LOOKS_AN_HOUR = 60 // MINUTES_BETWEEN_LOOKS
#: The 95th percentile leaves out one look in twenty.
LEFT_OUT = 20
#: The hours of the short run, Tuesday morning.
MORNING = range(8, 12)

#: Six groups of machines on an ordinary day, hour by hour from midnight. Illustrative, and made to add up to Dell's two figures.
ORDINARY = {
    "mail": [10, 10, 10, 10, 10, 10, 30, 120, 380, 620, 360, 180, 150, 200, 150, 160, 140, 90, 40, 30, 30, 20, 15, 10],
    "files": [10, 10, 10, 9, 10, 10, 10, 20, 60, 40, 120, 90, 60, 300, 540, 320, 180, 120, 60, 30, 20, 15, 10, 10],
    "shop": [90, 60, 60, 50, 40, 40, 50, 60, 30, 20, 30, 20, 150, 120, 60, 90, 120, 220, 420, 640, 830, 600, 300, 160],
    "reports": [40, 40, 40, 40, 40, 20, 10, 10, 20, 5, 30, 20, 30, 30, 40, 200, 564, 260, 90, 40, 30, 20, 20, 40],
    "payroll": [20, 20, 20, 20, 20, 10, 10, 10, 15, 5, 20, 120, 400, 150, 60, 20, 10, 10, 10, 10, 10, 10, 10, 20],
    "backup": [20, 300, 1500, 1090, 240, 40, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10],
}
#: The same groups on the last day of the month. No group is busier than its own worst hour, but they are busy together.
MONTH_END = {
    "mail": [10, 10, 10, 10, 10, 10, 30, 160, 380, 620, 500, 420, 300, 350, 300, 320, 320, 300, 200, 100, 40, 20, 15, 10],
    "files": [10, 10, 10, 9, 10, 10, 10, 20, 100, 200, 300, 350, 250, 400, 540, 450, 350, 236, 200, 60, 20, 15, 10, 10],
    "shop": [90, 60, 60, 50, 40, 40, 50, 60, 30, 20, 30, 60, 150, 120, 60, 90, 120, 480, 420, 640, 830, 600, 300, 160],
    "reports": [40, 40, 40, 40, 40, 20, 10, 10, 40, 100, 200, 300, 300, 350, 400, 500, 564, 564, 500, 300, 60, 20, 20, 40],
    "payroll": [20, 20, 20, 20, 20, 10, 10, 10, 60, 100, 160, 200, 250, 300, 350, 400, 400, 400, 400, 200, 40, 10, 10, 20],
    "backup": [20, 300, 1500, 1090, 240, 40, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 20, 10, 10, 10, 10, 10, 10],
}

_EXAMPLE = ("Live Optics, Optical Prime: VMware guest VM performance, KB 000299135",
            "https://www.dell.com/support/kbdoc/en-ae/000299135/live-optics-optical-prime-vmware-guest-vm-performance")
_FAQ = ("Live Optics, Optical Prime FAQ, KB 000296715", "https://www.dell.com/support/kbdoc/en-ie/000296715/live-optics-optical-prime-faq")
_BASICS = ("Live Optics, Basics of Optical Prime, KB 000297861", "https://www.dell.com/support/kbdoc/en-us/000297861/live-optics-basics-optical-prime")
_PRODUCT = ("Live Optics, product page", "https://www.dell.com/en-us/tools/infrastructure-planning/live-optics")

FACTS = [
    from_dell("Dell's example has 344 virtual machines. Their peaks add up to 4,454 operations a second. Adding the curves first and taking the 95th percentile gives "
              "1,219, \"73% lower\".", *_EXAMPLE, "2026-12-29"),
    from_dell("\"The more servers that are participating, the more inaccurate\" the adding of peaks becomes. In a smaller example, where nothing is left out, it asks for nearly 40% "
              "more than the 605 that were ever wanted at once.", *_EXAMPLE, "2026-12-29"),
    from_dell("Four hours are \"the bare minimum\". A run of 24 hours shows the backups.", *_EXAMPLE, "2026-12-29"),
    from_dell("The collector looks every 2 minutes, for 7 days at most. It sends what it found to Dell's Live Optics servers every 5 minutes, and a copy of it expires after 90 days. Server and disk "
              "names can be replaced with random ones.", *_FAQ, "2026-12-29"),
    from_dell("It \"runs only in system memory\", \"does not install\", and changes nothing on the servers. The result can also be kept as a file on the spot.",
              *_BASICS, "2026-12-29"),
    from_dell("It is free, with no subscription and no license. Dell says that it takes system measurements and no personal data.", *_PRODUCT, "2026-12-29"),
    illustrative("In this twin the report also shows the share of reads and writes, how long an operation takes, and how full the disks are. A report from 2019 has all "
                 "three."),
    illustrative("The six groups, their hours and the last day of the month. The groups' curves are made so that they give Dell's 4,454 and 1,219. The 1,640 at two in the morning "
                 "and the 2,000 at the end of the month are the twin's own."),
    worked_out("4,454 less 1,219 is 3,235, which is 73%. One look in twenty is 72 minutes of a day and 8.4 hours of a week."),
]

#: What was built differently from product_specs/DellLiveOptics.md, and why.
CHANGES = [
    "The spec's ledger has two rows. This one has three, because Dell's example does two things at once: it adds the same minute, and it leaves out the busiest 5%. "
    "Dell doesn't say how much each does. The twin's own curves split it as 2,814 and 421, and the page calls that split illustrative.",
    "The curves are drawn by the hour. The percentile is still worked out from a look every two minutes.",
    "The spec left \"free\" to memory and asked what the program sends to Dell. Both are now read on Dell's pages. The security paper behind them would not open.",
]
