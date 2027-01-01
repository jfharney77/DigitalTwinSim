# PowerScale access zones: give two companies one storage cluster, because employee number 1001 works at both

- **Twin:** [`DellPowerScaleAccessZones/`](../DellPowerScaleAccessZones/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScale` is proud of its single namespace, and here that is the trouble. The spec for `DellPowerScaleSmartConnect` decides which node a caller gets. This one decides which list of people the caller is looked up in.

## The idea

One storage cluster has one tree of folders, and that is what it is bought for. Then the firm buys a competitor, and both are to keep their files on it. Each has its own list of employees. In the first, number 1001 is a bookkeeper. In the second, number 1001 drives a lorry. The disk doesn't write down names with a file. It writes down 1001. So the driver can open the accounts, and nobody has broken in or made a mistake that would show up anywhere. A zone puts a wall through the tree. Each side has its own list, its own part of the folders and its own addresses to come in by, and whoever comes in on one side is looked up only there. The number 1001 then means one person again, because the question is asked in one room. The wall also has a rule about itself. The two parts of the tree must not overlap. One can ask for it, but where they do, the old trouble is back.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Access zones carve up access to a cluster, and the services that say who somebody is are set for each zone | read from Dell, summarised ([paper on identity](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-authentication-identity-management-and-authorization)) |
| Each zone has its own base folder. If there are several lists of people, their number ranges must not overlap, or users may reach files they shouldn't | read in the same paper |
| One zone can ask only one Active Directory domain | read from Dell, summarised ([paper on Windows shares](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h17463-powerscale-design-and-considerations-for-smb.pdf)) |
| Overlap only when data has to be shared, and then with the same services in both zones | read in the same paper |
| The first zone, called System, should be kept for running the cluster and not for files | read in the same paper |
| Two zones can't have the same base folder, or one inside the other, apart from System | read in Dell's forum, where the guide is quoted, summarised ([post of 2015](https://www.dell.com/community/Isilon/Impact-of-having-same-path-for-two-Access-zones/td-p/7125809)). A newer guide has a chapter called "Assign an overlapping base directory" |
| Up to 50 zones, and up to 500 from OneFS 9.16 if only NFS is used | read in the paper on identity |
| Two firms with 600 and 400 people. 50 numbers are used in both. A shared folder of 10 TB | illustrative |

**Added up:** 600 and 400 make 1,000 people. 50 numbers used twice are 100 people, one in ten. With a zone for each firm, two of the 50 zones are used. Keeping the shared folder twice costs 10 TB more.

## The picture

No address of a picture was seen. Use a drawing of one house with two front doors and a wall inside. Do not copy anything.

## The map

A large tree of folders stands on one row of machines. **Through the tree goes a wall. On each side is a door with its own bell, and beside each door hangs a list of names and numbers.** A person with the number 1001 on the coat stands at the left door, and another with the same number at the right one. **On each folder there is no name, only a number.** In a second picture the wall is gone and one list hangs at a single door. **Both people with 1001 hold the same folder.** At the back is a small third door marked System, with a toolbox. **A folder that lies half on each side of the wall glows red.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-doors`. **Ledger:** 1,000 people: reach their own files and no others, can't get in, can open somebody else's. The total is 1,000 on every step.

| Step | What happens | Only their own / can't get in / somebody else's | Kept twice |
|---|---|---|---|
| 1 | Only the first firm is on the cluster | 600 / 400 / 0 | 0 TB |
| 2 | The second is let in through the same zone, by its numbers | 900 / 0 / 100 | 0 TB |
| 3 | Each firm gets a zone of its own | 1000 / 0 / 0 | 0 TB |
| 4 | A shared folder is laid across both zones | 900 / 0 / 100 | 0 TB |
| 5 | Each side gets a copy of it instead | 1000 / 0 / 0 | 10 TB |

Step 3 makes the claim: the numbers are still used twice, and it no longer matters. Step 5 is the cost. What the wall separates has to be kept twice if both want it.

## Components, builds and tour

- **Categories:** zone, base folder, list of people, number on the disk, addresses, System zone, overlap, shares.
- **Builds:** Everything in one zone. One zone for each firm. Two zones for one firm, with the same list in both, where an overlap does no harm.
- **Signature step:** `one-number-two-people`
- **Question:** Two firms share a cluster in one zone, and employee 1001 of one can read files of the other. What went wrong? A: a password was stolen. B: the disk stores the number, and both have the same one. C: a folder was moved. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- With separate zones and no overlap, nobody opens a stranger's file, however many numbers are used twice.
- With an overlap, the number of people at risk is never more than twice the numbers used in both.
- If both zones ask the same list, an overlap puts nobody at risk.

## Open questions

- What is written on the disk can also be a Windows identity, and that one isn't used twice. Then step 2 would be harmless. The twin should let the visitor choose, and say which is usual.
- Is an overlap refused, or allowed after a warning? The quoted rule is from 2015, and the newer chapter wasn't readable.
- In step 4 all 100 are counted as at risk. Really it is only those whose files are in the shared folder.
