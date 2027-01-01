# PowerProtect Data Domain Virtual Edition: is full when its index is full, with half of its cheap storage still empty

- **Twin:** [`DellDataDomainVirtualEdition/`](../DellDataDomainVirtualEdition/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` stores each piece once, in a box. `DellPowerProtectDM5500` has three sizes that do not agree. `PhysicsDataDomain` works out how well data can be squeezed. Here good squeezing is what causes the trouble.

## The idea

In a public cloud there are two kinds of storage. One is cheap and slow and has no end. The other is quick and dear, and you buy it by the disk. This backup store uses both. The pieces of data go into the cheap one. The list that says which backup is made of which pieces has to be read all the time and goes onto the quick one. A tenth of the licensed size is planned for the list, on the assumption that ten backups fit into the space of one. Now suppose the data squeezes better than that, twenty to one. That is good news, and the cheap storage stays half empty. But the list grows with what was saved and not with what is stored. So the list is full first, and a store with half its space free takes no more backups.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The pieces lie in object storage. The index, references and folders lie on block disks | read from Dell, summarised ([KB 000055464](https://www.dell.com/support/kbdoc/en-us/000055464/data-domain-skydistribuert-atos-data-domain-virtual-edition-ddve-kan-g%C3%A5-tom-for-lagring-av-lokale-metadata?lang=en)) |
| The disks are planned at 10% of the licensed size, for a squeeze of 10 to 1. Dell gives no rule for more | read from the same article |
| At 100% no backup is taken, and copies from elsewhere stop. The store may become read-only | read from the same article |
| An alert comes at 80%. Dell then advises adding a disk at once, and cleaning every week | read from Dell, summarised ([KB 000019845](https://www.dell.com/support/kbdoc/en-uk/000019845/data-domain-powerprotect-dd-virtual-edition-ddve-metadata-guidelines)) |
| A disk can be added while it runs | read from the first article |
| Up to 256 TB, in steps of 1 TB, in the large public clouds | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-virtual-edition-datasheet.pdf)) |
| A licence of 100 TB, a squeeze of 20 to 1, and a list that takes 1% of what was saved | illustrative. The 1% is what the 10% at 10 to 1 amount to |

**Added up:** 10% of 100 TB is 10 TB of list. At 1% that is enough for 1,000 TB of backups. At 10 to 1 these fill the 100 TB exactly. At 20 to 1 they take 50.

## The picture

This is software on a rented machine, and there is nothing to photograph. No address of a drawing was seen. The twin draws the two storages itself. If Dell's guide has a view of the space report, pair its two bars. Show it live from Dell (skill, step 8). Do not copy it.

## The map

On the left the servers that are backed up. In the middle the rented machine, and on it **a small cabinet of index cards, the quick disks**. Far to the right **a large warehouse, the object storage**. A line runs from each card to the shelves it names. **Two level marks, one on the cabinet and one on the warehouse, rise at different speeds.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `index`. **Ledger:** TB for the list: used, free, not yet bought. The total is 15 on every step. Beside it: the warehouse, out of 100 TB.

| Step | What happens | Used / free / not bought | Warehouse |
|---|---|---|---|
| 1 | 200 TB have been saved | 2 / 8 / 5 | 10 |
| 2 | 800 TB. The alert comes. The warehouse looks almost empty, and nobody believes it | 8 / 2 / 5 | 40 |
| 3 | 1,000 TB. The next backup is refused | 10 / 0 / 5 | 50 |
| 4 | A disk of 5 TB is added while it runs, and the backups go on | 10 / 5 / 0 | 50 |
| 5 | Old backups run out and the weekly cleaning removes their cards | 8 / 7 / 0 | 40 |

Step 3 makes the claim. Step 4 is the cost: the quick disk is the dear kind, and it was not in the plan, because the plan assumed that the data would squeeze worse.

## Components, builds and tour

- **Categories:** the rented machine, quick disks, object storage, the squeeze, cleaning, old backups that are kept, copies to a second one, licence, which cloud, getting data back and what the cloud charges for it.
- **Builds:** A company with a hundred nearly equal servers, whose data squeezes thirty to one and which must buy the disks early. A film studio whose files do not squeeze at all, for which the warehouse is full first.
- **Signature step:** `the-list-is-full-first`
- **Question:** Your backups squeeze twice as well as planned. Which part of the store runs out first? A: the object storage. B: the quick disks. C: neither. Answer: B.

## Tests that only this twin has

- The three figures add to 15 on every step.
- The list grows with what was saved and the warehouse with what is left after the squeeze.
- At exactly 10 to 1 both are full on the same day.
- No step takes a backup while the free figure is zero.

## Open questions

- How the list really grows. Dell names other causes as well, such as many or old snapshots. The straight 1% is the twin's own.
- Whether newer versions warn differently or plan the disks by themselves.
- What cloud companies charge for the two kinds today. A price beside each level would make step 4 clearer, and it would age quickly.
