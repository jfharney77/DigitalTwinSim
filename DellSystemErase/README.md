# DellSystemErase

A twin of PowerEdge System Erase. Its one idea: **Erasing 90 TB in seconds by making each self-encrypting disk forget its key: the data stays where it was as noise, an old disk still takes hours to overwrite, and nobody can change their mind.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSystemErase.md`](../product_specs/DellSystemErase.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSystemErase        # backend :8215, frontend :5388
```

Trace endpoint: `GET /api/forget` (8 steps, the last 6 of them the act, `forget`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-letters-stay-and-the-key-goes` (`#tour/the-letters-stay-and-the-key-goes`); the beat before it, `the-order`, carries the question.

## The act

What is on the ten disks, in TB. The rows add to the last column on every step.

| Step | Label | Can be read | Still there, key gone | Written over | Stored on the disks |
|---|---|---|---|---|---|
| 2 | An ordinary afternoon | 100 | 0 | -0 | 100 |
| 3 | Somebody chooses "retire" | 100 | 0 | -0 | 100 |
| 4 | Nine disks forget their keys | 10 | 90 | 0 | 100 |
| 5 | Five minutes later, somebody shouts stop | 9.94 | 90 | 0.06 | 100 |
| 6 | The old disk is done at last | 0 | 90 | 10 | 100 |
| 7 | A file from last week | 0 | 90 | 10 | 100 |

Under the map the reader sets "The ten disks" (4 choices) and "Size of each disk" (4 choices) and "The plug is pulled after" (5 choices). The page looks up one of 80 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Each such disk has "a built-in encryption/decryption engine" that is always on. Its key "is kept entirely within the drive, with no way of getting to it from the outside". To erase, the disk throws the key away for good and makes a new one. [Instant Scramble Erase, Dell Technologies Info Hub](https://www.dell.com/en-us/infohub/articles/instant-scramble-erase), read 2026-12-29.
- That takes seconds and "is independent of the drives' capacity". A disk without a key "may require hours". Afterwards a disk returns "meaningless bytes until new data is written", or zeros like a new one. [Instant Scramble Erase, Dell Technologies Info Hub](https://www.dell.com/en-us/infohub/articles/instant-scramble-erase), read 2026-12-29.
- PowerEdge servers are sold with these disks as the default, as SATA, SAS and NVMe. They meet the "purge" level of the American guideline NIST SP 800-88. [Instant Scramble Erase, Dell Technologies Info Hub](https://www.dell.com/en-us/infohub/articles/instant-scramble-erase), read 2026-12-29.
- The way there is the server's own menu: F10, Hardware Configuration, Repurpose or Retire. Several warnings call it "an unreversible process". Then the server restarts. [PowerEdge: Securely use Cryptographic Erase for Drives in the Lifecycle Controller, KB 000201526](https://www.dell.com/support/kbdoc/en-us/000201526/secure-cryptographic-erase-drives-in-the-lifecycle-controller), read 2026-12-29.
- The command racadm systemerase does the same and can also clear settings, stored drivers and the controller's own data. Disks without a key are overwritten, if they are SAS or SATA. Afterwards the server stays switched off. What was erased is written to the Lifecycle Log. [iDRAC9: How to Use RACADM systemerase to Erase Server Data and Components, KB 000460243](https://www.dell.com/support/kbdoc/en-aw/000460243/power-edge?lang=en), read 2026-12-29.
- Where the keys come from a key server, that has to be switched off first, or disks may end up "permanently locked". [iDRAC9: How to Use RACADM systemerase to Erase Server Data and Components, KB 000460243](https://www.dell.com/support/kbdoc/en-aw/000460243/power-edge?lang=en), read 2026-12-29.
- The small boot disks on a BOSS card are reached too. The "physical erase" in the card's own menu is something else: it leaves the data in place. [Instructions on how to securely erase M.2 SSDs installed on the BOSS adapter, KB 000206412](https://www.dell.com/support/kbdoc/en-us/000206412/instructions-on-how-to-securely-erase-m-2-ssds-installed-on-the-boss-adapter), read 2026-12-29.

**Read elsewhere**

- One 10 TB hard disk is rated at 249 MB/s. [StorageReview, HGST Ultrastar He10 10TB review](https://www.storagereview.com/review/hgst-ultrastar-he10-10tb-enterprise-hard-drive-review), read 2026-12-29.
- A hard disk is slower towards its center. One 10 TB disk reads 249 MB/s at the outer edge and 171 at the inner. The twin uses 200 MB/s for the whole disk. [Oracle, 10 TB SAS disk specification](https://docs.oracle.com/cd/E86845_01/html/E86846/grtjq.html), read 2026-12-30.

**Worked out from those**

- 10 TB at 200 MB/s take 50,000 seconds, or 13.9 hours. Ten old disks one after the other take 5.8 days. In five minutes an old disk writes over 60 GB.

**Chosen for this example**

- The server: ten full disks of 10 TB, nine with a key and one without. Both kinds start at the same moment. The ten seconds for a new key stand for Dell's "seconds".

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The act has a sixth step, five minutes after the order. It shows what a call to stop would still save: nearly all of the old disk and nothing of the nine.
- The spec has somebody say yes three times. Dell's page speaks of several warnings and doesn't count them, so the twin doesn't either.
- The spec asked whether the boot disks on their own card are reached. Dell's page says that they are.
- The spec asked what proof the owner gets. Dell writes the erasure to the Lifecycle Log. Whether the option that erases the controller's data also removes that log isn't said on the page, so the twin advises saving it first.
- A server with a key server still switched on: Dell warns, and the real command isn't said to refuse. The panel stops there and calls that its own rule.
- The menu isn't drawn as a screen. It is one block, because no picture of it was read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the hundred terabytes stay a hundred
- size costs time only without a key
- nothing becomes readable again
- after five minutes only the old disk has anything left
- a disk that lost its key is as full as before
- the panel stops while a key server is on

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
