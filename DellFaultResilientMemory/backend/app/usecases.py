"""Two buyers: one with forty small machines, and one with a single large one. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("branch-host", "Forty small machines on one server", "A firm runs its phones, tills and files as forty virtual machines at one site.",
         ["If one of the forty goes down, one thing doesn't work for a while. If the hypervisor goes down, nothing works, and all forty have to be started again. That one fault is worth more than "
          "all the others together, and an eighth of the memory takes it away.",
          "The forty need 360 GB, and 448 can be used, so nothing gets tight. With eight modules for each of two processors the setting is offered. The firm has one of VMware's larger licenses already. Without "
          "it the copy would have nobody to protect."],
         [item("mode", "frm-eighth", 1, "64 GB for the whole house."), item("dimms", "eight", 2, "Eight for each processor."), item("software", "esxi-enterprise", 1, "It has to know the protected part."),
          item("guests", "none-inside", 1, "No single one matters that much."), item("second-server", "alone", 1, "There is only one at this site.")],
         [("Memory that can be used", "448 of 512 GB"), ("Fault under the hypervisor", "40 of 40 run on"), ("Fault in one machine", "39 at best")]),
    case("one-database", "One large database", "A hospital runs a single machine that fills almost the whole server.",
         ["Here the house has one guest, and it takes up 400 of the 512 GB. A spot that breaks will most likely break in the guest, simply because that is where most of the memory is. The setting would "
          "protect the small rest.",
          "And it would cost 64 GB. The database would have to make do with less, for a fault that is rarer than the one it doesn't cover. This buyer should leave the setting off and put the money into a second server "
          "that takes over the database."],
         [item("mode", "optimizer", 1, "The memory is needed for the database."), item("dimms", "eight", 2, "All channels filled."), item("software", "esxi-smaller", 1, "Enough without the setting."),
          item("guests", "none-inside", 1, "It wouldn't fit in the protected part."), item("second-server", "restart-elsewhere", 1, "This is what helps the guest.")],
         [("Memory that can be used", "512 of 512 GB"), ("Share of it held by the database", "78%"), ("What protects it", "a second server")]),
]
