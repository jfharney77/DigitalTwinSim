"""What the vCenter integration twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The example cluster.
SERVERS = 8
#: How many equal virtual machines fill one server. One machine is 5% of it.
PLACES = 20
#: Virtual machines on each server: 70% full, and a year later 90%.
EACH = 14
EACH_LATER = 18
HOURS_EACH = 1

_KB = ("Dell KB 000176981, OpenManage Integration for VMware vCenter",
       "https://www.dell.com/support/kbdoc/en-au/000176981/openmanage-integration-for-vmware-vcenter")
_FORUM = ("Dell Community, updating several ESXi hosts at once with OMEVV",
          "https://www.dell.com/community/en/conversations/dell-openmanage-enterprise/update-firmware-of-multiple-esxi-hosts-at-once-with-omevv/692f01b3cf96c94fe42b495a")
_VMWARE = ("Broadcom KB 434779, a host cannot enter maintenance mode",
           "https://knowledge.broadcom.com/external/article/434779/esxi-host-maintenance-mode-fails-due-to.html")

FACTS = [
    from_dell("The program \"can update every server in an entire VM Ware cluster sequentially\". VMware's DRS keeps the virtual machines running meanwhile. Up to 15 clusters can be "
              "done side by side.", *_KB, "2026-12-30"),
    from_dell("It is for clusters that VMware's own Lifecycle Manager does not look after. For those that it does, the program hands Dell's firmware to VMware instead.", *_KB, "2026-12-28"),
    from_dell("Version 1.10 is the newest named. It takes PowerEdge servers from the 14th generation on, vSphere 8.0 or later, and an Advanced+ licence for each server.", *_KB, "2026-12-30"),
    from_dell("A customer who started several servers at once saw one go ahead and the others wait. Dell's answer: \"this is expected behavior\".", *_FORUM, "2026-12-30"),
    from_other("A server cannot be emptied when the others have too little unreserved memory for its virtual machines. One way out that VMware names is to add a server first.", *_VMWARE, "2026-12-30"),
    worked_out("With n equal servers the work of one fits on the others while each is at most (n - 1) / n full. For eight that is 87.5%, for four 75% and for two 50%. If a second of "
               "eight fails during an update, the other six carry 93%."),
    illustrative("Eight servers, 14 equal virtual machines on each where 20 would fill it, one hour for each server, and the two buyers. Real virtual machines differ in size, and a "
                 "restart with much memory can take longer."),
]

#: What was built differently from product_specs/DellOpenManageVMware.md, and why.
CHANGES = [
    "The spec draws glasses filled to 70%. The twin draws each server as 20 places for equal virtual machines, filled from the bottom, so that 70% is 14 machines and those that find no "
    "place can be counted.",
    "The tour's question is about the eight servers on the map: how full the other seven get. The spec's question, four servers at 80%, can be answered in the panel under the map, "
    "which shows four machines with nowhere to go.",
    "Clusters that keep their data on disks inside the servers need more steps, because the data needs a second copy as well. The twin leaves that out and says so.",
]
