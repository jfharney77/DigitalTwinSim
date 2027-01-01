"""What the SRDF/A twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's default length of a cycle.
CYCLE_S = 15
#: Dell's limit for the mode that waits for every write.
SYNC_LIMIT_KM = 200
#: Invented for the story.
PER_SECOND = 100
MINUTE_S = 60
FIRE_AT_S = 50
DISTANCE_KM = 2000
#: Light in glass, rounded.
FIBER_KM_PER_S = 200_000

ROUND_TRIP_MS = 2 * DISTANCE_KM / FIBER_KM_PER_S * 1000

_PAPER = ("Dell, Implementing SRDF SRA with VMware Live Site Recovery",
          "https://www.dell.com/en-us/infohub/articles/implementing-dell-srdf-sra-with-vmware-live-site-recovery")
_KB = ("Dell support article 000064045, SRDF/A falling behind on VMAX3",
       "https://www.dell.com/support/kbdoc/en-in/000064045/vmax3-srdf-a-falling-behind-and-unable-to-keep-up-with-minimum-cycle-switch-time")
_MULTI = ("Dell SRDF Introduction for PowerMax 8500, PowerMaxOS or HYPERMAX OS",
          "https://www.dell.com/support/manuals/en-us/powermax-8500/esd_p_srdf_intro/powermaxos-or-hypermax-os?guid=guid-c48b7646-ad94-4956-b783-5cda60b438f1&lang=en-us")
_INTRO = ("Dell EMC SRDF Introduction, September 2019", "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu95482.pdf")
_FORUM = ("Dell Community, SRDF/A cycle switch", "https://www.dell.com/community/VMAX/SRDF-A-cycle-switch/m-p/7125421")

FACTS = [
    from_dell("Writes are sent to the far array in \"predefined timed cycles or delta sets\", so that a spot that changes several times in one set travels once.",
              *_PAPER, "2026-12-29"),
    from_dell("If the first site is lost during a transfer, the partial set is discarded to keep the copy consistent. At most two cycles of data are lost.", *_PAPER, "2026-12-29"),
    from_dell("The mode that waits for the far side at every write is meant for \"locations less than 200 km apart\".", *_PAPER, "2026-12-29"),
    from_dell("\"With the default 15 second cycle switch time.\" Written for the VMAX3, the array before the PowerMax.", *_KB, "2026-12-29"),
    from_dell("The default was once 30 seconds and is 15 on newer arrays. A set also waits for the one before it to be received, according to an answer on Dell's "
              "forum.", *_FORUM, "2026-12-29"),
    from_dell("On a PowerMax one set is collected while one or more finished sets wait to be sent. Each set reaches the far side in one commit. The far side holds two: "
              "one being received and one being applied.", *_MULTI, "2026-12-29"),
    from_dell("The interval in which writes are collected can be configured, and the copy is kept consistent \"across any distance\".", *_INTRO, "2026-12-29"),
    worked_out("100 bookings a second are 1,500 in a set and 6,000 in a minute. At second 50, two sets with 3,000 bookings are safe, 1,500 are on the way and 500 have "
               "not left. 2,000 are lost, which is 20 seconds."),
    worked_out("Light in glass covers about 200,000 km in a second, so 2,000 km there and back takes at least 20 milliseconds."),
    from_dell("A set is collected, sent to the far side, and then applied there. Then the cycle repeats. The twin shortens this.",
              "Dell PowerMax and VMware vSphere Configuration Guide",
              "https://www.dell.com/en-us/infohub/articles/dell-powermax-and-vmware-vsphere-configuration-guide-1", "2026-12-30"),
    from_other("When the link is down for long, waiting data can be moved from memory to disk, according to a 2009 answer on Dell's forum.",
               "Dell community, some SRDF questions",
               "https://www.dell.com/community/en/conversations/host-systems/some-srdf-questions/647e9e7cf4ccf8a8de8ac08b", "2026-12-30"),
    illustrative("The bank, 100 bookings a second, the fire at second 50, and the rule that a set needs exactly one cycle to arrive and is safe from then on. The two "
                 "customers on the use-case page."),
]

#: What was built differently from product_specs/DellSRDFAsynchronous.md, and why.
CHANGES = [
    "The spec lets the cycles get longer when the line is too thin. Dell's SRDF guide for the PowerMax 8500 says that finished sets wait in a queue instead. The twin and "
    "its panel do it that way; the copy falls behind in both.",
    "15 seconds is confirmed for the VMAX3 and by an answer on Dell's forum. No page read gives the number for today's PowerMax, and the twin says so.",
    "The spec asked whether the cycle can be set lower. A Dell guide calls the interval configurable; the allowed values were on a page whose text did not load.",
    "The spec asked how the owner of a lost booking finds out. The twin shows the number and leaves the answer to the bank, on the use-case page.",
]
