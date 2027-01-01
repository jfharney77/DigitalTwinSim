# DellLACPFallback

A twin of PowerSwitch LACP fallback. Its one idea: **A switch that opens one of two joined cables for a server too new to speak: after 15 silent seconds it makes an exception, so that the server can fetch the system that will speak.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellLACPFallback.md`](../product_specs/DellLACPFallback.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellLACPFallback        # backend :8385, frontend :5558
```

Trace endpoint: `GET /api/first-words` (7 steps, the last 5 of them the act, `first-words`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-door-chosen-once` (`#tour/one-door-chosen-once`); the beat before it, `after-fifteen`, carries the question.

## The act

The 40 servers, in servers. The rows add to the last column on every step.

| Step | Label | No way in | In by one cable | In by both cables | All servers |
|---|---|---|---|---|---|
| 2 | All 40 are turned on | 40 | 0 | 0 | 40 |
| 3 | One of the two is opened | 3 | 37 | 0 | 40 |
| 4 | 37 speak, and three still wait | 3 | 0 | 37 | 40 |
| 5 | A better number, and a cold start | 0 | 3 | 37 | 40 |
| 6 | All 40 speak | 0 | 0 | 40 | 40 |

Under the map the reader sets "Rule on the switch" (3 choices) and "A server keeps asking for" (5 choices) and "Servers with swapped cables" (5 choices). The page looks up one of 75 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- With fallback turned on the switch starts a timer, 15 seconds unless something else is set. If no LACP message has come by then, it makes one port of the group work by itself. [Dell, OS10: How to Use LACP PortChannel for a PXE Boot Client](https://www.dell.com/support/kbdoc/en-ai/000184053/dell-emc-networking-os10-lacp-link-aggregation-pxe-boot-servers), read 2026-12-30.
- The port with the lowest priority number is taken, and between equals the one with the lowest name. With the same name on both switches of a pair, it is the port on the switch with the lower system MAC address. [Dell, OS10: How to Use LACP PortChannel for a PXE Boot Client](https://www.dell.com/support/kbdoc/en-ai/000184053/dell-emc-networking-os10-lacp-link-aggregation-pxe-boot-servers), read 2026-12-30.
- The port is chosen only once. The timer doesn't start again until all the cables of the group have gone down and come up, usually through a cold start of the server. [Dell, OS10: How to Use LACP PortChannel for a PXE Boot Client](https://www.dell.com/support/kbdoc/en-ai/000184053/dell-emc-networking-os10-lacp-link-aggregation-pxe-boot-servers), read 2026-12-30.
- When LACP messages begin to arrive, the switch goes back to the ordinary rule by itself. [Dell, OS10: How to Use LACP PortChannel for a PXE Boot Client](https://www.dell.com/support/kbdoc/en-ai/000184053/dell-emc-networking-os10-lacp-link-aggregation-pxe-boot-servers), read 2026-12-30.
- From OS10 10.5.3.0 there is another function, LACP individual. A port that hears no LACP message works by itself, and this can be more than one port of the group. It can't be used together with fallback on the same group. [Dell, OS10: How to configure LACP Individual](https://www.dell.com/support/kbdoc/en-qa/000238082/dell-networking-os10-how-to-configure-lacp-individual), read 2026-12-30.
- Dell describes installations that fail for exactly this reason: the server's first network port is on the cable that the switch didn't open. Its advice is to swap the two cables. The article was last changed on January 9, 2026. [Dell, PowerFlex: ESXi deployments with OS10 switches may fail depending on the switch cabling](https://www.dell.com/support/kbdoc/ar-qa/000189241/powerflex-manager-esx-pna-deployments-with-os10-switches-may-fail-depending-on-the-switch-cabling), read 2026-12-30.
- LACP is short for Link Aggregation Control Protocol and PXE for Preboot execution environment, the way a server starts from the network. "When clients boot in PXE mode, they cannot send LACP PDUs and the switch does not enable the LACP PortChannel." [Dell, OS10: How to Use LACP PortChannel for a PXE Boot Client](https://www.dell.com/support/kbdoc/en-ai/000184053/dell-emc-networking-os10-lacp-link-aggregation-pxe-boot-servers), read 2026-12-31.

**Read elsewhere**

- In a pair of switches fallback has to be set on both. It should be used on an untagged VLAN, because a server starting from the network sends no tag. Adding a port with a lower priority number to the group makes the switch choose again. [OS10 Enterprise Edition User Guide 10.4.1.0, page 171, at a manuals site](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=171), read 2026-12-30.

**Worked out from those**

- 40 servers with two cables each are 80 cables. After 15 seconds 40 ports are open, one for each server, and for 37 servers it is the right one.

**Chosen for this example**

- 40 new servers, three of them with swapped cables, and that a new server goes on asking for 60 seconds. For LACP individual the panel uses the same waiting time, since Dell's article names none. The two customers on the use-case page are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's own article on failed installations was found. It confirms the wrong cable as a real cause and advises swapping the cables. The twin keeps the spec's way, a better number for the other port, and names Dell's way beside it.
- Whether a new number on a port that is already in the group makes the switch choose again is still not stated on the pages read. The step therefore includes a cold start, which does.
- How long a server keeps asking wasn't found for any Dell server. It is a knob in the panel, so the reader can see that less than 15 seconds of patience is too little.
- The spec asked whether the older function still has a use. Dell's articles call the newer one an alternative and don't say which to prefer. The twin offers both, and in its panel the newer one also lets in the servers with swapped cables.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story has the numbers of the spec
- the figures add to 40 on every step
- before the timer has run out nobody without a system is in
- waiting longer never helps a server with swapped cables
- whoever speaks uses both cables
- the open port of a swapped server is unused and the other shut

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
