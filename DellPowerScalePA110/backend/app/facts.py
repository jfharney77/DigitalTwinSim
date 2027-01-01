"""What the PowerScale PA110 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The illustrative morning: requests that arrive in one second.
REQUESTS = 1000
NODES = 4
#: What one ordinary node can do in a second, with its processor and with its drives.
NODE_CPU = 150
NODE_DRIVES = 150
#: Repeated requests one ordinary node answers from its own, smaller memory.
NODE_MEMORY = 25
#: What the PA110 can answer in a second from its memory. It has no drives.
PA_MEMORY = 500
#: Of the requests in the morning, how many are for files that somebody has already opened.
MORNING_REPEATS = 500
#: Dell's own measurement with the older P100 beside four F900 nodes.
MEASURED_GAIN = 0.13

_BLOG = ("Dell blog, Advancing the future of data centers with PowerScale innovations",
         "https://www.dell.com/en-us/blog/futureproof-your-data-center-with-powerscale-innovations/")
_HUB = ("Dell InfoHub, PowerScale accelerator nodes: overview and general best practices",
        "https://www.dell.com/en-us/infohub/articles/dell-powerscale-accelerator-nodes-overview-and-general-best-practices-1")
_SHEET = ("Dell PowerScale accelerator nodes specification sheet",
          "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18936-ss-powerscale-accelerator-nodes.pdf")
_SUPPORT = ("Dell support, PowerScale PA110", "https://www.dell.com/support/product-details/en-us/product/powerscale-pa110/drivers")
_ITHOME = ("iThome, report on the 2024 PowerScale nodes", "https://www.ithome.com.tw/review/168496")

FACTS = [
    from_dell("The PA110 is one rack unit high, is \"designed to tackle CPU bottlenecks\" and is added one at a time. It follows the P100 and the B100 and adds network ports at the front.",
              *_BLOG, "2026-12-30"),
    from_dell("Dell's support page carries the PA110 and gives no end of sale.", *_SUPPORT, "2026-12-30"),
    from_other("A 2024 report on the same family names an accelerator node with Intel processors of the 4th generation and DDR5 memory, meant to replace the P100 and the B100. It gives no number of "
               "cores and no size of memory.", *_ITHOME, "2026-12-30"),
    from_dell("The P100 before it has 20 cores and 384 or 768 GB of memory. It has no drives for data: all of it is fetched from the other nodes and kept in memory, and what was used longest ago "
              "goes first.", *_HUB, "2026-12-30"),
    from_dell("It helps with reads that repeat, with one long stream, and with more ports at the front. Not on Dell's list for it: many people reading different files at once, and many writing "
              "at once.", *_HUB, "2026-12-30"),
    from_dell("What it keeps in memory helps only people who are connected to this node. Dell doesn't advise it for larger clusters and suggests more storage nodes there.", *_HUB, "2026-12-30"),
    from_dell("In Dell's own test, four F900 nodes and one P100 read a stream about 13% faster.", *_HUB, "2026-12-30"),
    from_dell("Accelerator nodes \"do not contain any local storage\". A cluster can have up to 252 nodes.", *_SHEET, "2026-12-30"),
    worked_out("Four nodes at 150 are 600 requests a second, and five are 750. Of 1,000 requests in the morning 500 repeat, so 500 need drives, which is less than the 600 that four nodes can fetch."),
    illustrative("1,000 requests a second. Each ordinary node manages 150 with its processor and 150 with its drives, and 25 repeats from its own memory. The PA110 manages 500 from memory. "
                 "Dell gives no such figures, and its own measured gain is far smaller than this story's."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerScalePA110.md, and why.
CHANGES = [
    "The PA110's own cores, memory and ports were looked for again and not found. Only the P100's are published where we could read them, so the page names the P100 beside every such figure.",
    "Dell's page advises against the older P100 in larger clusters. The spec doesn't mention it; it is in the facts, the options and the second customer.",
    "The spec's question was about a cluster where no request repeats. The question in the tour now asks what has to happen before the new node helps, because it stands directly before the step "
    "that answers it. The spec's question is answered by the two steps after that and by the panel.",
    "The ordinary nodes keep 100 of the morning's repeats in their own memory in the spec's first step. The model says 25 for each node, so that the panel can add nodes.",
    "Dell's InfoHub page, its sheet and its blog were served as stored copies, and the sheet is from 2022, before the PA110.",
]
