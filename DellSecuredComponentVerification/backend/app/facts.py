"""What the Secured Component Verification twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The server in the story: what is on its list, in the order the list is drawn. An invention.
PARTS: dict[str, int] = {"drives": 8, "memory": 16, "processors": 2, "cards": 2, "supplies": 2, "board": 3}
LISTED = sum(PARTS.values())

_ARTICLE = ("Dell InfoHub, Supply Chain Security: Secured Component Verification for PowerEdge",
            "https://www.dell.com/en-us/infohub/articles/dell-technologies-supply-chain-security-secured-component-verification-for-poweredge")
_RULES = ("SCV Application User Guide, Key guidelines and recommendations",
          "https://www.dell.com/support/manuals/en-us/secure-comp-verification/scv_ug_pub/key-guidelines-and-recommendations?guid=guid-be398731-68e5-4667-ade0-5f9236653f2d&lang=en-us")
_ABOUT = ("SCV Application User Guide, Secured Component Verification",
          "https://www.dell.com/support/manuals/en-us/secure-comp-verification/scv_ug_pub/secured-component-verification?guid=guid-8907c354-6566-4c7e-b64b-d181f06120f7&lang=en-us")
_SUPPORT = ("Dell support, How to Get Support for Secured Component Verification",
            "https://www.dell.com/support/kbdoc/en-vn/000190662/how-to-get-support-for-secured-component-verification")
_LICENCE = ("Dell support, Support for Integrated Dell Remote Access Controller 10 (iDRAC10)", "https://www.dell.com/support/kbdoc/en-us/000348267")
_OLD_GUIDE = ("Dell SCV 1.5 Reference Guide for Servers, a copy on a catalog site", "https://content.etilize.com/Additional-pdf1/1073531068.pdf")

FACTS = [
    from_dell("\"A cryptographic certificate is generated in the factory, capturing component data at the point of origin.\" It is signed by Dell and stored in the server's iDRAC.",
              *_ARTICLE, "2026-12-30"),
    from_dell("The result is \"either a perfect match, or a list of components not in compliance with those used at time of build\".", *_ARTICLE, "2026-12-30"),
    from_dell("Any component change after the server leaves the factory \"will show up as a mismatch in the resulting report\".", *_ARTICLE, "2026-12-30"),
    from_dell("\"Component changes are not supported with Secured Component Verification.\" Before asking for help, check whether you added memory or swapped a drive.", *_SUPPORT,
              "2026-12-30"),
    from_dell("The guide of November 2026 calls it an acceptance test: \"No hardware or firmware changes allowed before this test.\" Buy the licence for each server with the order. The "
              "TPM must be on, and only version 2.0 will do. Added and removed hardware is named in the mismatch summary.", *_RULES, "2026-12-30"),
    from_dell("On servers with iDRAC10, the Enterprise and Datacenter licences include this one. With the Core licence it is separate.", *_LICENCE, "2026-12-30"),
    from_dell("The program also checks Dell's signature on the list, and that the list belongs to this very machine.", *_ABOUT, "2026-12-30"),
    from_other("Parts on the list: mainboard, processors, memory, power supplies, drives, network cards, iDRAC, TPM and PCIe cards. The program runs on Linux and on a small "
               "Windows that starts from a stick.", *_OLD_GUIDE, "2026-12-30"),
    from_other("Parts that only trade places are reported when the program is started with --enforceorder.", *_OLD_GUIDE, "2026-12-30"),
    from_other("\"Current implementation supports direct ship customers and does not include VAR or Part Replacement scenarios.\" This is version 1.5, of 2022.", *_OLD_GUIDE,
               "2026-12-30"),
    worked_out("Two modules that trade places are counted here as two mismatches when the order is minded, one for each place. Dell does not say how it counts them."),
    from_dell("Chassis intrusion is a separate protection: the server can report that its lid was opened.",
              "Cyber Resilient Architecture 2.0 infographic",
              "https://www.delltechnologies.com/asset/de-de/products/servers/briefs-summaries/dell-emc-poweredge-cyber-resilient-architecture-2-0-infographic.pdf", "2026-12-31"),
    illustrative("The server with 33 listed parts, which of them change and when, and the repair log. The log is not part of Dell's product."),
]

#: What was built differently from product_specs/DellSecuredComponentVerification.md, and why.
CHANGES = [
    "The spec asked whether a later version can close a new list after a repair. The current guide, for version 2.11, and Dell's support page were read. Neither offers it, and the "
    "support page says component changes are not supported, so the year-old mismatch stands.",
    "A sixth step was added: the same report read beside a repair log. The spec only says that somebody has to keep one.",
    "The 33 parts are drawn as groups in one server and not as an open R770, and there is no picture from Dell, because its one drawing shows no machine.",
    "Dell's current list of covered parts was not found on the pages read. The one here is from the guide for version 1.5.",
]
