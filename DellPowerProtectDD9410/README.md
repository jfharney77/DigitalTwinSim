# DellPowerProtectDD9410

A twin of PowerProtect Data Domain DD9410. Its one idea: **A backup store with a second controller that does nothing on every good night: when the first dies, about ten minutes are lost and not the night, but only for backup programs that can wait that long.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerProtectDD9410.md`](../product_specs/DellPowerProtectDD9410.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerProtectDD9410        # backend :8200, frontend :5373
```

Trace endpoint: `GET /api/takeover` (8 steps, the last 5 of them the act, `takeover`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `ten-minutes-not-the-night` (`#tour/ten-minutes-not-the-night`); the beat before it, `the-idle-one`, carries the question.

## The act

One night, midnight to 08:00, in minutes. The rows add to the last column on every step.

| Step | Label | Backing up | Waiting for the second controller | Standing still until a person comes | The night |
|---|---|---|---|---|---|
| 3 | One controller, a good night | 480 | 0 | 0 | 480 |
| 4 | One controller, and it dies | 120 | 0 | 360 | 480 |
| 5 | Two controllers, a good night | 480 | 0 | 0 | 480 |
| 6 | Ten minutes and not the night | 470 | 10 | 0 | 480 |
| 7 | A job that can't wait | 120 | 10 | 350 | 480 |

Under the map the reader sets "The store" (3 choices) and "The controller dies at" (4 choices) and "The backup program" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The DD9410 can be bought alone or as an "Active-Passive high availability configuration". The two nodes are joined by four 25 Gb/s ports: two copy the protected memory across, and two let each node see that the other is alive. [Dell PowerProtect Data Domain DD9410 and DD9910, white paper](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-dd9410-and-dd9910), read 2026-12-29.
- A single DD9410 has its five cache drives inside. In a pair they sit in a shelf outside, an FS240. The store holds 186 to 748 TB on its own shelves. Each controller has two processors of 16 cores and 768 GB of memory. [Dell DD OS 8.0 specifications, DD9410 system features](https://www.dell.com/support/manuals/en-us/dd-os-8.0/dd_p_8.0_spec_guide/dd9410-system-features?guid=guid-2641cbc5-0ac1-43f1-bf73-81f1f5d690a9&lang=en-us), read 2026-12-29.
- "Failover within 10 minutes for most operations", by itself. "Data Domain Boost applications may take longer than this." "CIFS, DD VTL and NDMP must be manually restarted." Written for the family, not for this model. [Dell Integrated Data Protection Product Guide, Data Domain high availability features](https://www.dell.com/support/manuals/en-us/vxblock-system-1000/dell_emc_integrated_data_protection_product_guide/data-domain-high-availability-features?guid=guid-36fe4405-8a6a-4127-9742-9d0f398f7e38&lang=en-us), read 2026-12-29.
- "HA failover does not provide zero downtime." Plan about 10 minutes, and about 10 more to change back. [Dell support article 000506042, how to reboot HA pairs](https://www.dell.com/support/kbdoc/en-us/000506042/how-to-reboot-ha-pairs-downtime-and-no-downtime-approach), read 2026-12-29.
- "The expected file system downtime for each failover is around 10 minutes." If a backup program gives up sooner, "the clients time out and the user must manually resume workloads". How long it waits can often be set. [Dell support article 000009653, OS upgrade guide for HA systems](https://www.dell.com/support/kbdoc/en-us/000009653), read 2026-12-29.
- Backups by Dell's Data Manager that are running when the pair changes over go on. [PowerProtect Data Manager 19.12 Administration Guide, high availability support](https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.12_ag/high-availability-powerprotect-dd-support?guid=guid-34572b78-a6b2-4365-a371-235f717ea179&lang=en-us), read 2026-12-29.
- RAID 6 survives two failed disks, and each shelf has a spare drive that steps in. This protection is separate from the controllers. [Dell PowerProtect Data Domain DD9410 and DD9910, white paper](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-dd9410-and-dd9910), read 2026-12-30.

**Worked out from those**

- Eight hours are 480 minutes. A failure after 120 leaves 360, and ten minutes of silence leave 350.
- Both controllers use the same disks in the same room. So a second one doesn't help with a third failed disk in a group, a power cut in the room, or a backup deleted by mistake.

**Chosen for this example**

- The night from midnight to 08:00, the failure at 02:00, a backup program that waits 30 minutes, a person who comes at 08:00, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says that whether a job goes on depends on its protocol alone. Dell's upgrade article says that a Boost backup fails too if its program gives up before the takeover is over. So the twin asks two things of a job: can its protocol wait, and does its program wait long enough.
- Dell's product guide adds that Boost applications may take longer than ten minutes. The twin keeps ten as the usual case, says so, and lets the reader try twenty.
- The ten minutes are still not stated for this model by name. Three Dell pages give them for the family, and one of them is a current support article.
- The night runs from midnight to 08:00 so that the failure falls at 02:00, as in the spec's question.
- Dell's drawing of the pair is linked in the spec but was not looked at, so this twin has no picture to compare with.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the five nights
- every minute of a night is counted once
- a good night is the same with one controller and with two
- no confirmed write is missing after the takeover
- only one controller ever works
- a job goes on only if it can wait long enough
- without a second controller the program makes no difference
- the strip shows the same minutes as the ledger

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
