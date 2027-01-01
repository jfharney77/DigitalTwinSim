# DellNICPartitioning

A twin of PowerEdge NIC partitioning. Its one idea: **One network port that shows a server four, each with a share that nobody can take from it: the shares hold for what the server sends, and a guest moved in from another server still pushes its disks aside.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellNICPartitioning.md`](../product_specs/DellNICPartitioning.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellNICPartitioning        # backend :8416, frontend :5589
```

Trace endpoint: `GET /api/four-lanes` (8 steps, the last 6 of them the act, `four-lanes`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `no-gate-on-the-way-in` (`#tour/no-gate-on-the-way-in`); the beat before it, `all-at-once`, carries the question.

## The act

One direction of the cable, in Gb/s. The rows add to the last column on every step.

| Step | Label | The move | The three others | Unused | What one direction carries |
|---|---|---|---|---|---|
| 2 | Undivided, and a guest moves away | 9 | 1 | 0 | 10 |
| 3 | Four lanes, and nobody may pass 25% | 2.5 | 3 | 4.5 | 10 |
| 4 | A quarter for sure, and no upper limit | 7 | 3 | 0 | 10 |
| 5 | All four want everything | 2.5 | 7.5 | 0 | 10 |
| 6 | The same rules, and a guest comes in | 9 | 1 | 0 | 10 |
| 7 | A gate at the other end | 5 | 3 | 2 | 10 |

Under the map the reader sets "What happens" (3 choices) and "On our card" (4 choices) and "At the switch, a move may have" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- One port of the card is divided into several functions, which Dell calls partitions, and the operating system sees each as a network card of its own. [Dell article 000202342, Intel X710 NIC partitioning, bandwidth configuration](https://www.dell.com/support/kbdoc/en-py/000202342/intel-x710?lang=en), read 2026-12-30.
- On the Intel X710 each partition has a guaranteed share, the "guaranteed minimum data transmission bandwidth". With four partitions each can be 1 to 97%, and together they have to make 100. [Dell article 000202342, Intel X710 NIC partitioning, bandwidth configuration](https://www.dell.com/support/kbdoc/en-py/000202342/intel-x710?lang=en), read 2027-01-01.
- Its upper limit is "the maximum transmit bandwidth allocated to the partition". The upper limits don't have to add to anything. The article was last changed on May 20, 2025. [Dell article 000202342, Intel X710 NIC partitioning, bandwidth configuration](https://www.dell.com/support/kbdoc/en-py/000202342/intel-x710?lang=en), read 2027-01-01.
- "A partition's Relative Bandwidth Weight and Maximum Bandwidth values affect only its send/transmit/outgoing traffic." What comes in is left to the switch port at the other end. [Dell, NIC partitioning on the Broadcom 57712-k, frequently asked questions](https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Broadcom-57712-k-FAQ.pdf), read 2027-01-01.
- On that older card the upper limit is 25% for each partition unless somebody changes it. A share that nobody uses goes to the others, as far as their upper limits allow. [Dell, NIC partitioning on the Broadcom 57712-k, frequently asked questions](https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Broadcom-57712-k-FAQ.pdf), read 2027-01-01.
- A second Dell paper, on another family of cards, says it in its table: "Bandwidth allocation for TX traffic only". TX is short for what is sent. [Dell paper, NIC partitioning and VMware switches on the QLogic BCM57800 family](https://dl.dell.com/manuals/common/dell-emc-npar-vmware-switch-qlogic-bcm-57800.pdf), read 2027-01-01.
- Two partitions of one port must not be joined into a team, since both hang on the same cable. Dell doesn't support it. [Dell article 000179202, a common partition and teaming mistake](https://www.dell.com/support/kbdoc/en-id/000179202/what-is-a-common-network-partition-and-teaming-mode-mistake-that-may-result-in-unexpected-network-issues), read 2026-12-30.
- Cables can't be bundled with the switch by LACP while the card is partitioned. The Intel XXV710 and the ConnectX-4 Lx can't be partitioned. [Dell Info Hub, PowerEdge MX platform NPAR](https://www.dell.com/en-us/infohub/articles/dell-technologies-poweredge-mx-platform-npar), read 2026-12-30.
- Dell also sells a newer kind, Advanced NPAR, with up to four partitions on a port, on one Broadcom 57504 card for its MX chassis. The page doesn't say which direction is limited. [Dell Info Hub, Advanced NPAR questions and answers](https://www.dell.com/en-us/infohub/articles/advanced-npar-faqs), read 2027-01-01.

**Worked out from those**

- Four shares of 25% are 2.5 Gb/s each. Three kinds that want 1 Gb/s each leave 7 of the 10 to the move, or 4.5 unused if the move may not pass 2.5. A move at 2.5 Gb/s takes 3.6 times as long as one at 9.

**Chosen for this example**

- A port of 10 Gb/s, the three small kinds wanting 1 Gb/s each, and a move that takes whatever it gets. On an undivided port the line is shared by streams, and the move has 27 of them for each single stream of the others. That is how it comes to nine tenths.
- The limit of 50% at the switch, and the two customers on the use-case page. How a switch is told which traffic belongs to a move differs from switch to switch and isn't shown.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added, a limit at the switch. The spec names it as the way out, and without it the story would end with a fault and no remedy.
- The sentence on receiving rests on two Dell papers about older cards, one on the Broadcom 57712-k and one on the QLogic BCM57800 family. For the Intel X710 Dell's article describes both settings as settings for sending and says nothing about receiving. No page about a card in a current PowerEdge server was found that says more.
- Nine tenths for the move on an undivided port is worked out from a number of streams, which is an assumption. So steps 1 and 5 use the same rule.
- A limit at the sending server would help too, as the spec says. It is named in the text and the tour and isn't a step of its own.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the cable is the total on every step
- the figures of the story
- a guest that comes in finds the port as if it were undivided
- no setting on the card changes anything that comes in
- no limit at the switch changes anything that goes out
- guaranteed shares have to make a hundred
- a guaranteed share is kept however much the others want
- without the cable all four partitions are gone
- the disks are short only where nothing holds the move back

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
