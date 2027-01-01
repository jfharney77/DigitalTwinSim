"""What the Virtual Storage Integrator twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The shelf of the example, in terabytes. Invented.
SHELF_TB = 20
WRITTEN_TB = 12
DELETED_TB = 4
WINDOWS_TB = 1
#: VMware's standard setting, at its slow end, in megabytes a second.
SLOW_MB_S = 25
QUICK_MB_S = 50

_GUIDE = ("Dell VSI for VMware vSphere Client 10.6, Product Guide, contents",
          "https://www.dell.com/support/manuals/en-us/vsi-for-vmware-vsphere-web-client/vsi_pub_product_guide_10_6/introduction")
_OLD = ("Dell EMC VSI for VMware vSphere Web Client 7.4, Product Guide", "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu90063.pdf")
_SUPPORT = ("Dell support, VSI for VMware vSphere Web Client", "https://www.dell.com/support/product-details/en-mg/product/vsi-for-vmware-vsphere-web-client/resources/articles")
_POST = ("Dell developer blog, VSI 10.0 and PowerStore", "https://dell.com/community/en/conversations/developer-blog/powerstore-dell-virtual-storage-integrator-100-vsi/647fa042f4ccf8a8de53ffd8")
_PAPER = ("Dell PowerMax and VMware VAAI white paper", "https://delltechnologies.com/asset/en-us/solutions/infrastructure-solutions/technical-support/h8115-powermax-vmware-vaai-wp.pdf")
_RATE = ("VMware vSphere 8, Space Reclamation Requests from VMFS Datastores",
         "https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-storage/GUID-BC1A172C-E649-4812-B8B2-A9E45AC97051.html")
_GUEST = ("VMware vSphere 8, Space Reclamation Requests from Guest Operating Systems",
          "https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-storage/GUID-5E1396BE-6EA8-4A6B-A458-FC9718E2C55B.html")

FACTS = [
    from_dell("A plug-in for VMware's own management screen. The newest version Dell lists is 10.11.1.0. Security updates for it are dated August and November 2026.", *_SUPPORT, "2026-12-30"),
    from_dell("Version 10.6 has chapters for PowerFlex, PowerMax, PowerStore, Unity and XtremIO, one called Space Reclamation on Datastores and one on managing storage access.", *_GUIDE, "2026-12-30"),
    from_dell("Version 10.0 runs \"space reclamation tasks\" on PowerStore from inside VMware. The plug-in is a small virtual machine of its own.", *_POST, "2026-12-30"),
    from_dell("A task can run now, daily, weekly or monthly, one for each volume. Several at once are \"not recommended because it causes heavy I/O operations\". Read in the guide "
              "for version 7.4, from 2018; the text of the same chapter for version 10 could not be read.", *_OLD, "2026-12-30"),
    from_dell("In the same old guide the storage administrator can set how much space one user may take, on one family of arrays.", *_OLD, "2026-12-30"),
    from_other("VMware gives space back by itself on its newer volumes (VMFS 6). The standard setting, called low, does 25 to 50 MB a second.", *_RATE, "2026-12-30"),
    from_other("Many systems inside a virtual machine can pass their own deletions on, if the machine's disk is a thin one, which takes space only as it is filled.", *_GUEST, "2026-12-30"),
    from_dell("\"Windows automatically issues UNMAP\", but for thick virtual disks it is \"not supported\". On PowerMax VMware's standard speed is 26 MB a second.", *_PAPER, "2026-12-30"),
    worked_out("4 TB at 25 MB a second take 160,000 seconds, which is 44 hours. After 24 hours 2.16 TB have come back and 1.84 have not. 8 + 1.84 + 10.16 = 20."),
    from_dell("In the same old guide the person who looks after an array keeps the credentials for it, and gives other users the right to read or to change, or refuses it.", *_OLD, "2026-12-31"),
    illustrative("The shelf of 20 TB, what is written and deleted on it, and that the plug-in is done the same evening. No speed for it was found."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellVirtualStorageIntegrator.md, and why.
CHANGES = [
    "The spec says that VMware never hears what Windows deletes. VMware's and Dell's pages say that it does when the virtual disk is thin. Step 5 therefore happens on a thick disk, where they say it does not, "
    "and a thin disk is named as the cure.",
    "The schedule by day, week and month was read only in the guide for version 7.4. Version 10 has the chapter, but its text could not be read, and the twin says so.",
    "No page gives a speed for the plug-in, so \"the same evening\" is an example and marked as one.",
]
