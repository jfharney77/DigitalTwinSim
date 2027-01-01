"""What the PowerProtect Data Manager twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

HOUR_S = 3600
#: The stop in Dell's support article, as VMware's log gives it.
STUN_CASE_US = 59_022_933
#: "Up to five times" less delay, from Dell's own test.
GENTLER = 5
#: Invented for the story: slow seconds round a backup made VMware's way, and the stop on a quiet machine.
SLOW_S = {"quiet": 600, "busy": 900}
STILL_S = {"quiet": 1, "busy": round(STUN_CASE_US / 1_000_000)}
#: Versions of vSphere under which Dell's piece can work. 9.1 asks for release 20.1 of the software.
CARRIES_IT = {"8.0": True, "9.0": False, "9.1": True}
#: Pieces of the disk on the map, and how many change between two nights.
DISK_CELLS, CHANGED_CELLS = 40, 6

_PAPER = ("Dell, virtual machine protection using Transparent Snapshots",
          "https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-vmware-virtual-machine-protection-using-transparent-snapshots")
_H18884 = ("Dell white paper H18884, VMware VM protection using Transparent Snapshots",
           "https://www.delltechnologies.com/asset/en-bg/products/data-protection/industry-market/h18884-vmware-vm-protection-using-powerprotect-data-manager-transparent-snapshots.pdf")
_STUN = ("Dell support article 000215441, a machine loses its connection during backup",
         "https://www.dell.com/support/kbdoc/en-au/000215441/ppdm-snapshot-seem-to-disrupt-connection-to-the-machine")
_GUIDE = ("Dell PowerProtect Data Manager 20.1 Virtual Machine User Guide, protection mechanisms",
          "https://www.dell.com/support/manuals/en-al/powerprotect-software/pp-dm_20.1_vmware_vm_ug/data-mover-protection-mechanisms?guid=guid-62ac3cf7-9945-41e8-b712-faaf0dd6f2b5&lang=en-us")
_V9 = ("Dell support article 000357327, support for vSphere 9.0", "https://www.dell.com/support/kbdoc/en-us/000357327/ppdm-support-for")

FACTS = [
    from_dell("VMware's way \"pauses the execution of the VM\" to finish what is on its way to the disk. Transparent Snapshots track changes in the host and send only those to the store.",
              *_PAPER, "2026-12-30"),
    from_dell("\"Reduce VM latency by up to five times.\" Dell's own test of August 2021, with version 19.9.", *_PAPER, "2026-12-30"),
    from_dell("One support case: the log says \"vm was stunned for 59022933 us\", about 59 seconds, and the machine lost its connection. Dell calls the stop \"by design\" and advises "
              "Transparent Snapshots \"to prevent the stun during the backup\".", *_STUN, "2026-12-30"),
    from_dell("Transparent Snapshots are the default for simple backups of machines, and can also be chosen for backups that prepare a SQL Server database. For backups that prepare a program the "
              "default is VMware's way. Machines with fault tolerance or with raw disks also go VMware's way.", *_GUIDE, "2026-12-30"),
    from_dell("\"Whenever the data mover used changes from one type to the other, a full backup is automatically performed.\"", *_GUIDE, "2026-12-30"),
    from_dell("On vSphere 9.0 Transparent Snapshots are \"not available\". The software uses VMware's way \"even if the policy specifies\" the other, and starts with a full backup. For vSphere 9.1 "
              "support came back with version 20.1.", *_V9, "2026-12-30"),
    from_dell("The helper that copies, called VM Direct Engine, is built into the software and is enough for most uses of Transparent Snapshots. Preparing a SQL Server database works since version 19.14.",
              *_H18884, "2026-12-30"),
    worked_out("An hour has 3,600 seconds. In the busy case 59 are the stop from Dell's article and 900 are slow, which leaves 2,641. A fifth of 900 is 180, which takes Dell's \"up to five times\" at "
               "its word."),
    illustrative("The machine and its database, 600 or 900 slow seconds round a backup, 1 second of stop on a quiet machine, a disk of 40 pieces of which 6 change in a day, and the two customers "
                 "on the use-case page. That the 59-second case was a busy database is this twin's story; Dell's article doesn't say what the machine did."),
]

#: What was built differently from product_specs/DellPowerProtectDataManager.md, and why.
CHANGES = [
    "The spec feared that a database may not get Transparent Snapshots at all. Dell's guide says that they can be chosen for policies that prepare SQL Server, while VMware's way is the default "
    "there. The story's policy has them chosen, and the text says that somebody has to do it.",
    "The spec's question is about the upgrade, which comes after the signature step. The tour has to ask just before it, so the question is how something can be copied that never stops changing. The "
    "upgrade is the beat after.",
    "\"Practically eliminate\", which the spec quotes from an engineer, was on no page read today. Dell's article says \"prevent the stun\", and the white paper says \"reduce the adverse effects\". The twin "
    "counts no second as still, and says that this is Dell's account.",
    "The ledger of the last step equals that of the third, as the spec asks. The first backup after the change copies everything and runs longer; how much longer is on no page, so it is in the text only.",
    "Dell's two drawings are not shown: they were not looked at, so nothing could be outlined on them.",
]
