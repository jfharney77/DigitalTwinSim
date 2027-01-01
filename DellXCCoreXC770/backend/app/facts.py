"""What the XC770 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Illustrative: one virtual machine's data, and how much of it is touched after a move.
DATA_GB = 1000
SERVERS = 4
TOUCHED_DAY, TOUCHED_MONTH = 200, 550

_XC = ("Dell XC Family page", "https://www.dell.com/en-us/dt/converged-infrastructure/xcseries/index.htm")
_SUPPORT = ("Dell support, XC Core XC770 overview", "https://www.dell.com/support/product-details/en-ge/product/dell-xc770-core/overview")
_SHEET = ("Dell XC Plus spec sheet", "https://www.delltechnologies.com/asset/en-in/products/converged-infrastructure/technical-support/xc-plus-spec-sheet.pdf")
_NUTANIX = ("Nutanix, How Nutanix gains performance and scalability with data locality",
            "https://www.nutanix.com/blog/how-nutanix-gains-performance-and-scalability-with-data-locality")
_ODGERS = ("Josh Odgers, articles on data locality", "https://www.joshodgers.com/tag/data-locality/")
_GUIDE = ("Open Exam Prep, Data locality mechanics", "https://open-exam-prep.com/study-guides/nutanix-nca/ch-04-storage-fabric/data-locality-ilm")

FACTS = [
    from_dell("The XC Core XC770 is a 2U rack server with two Intel Xeon 6 processors, 32 memory slots and room for 16 E3.S drives at the front.", *_SUPPORT, "2026-12-30"),
    from_dell("Up to 245 TB in one XC770. XC Core is \"Nutanix-ready\" and leaves a choice in licensing. XC Plus comes with the Nutanix licences in the box.",
              *_XC, "2026-12-30"),
    from_dell("The same machine as XC Plus runs alone or in a standard cluster of three servers and up.", *_SHEET, "2026-12-30"),
    from_other("\"If the VM is writing data, it is written to the node where the VM resides\", and a copy is stored on another server. The copies are distributed over the "
               "whole cluster. Three copies are an option.", *_NUTANIX, "2026-12-30"),
    from_other("After a move not all the data is at the new server at once. A read from elsewhere is noticed, and that piece is brought over.", *_NUTANIX, "2026-12-30"),
    from_other("\"The system localizes remote reads only when they occur (at a 1MB granularity).\" Whole disks are never moved. The only remote reads are of pieces with "
               "no copy on the local server.", *_ODGERS, "2026-12-30"),
    from_other("Pieces that are never read are \"never pulled across the network\". New writes go to the new server at once.", *_GUIDE, "2026-12-30"),
    worked_out("The second copies lie spread over the other three servers, so a third of the data, 333 GB, happens to be on whichever one the machine moves to."),
    worked_out("Of what the machine touches after the move, two thirds have to come over the network. 200 GB on the first day bring 133, and 550 GB in a month bring "
               "367: 333 + 367 = 700 at home, and 300 that nobody has opened."),
    worked_out("There are always two copies, so when a piece settles on the new server an old copy is given up. The twin lets the server that the machine left give it "
               "up. The pages read don't say which one does. It decides how much is waiting on the third server when the second one fails."),
    illustrative("One virtual machine with 1,000 GB, a cluster of four servers, and how much the machine reads in a day and in a month."),
    illustrative("The two firms on the use-case page."),
]

#: What was built differently from product_specs/DellXCCoreXC770.md, and why.
CHANGES = [
    "The spec asked whether copies that lie on the new server by chance count as home. They do: only pieces with no copy on the local server are read over the network.",
    "The spec left open how many servers a group needs. Dell's sheet for the same machine as XC Plus says one alone, or three and up, so the panel starts at three.",
    "The spec gives 333 GB at home again after the breakdown and doesn't say why. It needs an assumption about which old copy is given up, and the twin names it.",
    "245 TB and the number of servers come from pages that list the XC770 as XC Plus. The box is the same, and the licence is what differs.",
]
