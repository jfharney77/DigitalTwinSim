"""What the TPM module twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The servers in the story, and how many of their keys were written down.
SERVERS = 12
KEYS_SAVED = 8
#: The recovery key: groups of digits.
KEY_GROUPS, DIGITS_IN_A_GROUP = 16, 6
#: Minutes to read out one key, and hours to install one server anew.
MINUTES_A_KEY = 1
HOURS_ANEW = 4

_R760 = ("Dell PowerEdge R760 Installation and Service Manual, Upgrading the Trusted Platform Module",
         "https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/upgrading-the-trusted-platform-module?guid=guid-c90730a8-c19e-4e99-9042-bf7aec12490f&lang=en-us")
_FILM = ("Dell support film, How to install TPM on PowerEdge R750", "https://www.dell.com/support/contents/en-vc/videos/videoplayer/how-to-install-tpm-on-poweredge-r750/1700839778818070032")
_COPY = ("Dell EMC PowerEdge R640 manual, page 162, on ManualsLib", "https://www.manualslib.com/manual/3325648/Dell-0g8dw.html?page=162")
_SHOP = ("Dell Trusted Platform Module 2.0 V6", "https://www.dell.com/en-in/shop/dell-trusted-platform-module-20-v3/apd/461-aaiv/networking")
_PAGE_297 = ("Dell PowerEdge R760 Installation and Service Manual, page 297, on ManualOwl", "https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=297")
_DSA = ("Dell security advisory DSA-2025-232, TPM 2.0 firmware",
        "https://www.dell.com/support/kbdoc/000331010/dsa-2025-232-security-update-for-dell-poweredge-server-for-a-trusted-platform-module-tpm-2-0-firmware-vulnerability")
_PREPARE = ("Dell support, Prepare TPM enabled VMware ESXi host for hardware change to avoid purple screen", "https://www.dell.com/support/kbdoc/en-au/000318876/poweredge-vsphere-esxi-&")
_RECOVER = ("Dell support, How to recover the secure ESXi configuration", "https://www.dell.com/support/kbdoc/000220179")
_VMWARE = ("VMware vSphere 8.0 Security, recover the secure ESXi configuration",
           "https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-security/GUID-30DA8CC1-5D9F-4025-B5DB-6D592B6BD9B4.html")
_BITLOCKER = ("Dell support, BitLocker prompting for recovery key after motherboard replacement",
              "https://www.dell.com/support/kbdoc/en-au/000131541/bitlocker-prompting-for-recovery-key-after-motherboard-replacement")

FACTS = [
    from_dell("\"The TPM plug-in module is cryptographically bound to that particular system board after it is installed.\" The manual of the R760 says so, and the film on the R750 as well.", *_R760, "2026-12-30"),
    from_dell("\"Any attempt to remove an installed TPM plug-in module breaks the cryptographic binding, and the removed TPM cannot be installed on another system board.\"", *_FILM, "2026-12-30"),
    from_other("It can't go back on the old board either: \"the removed TPM cannot be reinstalled or installed on another system board\".", *_COPY, "2026-12-30"),
    from_other("\"The TPM Module must be replaced only while installing new system board.\" So a new board brings a new card with it.", *_PAGE_297, "2026-12-30"),
    from_dell("The card is held by a plastic rivet and by a screw, for which a security Torx bit comes with it.", *_FILM, "2026-12-30"),
    from_dell("Dell still lists the card, as Trusted Platform Module 2.0 V6, for the R660, R760, R7625, T560, XE9685L and many others. No price stands there.", *_SHOP, "2026-12-30"),
    from_dell("A security notice, last changed in April 2026, names a TPM 2.0 in the newer R670 and R770 as well. Whether it is a card with a screw there wasn't found.", *_DSA, "2026-12-30"),
    from_dell("From version 7.0 U2 on, VMware's ESXi seals its settings with the TPM. \"The configuration can only be accessed with the same TPM chip used initially.\" After a change of parts the server can "
              "stop with a purple screen. Dell names the processor and the clock battery as examples.", *_PREPARE, "2026-12-30"),
    from_dell("The recovery key has 16 groups of six digits and can be read out beforehand with one command. \"If the recovery key is not available, the only option is to reinstall ESXi.\"", *_PREPARE, "2026-12-30"),
    from_dell("After a new board or a new card the key is typed in at the start. Then one command saves the settings again.", *_RECOVER, "2026-12-30"),
    from_other("VMware names the same case: \"you replaced the motherboard or the TPM device, or both\". \"You must have the recovery key to recover the configuration.\"", *_VMWARE, "2026-12-30"),
    from_dell("Windows does the same with BitLocker: after a new board it asks for the recovery key. Dell advises suspending BitLocker before the change.", *_BITLOCKER, "2026-12-30"),
    worked_out("16 groups of six digits are 96 digits. For twelve servers, at a minute each, reading the keys out takes twelve minutes. Virtual machines on shared storage aren't touched, since only the server's own "
               "settings are sealed. That the new card holds the seal once the settings are saved again is concluded from the two articles."),
    illustrative("The twelve servers, the eight keys in the safe, one broken board a year, a minute for a key, ten minutes to type one in, four hours for a new installation, and the two customers."),
]

#: What was built differently from product_specs/DellTPMModule.md, and why.
CHANGES = [
    "The main sentence about the bond now comes from Dell's own manual of the R760, and not only from a copy of an older one.",
    "The spec drew disks with locks. With ESXi it is the server's settings that are sealed, so the map shows those, and the disks beside them are simply whole.",
    "A step about a thief was added before the story, so that the reader has seen what the card is good for.",
    "Dell's advice to look up the key before the change is in the articles. Whether a technician asks for it wasn't found, so the twin tells the owner to have it ready.",
    "Open: whether the servers of the newest generation still have a card with a screw. A security notice names a TPM in them, but no manual for them could be read.",
    "VMware's page, Dell's page on BitLocker and the manual page on ManualOwl came from stored copies without a date.",
]
