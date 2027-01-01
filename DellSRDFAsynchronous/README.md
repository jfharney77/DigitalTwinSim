# DellSRDFAsynchronous

A twin of SRDF/A for PowerMax. Its one idea: **Replication that sends writes to a far site in whole sets of about fifteen seconds: when the first site is lost with a set half sent, the half is thrown away, so the far copy is a little old and never torn.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSRDFAsynchronous.md`](../product_specs/DellSRDFAsynchronous.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSRDFAsynchronous        # backend :8201, frontend :5374
```

Trace endpoint: `GET /api/cycle` (9 steps, the last 6 of them the act, `cycle`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `half-a-parcel-in-the-bin` (`#tour/half-a-parcel-in-the-bin`); the beat before it, `the-fire`, carries the question.

## The act

One minute of bookings, in bookings. The rows add to the last column on every step.

| Step | Label | Safe at the far site | Made, and not safe there | Not made yet | All of the minute |
|---|---|---|---|---|---|
| 3 | The first set leaves | 0 | 1,500 | 4,500 | 6,000 |
| 4 | It is all there, and goes into the book | 1,500 | 1,500 | 3,000 | 6,000 |
| 5 | The far book is always a little old | 3,000 | 1,500 | 1,500 | 6,000 |
| 6 | The first building burns | 3,000 | 2,000 | 1,000 | 6,000 |
| 7 | The part that came is thrown away | 3,000 | 2,000 | 1,000 | 6,000 |
| 8 | The far building opens | 3,000 | 2,000 | 1,000 | 6,000 |

Under the map the reader sets "A set is collected for" (3 choices) and "The line carries" (3 choices) and "The fire comes after" (4 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Writes are sent to the far array in "predefined timed cycles or delta sets", so that a spot that changes several times in one set travels once. [Dell, Implementing SRDF SRA with VMware Live Site Recovery](https://www.dell.com/en-us/infohub/articles/implementing-dell-srdf-sra-with-vmware-live-site-recovery), read 2026-12-29.
- If the first site is lost during a transfer, the partial set is discarded to keep the copy consistent. At most two cycles of data are lost. [Dell, Implementing SRDF SRA with VMware Live Site Recovery](https://www.dell.com/en-us/infohub/articles/implementing-dell-srdf-sra-with-vmware-live-site-recovery), read 2026-12-29.
- The mode that waits for the far side at every write is meant for "locations less than 200 km apart". [Dell, Implementing SRDF SRA with VMware Live Site Recovery](https://www.dell.com/en-us/infohub/articles/implementing-dell-srdf-sra-with-vmware-live-site-recovery), read 2026-12-29.
- "With the default 15 second cycle switch time." Written for the VMAX3, the array before the PowerMax. [Dell support article 000064045, SRDF/A falling behind on VMAX3](https://www.dell.com/support/kbdoc/en-in/000064045/vmax3-srdf-a-falling-behind-and-unable-to-keep-up-with-minimum-cycle-switch-time), read 2026-12-29.
- The default was once 30 seconds and is 15 on newer arrays. A set also waits for the one before it to be received, according to an answer on Dell's forum. [Dell Community, SRDF/A cycle switch](https://www.dell.com/community/VMAX/SRDF-A-cycle-switch/m-p/7125421), read 2026-12-29.
- On a PowerMax one set is collected while one or more finished sets wait to be sent. Each set reaches the far side in one commit. The far side holds two: one being received and one being applied. [Dell SRDF Introduction for PowerMax 8500, PowerMaxOS or HYPERMAX OS](https://www.dell.com/support/manuals/en-us/powermax-8500/esd_p_srdf_intro/powermaxos-or-hypermax-os?guid=guid-c48b7646-ad94-4956-b783-5cda60b438f1&lang=en-us), read 2026-12-29.
- The interval in which writes are collected can be configured, and the copy is kept consistent "across any distance". [Dell EMC SRDF Introduction, September 2019](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu95482.pdf), read 2026-12-29.
- A set is collected, sent to the far side, and then applied there. Then the cycle repeats. The twin shortens this. [Dell PowerMax and VMware vSphere Configuration Guide](https://www.dell.com/en-us/infohub/articles/dell-powermax-and-vmware-vsphere-configuration-guide-1), read 2026-12-30.

**Read elsewhere**

- When the link is down for long, waiting data can be moved from memory to disk, according to a 2009 answer on Dell's forum. [Dell community, some SRDF questions](https://www.dell.com/community/en/conversations/host-systems/some-srdf-questions/647e9e7cf4ccf8a8de8ac08b), read 2026-12-30.

**Worked out from those**

- 100 bookings a second are 1,500 in a set and 6,000 in a minute. At second 50, two sets with 3,000 bookings are safe, 1,500 are on the way and 500 have not left. 2,000 are lost, which is 20 seconds.
- Light in glass covers about 200,000 km in a second, so 2,000 km there and back takes at least 20 milliseconds.

**Chosen for this example**

- The bank, 100 bookings a second, the fire at second 50, and the rule that a set needs exactly one cycle to arrive and is safe from then on. The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec lets the cycles get longer when the line is too thin. Dell's SRDF guide for the PowerMax 8500 says that finished sets wait in a queue instead. The twin and its panel do it that way; the copy falls behind in both.
- 15 seconds is confirmed for the VMAX3 and by an answer on Dell's forum. No page read gives the number for today's PowerMax, and the twin says so.
- The spec asked whether the cycle can be set lower. A Dell guide calls the interval configurable; the allowed values were on a page whose text did not load.
- The spec asked how the owner of a lost booking finds out. The twin shows the number and leaves the answer to the bank, on the use-case page.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the minute adds up on every step
- the far book only ever holds whole sets
- never more than two cycles are lost while the line keeps up
- on a thin line the loss keeps growing
- sets arrive in order
- throwing the part away changes no number in the book
- what is lost is the bin the road and the open box
- light needs twenty milliseconds
- the panel opens on the story

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
