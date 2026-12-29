# PowerProtect DD9410: pays for a second controller that does nothing all year, so that a dead one costs ten minutes and not the night

- **Twin:** [`DellPowerProtectDD9410/`](../DellPowerProtectDD9410/README.md) · **Family:** resilience · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerStore` has two controllers that both work all the time. Here one works and one waits. The spec for `DellPowerProtectDDReadyNode` is about a store that comes in one size.

## The idea

A backup store may fail at any hour except one, and it fails at that one. At two in the morning every server is sending to it. The DD9410 can be bought as a pair. Both controllers see the same shelves of disks, and only one of them works. It passes a copy of everything it has just received to the other, over a private cable. When it dies the other takes its name and its shelves and goes on, by itself. It takes about ten minutes. Programs that speak Dell's own protocol wait and continue. Older ones do not know how to wait, and somebody has to start them again. So the idle controller is worth what your backup program can do with ten minutes of silence.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The DD9410 and DD9910 can be a single system or an "Active-Passive high availability configuration" | read from Dell, summarised ([introduction](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-dd9410-and-dd9910)) |
| The working node copies its protected memory to the other over two ports of a 25 Gb/s card | read from the same paper |
| In a pair the cache drives sit in a shelf outside and not in the controller | read from Dell, summarised ([system features](https://www.dell.com/support/manuals/en-us/dd-os-8.0/dd_p_8.0_spec_guide/dd9410-system-features?guid=guid-2641cbc5-0ac1-43f1-bf73-81f1f5d690a9&lang=en-us)). The same table gives 186 to 748 TB of usable space |
| "Failover within 10 minutes for most operations", by itself. CIFS, virtual tape and NDMP must be started again by hand | read from Dell, summarised, for the family and not this model ([product guide](https://www.dell.com/support/manuals/en-us/vxblock-system-1000/dell_emc_integrated_data_protection_product_guide/data-domain-high-availability-features?guid=guid-36fe4405-8a6a-4127-9742-9d0f398f7e38&lang=en-us)) |
| "HA failover does not provide zero downtime". Plan about 10 minutes, and 10 more to go back | read from Dell, summarised ([KB 000506042](https://www.dell.com/support/kbdoc/en-us/000506042/how-to-reboot-ha-pairs-downtime-and-no-downtime-approach)) |
| Backups by Dell's Data Manager that are running go on after the change | read from Dell, summarised ([guide 19.12](https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.12_ag/high-availability-powerprotect-dd-support?guid=guid-34572b78-a6b2-4365-a371-235f717ea179&lang=en-us)) |
| A night of eight hours. The controller fails after two. A new one comes in the morning | illustrative |

**Added up:** eight hours are 480 minutes. A failure after 120 leaves 360. Ten minutes of silence leave 350.

## The picture

- **The pair and its cables:** [Dell's page](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-dd9410-and-dd9910), [the drawing](https://i.dell.com/assetlink/img/global/ha-system-configuration--guid-63240a60-8268-4d36-be28-ea02f685a194-1-en-us-low-v1-dl12ugyr-original.png), named as the configuration of a pair.

The address comes from Dell's page; the drawing was not looked at. Pair the two controllers, the cache shelf, the disk shelves and the cable between the controllers. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A rack from the front: **the working controller, and under it the waiting one, drawn in grey**. Between them **a short cable on which every new write is copied**. Below, the cache shelf and the disk shelves with a line to both. On the left the servers, sorted by how they speak to the store. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `takeover`. **Ledger:** minutes of one night: backing up, waiting, standing still until a person comes. The total is 480 on every step.

| Step | What happens | Backing up / waiting / standing still |
|---|---|---|
| 1 | A single controller on a good night | 480 / 0 / 0 |
| 2 | It dies after two hours. The night is over | 120 / 0 / 360 |
| 3 | A pair on a good night. The second controller has done nothing that anybody can see | 480 / 0 / 0 |
| 4 | The working one dies after two hours. Ten minutes later the other goes on with the same jobs | 470 / 10 / 0 |
| 5 | The same failure for a job that uses NDMP. The store is back after ten minutes, and the job waits for somebody to start it | 120 / 10 / 350 |

Step 4 makes the claim. Steps 3 and 5 are the cost: a controller that earns nothing on every good night, and jobs that it does not save.

## Components, builds and tour

- **Categories:** the pair, memory that survives, the cable between, shelves that both see, protocols that wait and those that do not, upgrades one node at a time, a second store elsewhere.
- **Builds:** A bank with Dell's software throughout and a rule that every night must be complete. A company with one file server that is saved over NDMP, for which a pair does less than it seems.
- **Signature step:** `ten-minutes-not-the-night`
- **Question:** A pair of DD9410 changes over at 2 AM. Which backup is still running at 2:30 without anybody getting up? A: all of them. B: those that use Dell's own protocol. C: none. Answer: B.

## Tests that only this twin has

- The three figures add to 480 on every step.
- No write that was confirmed is missing after the change.
- The two controllers never both own the shelves.
- Whether a job goes on depends on its protocol and on nothing else.

## Open questions

- Whether ten minutes still holds for this model. Both sources speak of the family, and one is a guide for an older product.
- Whether the list of protocols that need a hand is still complete.
- Which failures the waiting node cannot help with: a shelf, a power feed for the whole rack, a mistake.
