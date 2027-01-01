# DellSecureEnterpriseKeyManager

A twin of OpenManage Secure Enterprise Key Manager. Its one idea: **The keys to a server's drives kept on another machine: a stolen server asks at every cold start and is not answered, and neither is your own when the key server is still dark.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSecureEnterpriseKeyManager.md`](../product_specs/DellSecureEnterpriseKeyManager.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSecureEnterpriseKeyManager        # backend :8230, frontend :5403
```

Trace endpoint: `GET /api/ask` (7 steps, the last 5 of them the act, `ask`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-answers-in-the-garage` (`#tour/nobody-answers-in-the-garage`); the beat before it, `asks-every-morning`, carries the question.

## The act

The server's drives, in drives. The rows add to the last column on every step.

| Step | Label | Open | Locked | Drives in the server |
|---|---|---|---|---|
| 2 | It asks for its key, and gets it | 8 | 0 | 8 |
| 3 | In the garage nobody answers | 0 | 8 | 8 |
| 4 | Key server down, and a restart from the menu | 8 | 0 | 8 |
| 5 | Then the power fails | 0 | 8 | 8 |
| 6 | A spare key server answers | 8 | 0 | 8 |

Under the map the reader sets "Where the server is" (4 choices) and "How it starts" (2 choices) and "Where the key is kept" (2 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The key server makes a key for each storage controller. The iDRAC "fetches and provides that key to the storage controller on every host boot". [Dell iDRAC10 Security Configuration Guide, Secure Enterprise Key Manager security](https://www.dell.com/support/manuals/en-us/poweredge-r6715/idrac10_1.xx_scg/secure-enterprise-key-manager-sekm-security?guid=guid-5875ac0c-63ab-4ab8-b445-37abe4401bac&lang=en-us), read 2026-12-30.
- "Because the keys used to lock and unlock the SEDs are not stored on the server, attackers cannot access data even if they steal a server." [Dell iDRAC10 Security Configuration Guide, Secure Enterprise Key Manager security](https://www.dell.com/support/manuals/en-us/poweredge-r6715/idrac10_1.xx_scg/secure-enterprise-key-manager-sekm-security?guid=guid-5875ac0c-63ab-4ab8-b445-37abe4401bac&lang=en-us), read 2026-12-30.
- The key server is another firm's product that speaks KMIP, a common language for keys. [Dell iDRAC10 Security Configuration Guide, Secure Enterprise Key Manager security](https://www.dell.com/support/manuals/en-us/poweredge-r6715/idrac10_1.xx_scg/secure-enterprise-key-manager-sekm-security?guid=guid-5875ac0c-63ab-4ab8-b445-37abe4401bac&lang=en-us), read 2026-12-30.
- The drives "are only locked after power is lost". [Dell EMC PERC SED support FAQ](https://dl.dell.com/manuals/common/dell-emc-dfd-perc-sed-support-faq.pdf), read 2026-12-30.
- "PERC LKM protects against theft of drives." With this older way the RAID card keeps the key, so a server that is stolen whole can open its own drives. [Dell EMC PERC SED support FAQ](https://dl.dell.com/manuals/common/dell-emc-dfd-perc-sed-support-faq.pdf), read 2026-12-30.
- It needs a licence. With iDRAC10 the Enterprise and Datacenter licences include it, and with Core it is separate. [Dell support, Support for Integrated Dell Remote Access Controller 10 (iDRAC10)](https://www.dell.com/support/kbdoc/en-us/000348267), read 2026-12-30.
- On some iDRAC9 servers with a BOSS-N1 boot card the key is asked for before the network is ready after a power cut, and the boot drives stay locked. An iDRAC reset helps. [Dell support, SEKM Secured Drives behind BOSS-N1 do not unlock after AC Power cycle](https://www.dell.com/support/kbdoc/en-us/000335175/idrac-sekm-secured-drives-behind-boss-n1-do-not-unlock-after-ac-power-cycle?lang=en), read 2026-12-30.

**Read elsewhere**

- During a warm restart drives keep their power and stay open. "Only during a cold reboot will the drives lose power and become Foreign and Locked." [Enable OpenManage SEKM on Dell PowerEdge servers, deployment guide, on Thales's site](https://cpl.thalesgroup.com/sites/default/files/content/integration_guides/field_document/2023-01/servers-solution-resources-users-guide77.pdf), read 2026-12-30.
- One main key server and up to eight spare addresses can be entered. [Enable OpenManage SEKM on Dell PowerEdge servers, deployment guide, on Thales's site](https://cpl.thalesgroup.com/sites/default/files/content/integration_guides/field_document/2023-01/servers-solution-resources-users-guide77.pdf), read 2026-12-30.
- When no key comes, the card shows SEKM Failed. The iDRAC keeps trying by itself. If nothing has changed after five minutes, restart the server. [Enable OpenManage SEKM on Dell PowerEdge servers, deployment guide, on Thales's site](https://cpl.thalesgroup.com/sites/default/files/content/integration_guides/field_document/2023-01/servers-solution-resources-users-guide77.pdf), read 2026-12-30.
- A replaced RAID card gets a new key from the key server, opens the drives with the old one and locks them again with the new. [Enable OpenManage SEKM on Dell PowerEdge servers, deployment guide, on Thales's site](https://cpl.thalesgroup.com/sites/default/files/content/integration_guides/field_document/2023-01/servers-solution-resources-users-guide77.pdf), read 2026-12-30.

**Worked out from those**

- By the same rule, a server that was carried off without ever losing its power would still have its drives open.

**Chosen for this example**

- The server with eight drives behind one RAID card, the theft, and the order of the outages.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's question was about a warm restart. The tour's question has to come just before the step that makes the claim, which is the garage, so it asks what the thief can read.
- The comparison with a key kept in the server is a step of its own before the story starts, and a choice in the what-if panel.
- The rule about warm and cold starts is from a deployment guide of about 2022. Dell's FAQ on encrypting drives says the same in general. Nothing was found that says it for PERC 12 and 13 or for NVMe drives without a card, so check it there.
- No page read describes a key kept in the iDRAC itself, so that middle way is left out.
- No picture from Dell was found, so the page has none to compare with.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the steps read as the spec has them
- open drives lock only when their power stops
- a cold start opens them if and only if a key comes
- a key kept in the server opens for the thief
- an outage at home and a theft look alike to the drives
- the garage has no line to the office
- every what if answer says whether it is good for the owner

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
