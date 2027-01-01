"""What the CloudLink twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The starts of one morning. Invented.
STARTS = 100
MOVED = 5

_POLICIES = ("CloudLink 8.3 Administration Guide, Key release policies",
             "https://www.dell.com/support/manuals/en-us/powerflex-rack-hw/cl_administrator_guide_8_3_x/cloudlink-key-release-policies?guid=guid-89975f48-ade7-4f88-b154-8ee89e7b4ef7&lang=en-us")
_MATRIX = ("CloudLink 8.3 Administration Guide, Key release policies matrix",
           "https://www.dell.com/support/manuals/en-us/powerflex-rack-hw/cl_administrator_guide_8_3_x/cloudlink-center-key-release-policies-matrix?guid=guid-8bbec25d-7e3e-49ac-a0ea-1259c6939a10&lang=en-us")
_CLONES = ("CloudLink 8.3 Administration Guide, Work with cloned machines",
           "https://www.dell.com/support/manuals/en-us/powerflex-rack-hw/cl_administrator_guide_8_3_x/work-with-cloned-machines-in-cloudlink-center?guid=guid-98fafac7-b24a-421e-8fca-f4d0f1528290&lang=en-us")
_START = ("CloudLink prestartup authorization", "https://www.dell.com/support/kbdoc/en-ng/000271859/cloudlink-prestartup-authorization")
_WHERE = ("Dell CloudLink, a recommended practice when implementing encryption key management",
          "https://www.dell.com/support/kbdoc/el-gr/000013705/deployment-kb-dell-emc-cloudlink-a-recommended-practice-when-implementing-encryption-key-management?lang=en")
_VERSIONS = ("PowerFlex: CloudLink 8.x support matrix", "https://www.dell.com/support/kbdoc/en-my/000320384/powerflex-cloudlink-8-x-support-matrix")
_CIPHER = ("Wikipedia, Distinguishing attack", "https://en.wikipedia.org/wiki/Distinguishing_attack")
_TODAY = "2026-12-30"

FACTS = [
    from_dell("To get its key by itself a machine must meet a key release policy, call from an address in an approved network, belong to an approved location, and not have been removed "
              "before. The rules are set for a group of machines.", *_POLICIES, _TODAY),
    from_dell("\"CloudLink Center automatically releases keys if the IP address of a machine is on an approved network.\" From any other address it goes into the pending state. Where a "
              "machine runs is checked again from time to time, if the group has approved locations.", *_MATRIX, _TODAY),
    from_dell("A machine whose system disk is encrypted starts by itself only if CloudLink knows it, it \"can connect to it\", and it meets the rules. Otherwise \"you must explicitly accept "
              "the machine before startup is allowed to continue\". This is in the Enterprise and Azure editions.", *_START, _TODAY),
    from_dell("A copy of a registered machine is made to wait even when it can connect, \"because the default key release policy does not enable CloudLink Center to release keys to a clone\". "
              "That can be changed.", *_CLONES, _TODAY),
    from_dell("At least one key server should stand outside, on disks that are not encrypted. \"Clusters will not return to service if KMS is internal on both clusters, and both clusters are "
              "lost simultaneously.\"", *_WHERE, _TODAY),
    from_dell("CloudLink can also keep the keys for VMware's own encryption and for the drives of PowerFlex.", *_WHERE, "2026-12-28"),
    from_dell("The newest version listed is 8.3, for PowerFlex 5.1. PowerFlex is Dell's storage made from ordinary servers.", *_VERSIONS, _TODAY),
    worked_out("99 and 1 are 100 starts, 95 and 5 are 100 starts."),
    from_other("Modern ciphers are made so that nobody can tell the encrypted data from random data.", *_CIPHER, "2026-12-31"),
    illustrative("The 100 starts, the thief, the five machines that moved, and the two firms on the use-case page."),
]

#: What was built differently from product_specs/DellCloudLink.md, and why.
CHANGES = [
    "One step is new. Dell's guide has a chapter on copies, and it settles the spec's open question: a copy started inside the approved network waits for a person as well, unless somebody has "
    "changed that rule.",
    "The tour's main beat stands on the five machines with new addresses, and not on the thief, because that is where its question is answered.",
    "Whether machines that are already running notice when CloudLink is away was not found, so the twin says nothing about it.",
    "Whether CloudLink is sold alone was not found either. Dell's pages for version 8.3 list it with PowerFlex.",
]
