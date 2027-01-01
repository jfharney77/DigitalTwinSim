"""What the Prepare to Remove twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The writes in the story, and those that haven't reached the drive.
WRITES = 1000
ON_THEIR_WAY = 100

_GUIDE8 = ("Dell iDRAC8 user's guide, page 213, at a manuals site", "https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=213")
_MATRIX = ("Dell, iDRAC Service Module Unified Support Matrix, iSM 6.x",
           "https://www.dell.com/support/kbdoc/en-us/000358329/idrac-service-module-unified-support-matrix-ism-6-x-x-x")
_ISM = ("Dell, iDRAC Service Module 3.4 User's Guide", "https://dl.dell.com/topicspdf/idrac-service-module-v34_Users-Guide_en-us.pdf")
_VIDEO = ("Dell, Prepare to remove an NVMe device using iDRAC Service Module 3.6",
          "https://www.dell.com/support/contents/en-in/videos/videoplayer/prepare-to-remove-an-nvme-device-using-idrac-service-module-36/1704728785576715276")
_HOTPLUG = ("Dell, NVMe Hot-Plug Challenges and Industry Adoption", "https://dl.dell.com/manuals/common/DfD_-_NVMe_Hot-Plug_Challenges_and_Industry_Adoption.pdf")
_LINUX = ("Dell, NVMe surprise removal on PowerEdge servers running Linux",
          "https://dl.dell.com/manuals/common/NVMe_surprise_removal_on_Dell_EMC_PowerEdge_servers_running_Linux_operating_systems_whitepaper_en-us.pdf")
_VMWARE = ("Broadcom Knowledge Base, article 78297", "https://knowledge.broadcom.com/external/article?legacyId=78297")
_LOG = ("Dell, PowerEdge XE9780, XE9785: event on hot removal of NVMe drives", "https://www.dell.com/support/kbdoc/en-au/000375913/poweredge--xe9780---&")
_WRITE = ("Linux manual page, write(2)", "https://man7.org/linux/man-pages/man2/write.2.html")
_LEDS = ("Dell, PowerEdge: The meaning of LEDs on HDDs",
         "https://www.dell.com/support/kbdoc/en-us/000413096/poweredge-what-is-the-meaning-of-leds-on-physical-drives-pd?lang=en")

FACTS = [
    from_other("Dell's guide to the iDRAC8: \"To prevent data loss, you must use the Prepare to Remove operation before physically removing a device.\" It stops what is going on with the drive and makes "
               "its lamps blink. Then the drive may be pulled while the server runs.", *_GUIDE8, "2026-12-30"),
    from_other("The iDRAC Service Module, a helper program, has to be installed and running. The operation runs at once, and it can't be chosen while other jobs are waiting. Drives that are cards in a "
               "slot are left out.", *_GUIDE8, "2026-12-30"),
    from_dell("The current helper, version 6, still has the function on the 17th generation of PowerEdge servers, with Windows, Linux and VMware ESXi.", *_MATRIX, "2026-12-30"),
    from_dell("All activity on the drive must be stopped to prevent data loss. The operation itself stops the background activity.", *_ISM, "2026-12-30"),
    from_dell("The operation checks whether the drive is idle. It fails if the drive is busy, and a drive that holds the operating system is refused. The answer is written in the server's log.",
              *_VIDEO, "2026-12-30"),
    from_dell("Behind a SAS or SATA disk is a controller that stays in the server when the disk is pulled. A fast drive, called NVMe, has its controller on board, so it goes along with the drive. Pulling "
              "a drive that the system runs from is likely to bring the system down.", *_HOTPLUG, "2026-12-30"),
    from_dell("Pulling a drive that is in use, without telling Linux first, may lose data. The paper is from the time of Red Hat Enterprise Linux 8.2.", *_LINUX, "2026-12-30"),
    from_other("With VMware ESXi the machines on the drive are turned off, its store is unmounted and the drive is detached before it is pulled. Pulling without this is supported only as a precaution "
               "against a mistake, and only with nothing being read or written.", *_VMWARE, "2026-12-30"),
    from_dell("On the XE9780 and XE9785 an entry may appear in the log when a drive is removed. Dell says that it can be ignored.", *_LOG, "2026-12-30"),
    worked_out("Of 1,000 writes 900 are on the drive and 100 are still in the server's memory. Pull the drive now, and one in ten is lost."),
    from_other("On Linux, a write that is reported as done \"does not make any guarantee that data has been committed to disk\". Those are the writes counted here. To be sure, a program has to ask for it with a second call, "
               "and that call reports an error if the data didn't arrive.", *_WRITE, "2026-12-31"),
    from_dell("A drive has two lamps. The left one shows traffic. The right one shows the drive's state, and blinks green twice a second when the drive is made ready for removal.", *_LEDS, "2026-12-31"),
    illustrative("The 1,000 writes, the 100 on their way and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellNVMePrepareToRemove.md, and why.
CHANGES = [
    "The spec has the helper wait for the last writes. Dell's video and guide say more: the programs that use the drive have to be stopped first, and the request fails if the drive is busy or holds "
    "the operating system. So in the twin the program is stopped, the last writes land, and only then the button is pressed.",
    "The spec asked whether the helper is still needed with the iDRAC10. Dell's table for helper version 6 lists the function for the 17th generation of servers, which has the iDRAC10. The chapter "
    "in the iDRAC10's own guide couldn't be read.",
    "The spec asked what a sudden removal does under Linux today. Dell's paper on it opened this time and says that data may be lost if the drive is in use, but it covers systems of 2020.",
    "The lost writes are those that the system had already called done while they were in memory, and the text says so.",
    "The map draws an older disk behind a controller card as a comparison. No figure is attached to it.",
]
