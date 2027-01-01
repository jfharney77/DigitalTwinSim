# DellSecuredComponentVerification

A twin of Secured Component Verification. Its one idea: **A signed list of a server's parts, closed at the factory and compared on arrival: it proves the journey changed nothing, and a year later it cannot tell a thief from your own technician.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSecuredComponentVerification.md`](../product_specs/DellSecuredComponentVerification.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSecuredComponentVerification        # backend :8225, frontend :5398
```

Trace endpoint: `GET /api/compare` (8 steps, the last 6 of them the act, `compare`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-list-was-closed-at-the-factory` (`#tour/the-list-was-closed-at-the-factory`); the beat before it, `one-was-swapped`, carries the question.

## The act

The parts on the list, in parts. The rows add to the last column on every step.

| Step | Label | Match the list | Do not match | Not compared | Lines on the signed list |
|---|---|---|---|---|---|
| 2 | Listed and signed at the factory | 33 | 0 | 0 | 33 |
| 3 | In your loading bay, and nobody knows | 0 | 0 | 33 | 33 |
| 4 | The check is run | 33 | 0 | 0 | 33 |
| 5 | Another story: one module was swapped | 32 | 1 | 0 | 33 |
| 6 | A year on, after three repairs | 30 | 3 | 0 | 33 |
| 7 | Read it beside a repair log | 30 | 3 | 0 | 33 |

Under the map the reader sets "Parts changed" (6 choices) and "Changed by" (3 choices) and "Two memory modules" (3 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "A cryptographic certificate is generated in the factory, capturing component data at the point of origin." It is signed by Dell and stored in the server's iDRAC. [Dell InfoHub, Supply Chain Security: Secured Component Verification for PowerEdge](https://www.dell.com/en-us/infohub/articles/dell-technologies-supply-chain-security-secured-component-verification-for-poweredge), read 2026-12-30.
- The result is "either a perfect match, or a list of components not in compliance with those used at time of build". [Dell InfoHub, Supply Chain Security: Secured Component Verification for PowerEdge](https://www.dell.com/en-us/infohub/articles/dell-technologies-supply-chain-security-secured-component-verification-for-poweredge), read 2026-12-30.
- Any component change after the server leaves the factory "will show up as a mismatch in the resulting report". [Dell InfoHub, Supply Chain Security: Secured Component Verification for PowerEdge](https://www.dell.com/en-us/infohub/articles/dell-technologies-supply-chain-security-secured-component-verification-for-poweredge), read 2026-12-30.
- "Component changes are not supported with Secured Component Verification." Before asking for help, check whether you added memory or swapped a drive. [Dell support, How to Get Support for Secured Component Verification](https://www.dell.com/support/kbdoc/en-vn/000190662/how-to-get-support-for-secured-component-verification), read 2026-12-30.
- The guide of November 2026 calls it an acceptance test: "No hardware or firmware changes allowed before this test." Buy the licence for each server with the order. The TPM must be on, and only version 2.0 will do. Added and removed hardware is named in the mismatch summary. [SCV Application User Guide, Key guidelines and recommendations](https://www.dell.com/support/manuals/en-us/secure-comp-verification/scv_ug_pub/key-guidelines-and-recommendations?guid=guid-be398731-68e5-4667-ade0-5f9236653f2d&lang=en-us), read 2026-12-30.
- On servers with iDRAC10, the Enterprise and Datacenter licences include this one. With the Core licence it is separate. [Dell support, Support for Integrated Dell Remote Access Controller 10 (iDRAC10)](https://www.dell.com/support/kbdoc/en-us/000348267), read 2026-12-30.
- The program also checks Dell's signature on the list, and that the list belongs to this very machine. [SCV Application User Guide, Secured Component Verification](https://www.dell.com/support/manuals/en-us/secure-comp-verification/scv_ug_pub/secured-component-verification?guid=guid-8907c354-6566-4c7e-b64b-d181f06120f7&lang=en-us), read 2026-12-30.
- Chassis intrusion is a separate protection: the server can report that its lid was opened. [Cyber Resilient Architecture 2.0 infographic](https://www.delltechnologies.com/asset/de-de/products/servers/briefs-summaries/dell-emc-poweredge-cyber-resilient-architecture-2-0-infographic.pdf), read 2026-12-31.

**Read elsewhere**

- Parts on the list: mainboard, processors, memory, power supplies, drives, network cards, iDRAC, TPM and PCIe cards. The program runs on Linux and on a small Windows that starts from a stick. [Dell SCV 1.5 Reference Guide for Servers, a copy on a catalog site](https://content.etilize.com/Additional-pdf1/1073531068.pdf), read 2026-12-30.
- Parts that only trade places are reported when the program is started with --enforceorder. [Dell SCV 1.5 Reference Guide for Servers, a copy on a catalog site](https://content.etilize.com/Additional-pdf1/1073531068.pdf), read 2026-12-30.
- "Current implementation supports direct ship customers and does not include VAR or Part Replacement scenarios." This is version 1.5, of 2022. [Dell SCV 1.5 Reference Guide for Servers, a copy on a catalog site](https://content.etilize.com/Additional-pdf1/1073531068.pdf), read 2026-12-30.

**Worked out from those**

- Two modules that trade places are counted here as two mismatches when the order is minded, one for each place. Dell does not say how it counts them.

**Chosen for this example**

- The server with 33 listed parts, which of them change and when, and the repair log. The log is not part of Dell's product.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether a later version can close a new list after a repair. The current guide, for version 2.11, and Dell's support page were read. Neither offers it, and the support page says component changes are not supported, so the year-old mismatch stands.
- A sixth step was added: the same report read beside a repair log. The spec only says that somebody has to keep one.
- The 33 parts are drawn as groups in one server and not as an open R770, and there is no picture from Dell, because its one drawing shows no machine.
- Dell's current list of covered parts was not found on the pages read. The one here is from the guide for version 1.5.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the steps read as the spec has them
- the signed list never changes
- the changed parts are the ones the story names
- what is drawn in the server is what the list says
- who changed a part never changes a number
- two modules that trade places match unless the order is minded

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
