"""What the Secure Enterprise Key Manager twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The most spare key-server addresses one server can be given.
MOST_SPARES = 8
#: Minutes to wait for the exchange to repair itself before a restart is tried.
WAIT_MIN = 5
#: The server in the story.
DRIVES = 8

_GUIDE10 = ("Dell iDRAC10 Security Configuration Guide, Secure Enterprise Key Manager security",
            "https://www.dell.com/support/manuals/en-us/poweredge-r6715/idrac10_1.xx_scg/secure-enterprise-key-manager-sekm-security?guid=guid-5875ac0c-63ab-4ab8-b445-37abe4401bac&lang=en-us")
_FAQ = ("Dell EMC PERC SED support FAQ", "https://dl.dell.com/manuals/common/dell-emc-dfd-perc-sed-support-faq.pdf")
_DEPLOY = ("Enable OpenManage SEKM on Dell PowerEdge servers, deployment guide, on Thales's site",
           "https://cpl.thalesgroup.com/sites/default/files/content/integration_guides/field_document/2023-01/servers-solution-resources-users-guide77.pdf")
_LICENCE = ("Dell support, Support for Integrated Dell Remote Access Controller 10 (iDRAC10)", "https://www.dell.com/support/kbdoc/en-us/000348267")
_BOSS = ("Dell support, SEKM Secured Drives behind BOSS-N1 do not unlock after AC Power cycle",
         "https://www.dell.com/support/kbdoc/en-us/000335175/idrac-sekm-secured-drives-behind-boss-n1-do-not-unlock-after-ac-power-cycle?lang=en")

FACTS = [
    from_dell("The key server makes a key for each storage controller. The iDRAC \"fetches and provides that key to the storage controller on every host boot\".", *_GUIDE10, "2026-12-30"),
    from_dell("\"Because the keys used to lock and unlock the SEDs are not stored on the server, attackers cannot access data even if they steal a server.\"", *_GUIDE10, "2026-12-30"),
    from_dell("The key server is another firm's product that speaks KMIP, a common language for keys.", *_GUIDE10, "2026-12-30"),
    from_dell("The drives \"are only locked after power is lost\".", *_FAQ, "2026-12-30"),
    from_dell("\"PERC LKM protects against theft of drives.\" With this older way the RAID card keeps the key, so a server that is stolen whole can open its own drives.", *_FAQ, "2026-12-30"),
    from_other("During a warm restart drives keep their power and stay open. \"Only during a cold reboot will the drives lose power and become Foreign and Locked.\"", *_DEPLOY, "2026-12-30"),
    from_other("One main key server and up to eight spare addresses can be entered.", *_DEPLOY, "2026-12-30"),
    from_other("When no key comes, the card shows SEKM Failed. The iDRAC keeps trying by itself. If nothing has changed after five minutes, restart the server.", *_DEPLOY, "2026-12-30"),
    from_other("A replaced RAID card gets a new key from the key server, opens the drives with the old one and locks them again with the new.", *_DEPLOY, "2026-12-30"),
    from_dell("It needs a licence. With iDRAC10 the Enterprise and Datacenter licences include it, and with Core it is separate.", *_LICENCE, "2026-12-30"),
    from_dell("On some iDRAC9 servers with a BOSS-N1 boot card the key is asked for before the network is ready after a power cut, and the boot drives stay locked. An iDRAC reset helps.",
              *_BOSS, "2026-12-30"),
    worked_out("By the same rule, a server that was carried off without ever losing its power would still have its drives open."),
    illustrative("The server with eight drives behind one RAID card, the theft, and the order of the outages."),
]

#: What was built differently from product_specs/DellSecureEnterpriseKeyManager.md, and why.
CHANGES = [
    "The spec's question was about a warm restart. The tour's question has to come just before the step that makes the claim, which is the garage, so it asks what the thief can read.",
    "The comparison with a key kept in the server is a step of its own before the story starts, and a choice in the what-if panel.",
    "The rule about warm and cold starts is from a deployment guide of about 2022. Dell's FAQ on encrypting drives says the same in general. Nothing was found that says it for PERC 12 and 13 "
    "or for NVMe drives without a card, so check it there.",
    "No page read describes a key kept in the iDRAC itself, so that middle way is left out.",
    "No picture from Dell was found, so the page has none to compare with.",
]
