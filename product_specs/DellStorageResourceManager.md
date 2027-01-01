# Storage Resource Manager: asks both ends of the cable, and finds the storage that was given away and never used

- **Twin:** [`DellStorageResourceManager/`](../DellStorageResourceManager/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellCloudIQ` watches the health of machines and warns. The spec for `DellPowerPath` is about the ways between a server and its disks. This one is about bookkeeping: who has been given how much, and who uses it.

## The idea

A storage system knows how much it has given away. It does not know what became of it. For the array, a volume that was handed to a project five years ago is in use, and it does not matter that the project is over. The server at the other end knows how full its disk is, and has no idea what lies behind it. Both are right, and the sum is wrong. This program asks both ends and draws one line from the program down to the disk. Then the same terabyte has one story and not two. What it finds is mostly dull: volumes without a reader, disks filled to a third. It also sends each department its bill, and that, more than any report, brings terabytes back.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It gathers capacity, speed and settings from Dell's arrays and from those of others | read from Dell, summarised ([product page](https://www.dell.com/en-au/lp/dt/storage-resource-manager), stored copy of 2026-11-13) |
| It draws the way from the program over the server to the volume | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-mk/products/storage/technical-support/h12350-storage-resource-management-suite-ds.pdf), from 2020) |
| It names volumes that could be taken back: those without any reading or writing, and those that no server sees | read in the same data sheet |
| Bills go by the size of the volume and the class of storage, and are worked out about once a day | read from Dell, summarised ([KB 000183385](https://www.dell.com/support/kbdoc/en-ie/000183385/srm-chargeback-reporting)) |
| 1,000 TB of disks, 200 of them for protection, 700 handed out, 400 written | illustrative |

**Added up:** 200 + 100 + 300 + 400 = 1,000. Of the 700 TB that were handed out, 300 are empty, or 43%.

## The picture

This is software. Dell's page shows a mood picture, and the data sheet has three figures whose addresses were not seen. The twin draws its own. If a screen is found, pair the line from program to disk, and show it live from Dell (skill, step 8). Do not copy it.

## The map

On the left the servers, on the right the arrays. Each server shows how full its disks are, each array how much it has given away. **Between them runs a line for each volume, as thick as its size and coloured only as far as it is written.** **Lines that end in the air on the left are the ones nobody sees.** Below stand the departments with their bills. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `both-ends`. **Ledger:** the 1,000 TB of disks: for protection, not handed out, handed out and empty, written. The total is 1,000 on every step.

| Step | What happens | Protection / free / empty / written |
|---|---|---|
| 1 | Only the arrays are asked. All that was handed out counts as written, and a new array is on the shopping list | 200 / 100 / 0 / 700 |
| 2 | The servers are asked as well | 200 / 100 / 300 / 400 |
| 3 | Volumes of 60 TB have seen no reading or writing for three months. They are taken back | 200 / 160 / 240 / 400 |
| 4 | Every department gets a bill, and two of them find that they can do with less | 200 / 300 / 100 / 400 |
| 5 | At the end of the year finance looks for its volumes. They were among the quiet 60 TB, and 20 of them have to be given back | 200 / 280 / 120 / 400 |

Step 2 makes the claim. Step 5 is the cost: quiet is not the same as useless, and no program can tell.

## Components, builds and tour

- **Categories:** collectors for arrays, switches and servers, one line from end to end, reports, classes of storage, bills, what could be taken back, rules for settings, a look ahead at when it will be full.
- **Builds:** A bank with arrays from three makers and forty departments. A firm with one PowerStore, whose own screen says enough.
- **Signature step:** `given-is-not-used`
- **Question:** An array says that 700 of 800 TB are gone. What does that tell you? A: what was written. B: what was handed out. C: what was backed up. Answer: B.

## Tests that only this twin has

- The four figures add to 1,000 on every step.
- Asking the servers never changes how much is free on the arrays.
- No volume is taken back without a person who says yes.
- The bill goes by the size that was handed out, and an empty volume costs as much as a full one.

## Open questions

- Newer arrays hand out more than they have and store only what is written. For them the middle column is a promise and costs nothing. The build has to say which kind it shows.
- The data sheet is from 2020. The product page is from 2026 and gives no version.
- How long a volume must be quiet before the program names it. The three months are invented.
