"""What the low-bandwidth twin rests on, and how each thing is known.

The limit for the line, the dial and the advice are Dell's. How the similar piece is
found is from the paper of the engineers who built it. The backup, the lines and the
speed of the comparing are made up.
"""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story's backup in GB, and the part of it that is over there already.
BACKUP_GB = 1000
SAME = 0.95
#: How much smaller the rest gets by comparing, and Dell's line under which it isn't worth it.
RATIO = 2.0
WORTH_IT = 2.0
#: Lines in Mb/s: the branch's thin one, its new one, and the one up to which Dell advises this.
THIN, FAST, DELLS_LIMIT = 5, 100, 6
#: What the two machines manage to send while they compare, in Mb/s.
MACHINES = 10
#: From the evening to the morning.
NIGHT_HOURS = 12

_ADVICE = ("Dell support, Data Domain best practices for directory and pool replication",
           "https://www.dell.com/support/kbdoc/en-us/000012092/76082-best-practices-for-directory-and-pool-replication")
_MTREE = ("Dell support, How to use low-bandwidth optimization with MTree replication",
          "https://www.dell.com/support/kbdoc/en-lv/000010913/79994-mtree-replication-support-of-low-bandwidth-optimization")
_MATRIX = ("Dell support, Data Domain replication version compatibility matrix", "https://www.dell.com/support/kbdoc/en-us/000228084/replication?lang=en")
_PAPER = ("Shilane and others, EMC, WAN optimized replication of backup datasets, FAST 2012", "https://www.cs.princeton.edu/courses/archive/spring13/cos598C/shilane.pdf")

FACTS = [
    from_dell("It helps on lines with less than 6 Mb/s. Above that \"it is unlikely that any gain in virtual throughput is realized\". Dell also asks for data of which less than 96% is there already, and for two machines with work to spare.",
              *_ADVICE, "2026-12-30"),
    from_dell("The dial, called Low-bw-optim, \"should average 2.00 or more\" over several weeks. If it doesn't, or if the line isn't used fully, the function should be turned off.", *_ADVICE, "2026-12-30"),
    from_dell("It works with today's kind of copying, called MTree replication, on all Data Domain systems, and is set for each copy. On a normal or fast line it can make the copy slower. The article is from 27 March 2026 and gives no limit in Mb/s.",
              *_MTREE, "2026-12-30"),
    from_dell("The older kind for which the 6 Mb/s were written, directory replication, isn't supported from version 7.7.1 on.", *_MATRIX, "2026-12-30"),
    from_other("The engineers who built it write that the machines give each piece a short sketch, look for a stored piece with the same sketch and send the difference. Reading those old pieces is what costs the time. They advise it up to 6.3 Mb/s. "
               "Half of their customers got a further factor of more than 2.", *_PAPER, "2026-12-30"),
    from_dell("An answer in Dell's forum describes a way round a first copy over a thin line: copy to a second machine on the spot, carry that machine to the other place, and go on from there.",
              "Dell Community, DD Replication over WAN, initial synchronization", "https://www.dell.com/community/Data-Domain/DD-Replication-over-WAN-How-to-make-initial-synchronization/td-p/7036013", "2026-12-31"),
    from_other("5 Mb/s, the thin line of this story, is what Netflix asks for to show one film at home in 1080p.",
               "Netflix-recommended internet speeds", "https://help.netflix.com/en/node/306", "2026-12-31"),
    worked_out("5% of 1,000 GB are 50. At 5 Mb/s that takes 22.2 hours, and 25 GB take 11.1. At 100 Mb/s 50 GB take 1.1 hours. Machines that manage 10 Mb/s while comparing need 5.6 hours for the 25 GB, five times as long."),
    illustrative("The backup of 1,000 GB with 95% already there, the lines of 5 and 100 Mb/s, and a night of 12 hours. That the machines send 10 Mb/s while they compare is an assumption. With it comparing would pay up to 20 Mb/s, and Dell "
                 "puts the end at 6, so the assumption is kind to it."),
]

#: What was built differently from product_specs/DellDataDomainLowBandwidth.md, and why.
CHANGES = [
    "The question asks what can still be left out of 50 new GB, because the signature stop answers it. The spec's question about the faster line is answered on the last two stops.",
    "The way the similar piece is found was from memory in the spec. The builders' paper of 2012 says it, and gives 6.3 Mb/s as their own limit, so the limit is from that time.",
    "Directory replication, for which Dell's article gives the 6 Mb/s, is no longer supported from DD OS 7.7.1 on. The function lives on with MTree replication, and the facts say so.",
    "Still open: how fast a present machine compares. The 10 Mb/s are assumed, and the panel says where its answer differs from Dell's advice.",
]
