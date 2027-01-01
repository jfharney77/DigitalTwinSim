"""A buyer for whom the card is right and one who ticked the wrong line. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("three-servers", "Three servers that share their disks", "A mail provider builds three equal servers with Ceph and keeps every message on two of them.",
         ["Ceph wants to see all 48 disks itself. It notices when one gets slow, and it makes the missing copies again when one dies. A RAID controller below it would do the same work a second time and spend 8 more terabytes in every server on it.",
          "The plain card is the right one here. The buyer pays elsewhere: half of the 192 terabytes holds copies, and one more server would be welcome, so that all can be made whole again after a server is lost."],
         [item("card", "hba465i", 3, "One in each server."), item("above", "ceph", 1, "Looks after the disks."), item("servers", "three", 1, "Two copies, and one server may be away."), item("disks", "sas", 48, "Sixteen in each."),
          item("repair", "spare-hba", 1, "One in the drawer serves all three.")],
         [("Disks bought", "192 TB"), ("Room for files", "96 TB"), ("After one dead disk", "nothing lost")]),
    case("wrong-line", "One server, and the cheaper line on the form", "A machine shop buys a single server for its drawings and takes the HBA because it costs less than the RAID controller.",
         ["It works on the first day, and all 64 terabytes can be used. Nothing in the server says that the disks are unprotected. After the first dead disk 4 terabytes of drawings are missing, and the card hasn't failed at anything it was sold for.",
          "This buyer needs the PERC H965i with RAID 6. It leaves 56 terabytes and stands two dead disks. The other way out is protection done by the operating system above the same HBA, if somebody in the shop knows how to set it up and watch it. "
          "Either way a backup is still needed."],
         [item("card", "h965i", 1, "In place of the HBA."), item("above", "nothing", 1, "Nobody runs storage software here."), item("servers", "one", 1, "There is only this one."), item("disks", "sata", 16, "Large and cheap."),
          item("repair", "spare-raid", 1, "Covered by the repair contract.")],
         [("After one dead disk, HBA", "4 TB lost"), ("After one dead disk, RAID 6", "nothing lost"), ("Room for files", "56 TB and not 64")]),
]
