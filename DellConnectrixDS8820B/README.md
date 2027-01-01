# DellConnectrixDS8820B

A twin of Connectrix DS-8820B. Its one idea: **A 128G Fibre Channel switch whose optics speak three speeds each: the newest reach back to 32G and leave a 16G server dark, so the part in each port has to match what is at the other end.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellConnectrixDS8820B.md`](../product_specs/DellConnectrixDS8820B.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellConnectrixDS8820B        # backend :8245, frontend :5418
```

Trace endpoint: `GET /api/negotiate` (8 steps, the last 5 of them the act, `negotiate`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `three-speeds-back-no-further` (`#tour/three-speeds-back-no-further`); the beat before it, `older-everywhere`, carries the question.

## The act

What the 48 cables run at, in cables. The rows add to the last column on every step.

| Step | Label | At 128G | At 64G | At 32G | At 16G | Dark | All cables |
|---|---|---|---|---|---|---|---|
| 3 | The 64G optic everywhere | 0 | 24 | 16 | 8 | 0 | 48 |
| 4 | The 128G optic everywhere | 8 | 16 | 16 | 0 | 8 | 48 |
| 5 | Eight of the older optic go back | 8 | 16 | 16 | 8 | 0 | 48 |
| 6 | The old servers are replaced | 16 | 16 | 16 | 0 | 0 | 48 |
| 7 | A slower server reads from fast storage | 16 | 16 | 16 | 0 | 0 | 48 |

Under the map the reader sets "Storage ports at 128G" (4 choices) and "Servers with 16G cards" (5 choices) and "Optics" (3 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 56 ports in one rack unit. It starts with 24, and four steps of 8 can be added. Ports sense 128G, 64G, 32G and 16G by themselves, depending on the optic installed. [Connectrix B-Series DS-8820B spec sheet](https://www.delltechnologies.com/asset/en-my/products/storage/technical-support/connectrix-b-series-ds-8820b-spec-sheet.pdf), read 2026-12-30.
- Dell lists two optics: 128G for short distances, and 64G for short, long and extra long ones. [Connectrix B-Series DS-8820B spec sheet](https://www.delltechnologies.com/asset/en-my/products/storage/technical-support/connectrix-b-series-ds-8820b-spec-sheet.pdf), read 2026-12-30.
- 262 W with 28 of the 128G optics and 336 W with 56, both at half traffic. At most 478 W. Two supplies that back each other up. [Connectrix B-Series DS-8820B spec sheet](https://www.delltechnologies.com/asset/en-my/products/storage/technical-support/connectrix-b-series-ds-8820b-spec-sheet.pdf), read 2026-12-30.
- One rack unit, 24 ports and up to 56, up to 128 Gb/s. [Dell, Connectrix switches](https://www.dell.com/en-us/lp/dt/storage-connectrix-switches), read 2026-12-30.

**Read elsewhere**

- "A 128G optical transceiver can autonegotiate to 128G, 64G, or 32G." "A 64G optical transceiver can autonegotiate to 64G, 32G, or 16G." The link runs at the highest speed that the optics at both ends can agree on. [Broadcom TechDocs, Brocade G820 device overview](https://techdocs.broadcom.com/us/en/fibre-channel-networking/switches/g820-switch/1-0/device-overview-g820.html), read 2026-12-30.
- The Brocade G820 has the same 56 ports, the same steps of 8 and the same power figures as Dell's sheet gives for the DS-8820B. [Broadcom, Brocade G820 Switch Product Brief](https://docs.broadcom.com/doc/G820-Switch-PB), read 2026-12-30.
- When the speeds don't match, "Switch shows no_sync for the port" and "replacing SFP does not resolve the problem". The rest of the article needs a sign-in. [NetApp Knowledge Base, Brocade Switch reports No_Sync due to mismatch speeds](https://kb.netapp.com/on-prem/Switches/Broadcom-KBs/Brocade_Switch_reports_No_Sync_due_to_mismatch_speeds), read 2026-12-30.
- 64G Fibre Channel cards, switches and optics also work with 32G and 16G equipment: their own speed and the two before it. [Marvell, the tasting notes for 64G Fibre Channel](https://www.marvell.com/blogs/the-tasting-notes-for-64g-fibre-channel.html), read 2026-12-31.

**Worked out from those**

- The DS-8820B is taken to be Dell's name for the Brocade G820, because size, ports, steps and power are the same. Dell's sheet does not say it.
- 8 + 16 + 16 + 8 is 48 cables: the first 24 ports and three of the four steps of 8. Every speed is the highest one found in both lists.

**Chosen for this example**

- The 48 cables and what hangs on them, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether Dell sells the 64G optic for this switch. Dell's spec sheet lists it, in three reaches, and lists the 128G one for short distances only. The options say so.
- The spec asked whether a dark port says why. A NetApp article says that the port shows "no_sync" and that a new optic doesn't help, so the step names that message. It was not seen on a DS-8820B itself.
- Still open: Dell's support list, which says whether a server with a 16G card is allowed on this switch. The spec sheet names 16G only as a speed the ports sense.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the cables are the total on every step
- the optics know what broadcom says they know
- every speed is the highest both ends know
- no optic reaches more than two generations back
- the five steps count as the spec says
- changing one optic changes one cable

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
