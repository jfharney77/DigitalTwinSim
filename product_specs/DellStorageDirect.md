# Storage Direct Protection for PowerStore: sends the nightly backup from the array straight to the vault, past the server that used to carry it

- **Twin:** [`DellStorageDirect/`](../DellStorageDirect/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` is about the vault itself. The spec for `DellPowerProtectDataManager` asks what a backup does to the machine that is being copied. This one asks which way the data takes.

## The idea

A backup usually has a porter. A server reads the data from the array, packs it and carries it to the backup store. All of it goes through that one server, every night, and when it is ill there is no backup. Here the array does it by itself. It takes a snapshot, which costs it next to nothing, and talks to the Data Domain directly. The two agree on which parts the store has already, and only the others travel. The porter is no longer needed, for volumes at least. File shares on the same array still have to be carried in the old way. Whoever sends the porter home without looking has a gap that no report shows.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It backs up volumes and groups of volumes from PowerStore to a Data Domain and "eliminates the requirement of a backup host" | read from Dell, summarised ([paper on replication](https://www.dell.com/en-us/infohub/articles/dell-powerstore-replication-technologies), stored copy of 2026-12-23) |
| It uses the DD Boost protocol, and Ethernet only | read in the same paper |
| From PowerStoreOS 3.5 on. File systems are not supported. It can be run by the array or by Data Manager, and "Do Not use both combined!" | read from Dell, summarised ([KB 000215639](https://www.dell.com/support/kbdoc/000215639)) |
| A snapshot in the store can be opened from there without bringing it back first | read from Dell, summarised ([blog](https://dell.com/en-in/blog/streamline-cyber-resiliency-with-storage-direct-protection-for-powerstore)) |
| With DD Boost the sender leaves out what the store already has | from memory |
| 2,400 GB of changes a night, 400 of them in file shares, and three quarters of the rest already in the store | illustrative |

**Added up:** 2,000 + 400 = 2,400. Of 2,000 GB a quarter travels, which is 500, and 1,500 are there already.

## The picture

This is a way for data between two machines, and no picture of it was seen. The twin draws the two boxes itself and can show Dell's pictures of PowerStore and Data Domain from the twins that exist. Pair the array, the store and the empty place between them. Show them live from Dell (skill, step 8). Do not copy them.

## The map

Left the array, right the store. Between them two roads. The upper one leads **through a server, and its road is as wide as everything that has to pass**. The lower one goes **straight across and is thin, because most of it stays at home**. On the array lie blocks and folders in two colours. **The folders have no way to the lower road.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `straight`. **Ledger:** the 2,400 GB of changes of one night: through the server, straight across, already in the store, not saved. The total is 2,400 on every step.

| Step | What happens | Server / straight / there / not saved |
|---|---|---|
| 1 | The old way. The server carries everything | 2,400 / 0 / 0 / 0 |
| 2 | The array sends its volumes itself, and the server is switched off. Nobody has thought of the file shares | 0 / 500 / 1,500 / 400 |
| 3 | The server comes back for the shares only | 400 / 500 / 1,500 / 0 |
| 4 | The server breaks down at two in the morning. The volumes do not notice | 0 / 500 / 1,500 / 400 |
| 5 | The server is well again. In the volumes somebody has encrypted what was changed that day, and nothing in the store matches | 400 / 2,000 / 0 / 0 |

Step 3 makes the claim, and step 4 shows what it is worth. Step 2 is the cost. Step 5 is a gift: four times the usual traffic is a sign that something is wrong.

## Components, builds and tour

- **Categories:** snapshots, volumes and groups, rules for how often and how long, the store and its shelves, the network between them, what is left out, opening a snapshot in the store, two ways to run it, file shares.
- **Builds:** A firm with twenty large databases and a short night. A firm whose data is all in file shares, for which nothing changes.
- **Signature step:** `no-porter`
- **Question:** You switch off the backup server after moving to the direct way. What is no longer saved? A: nothing. B: the volumes. C: the file shares. Answer: C.

## Tests that only this twin has

- The four figures add to 2,400 on every step.
- A breakdown of the server never changes the second and third figure.
- File shares are never in the second column.
- Encrypted data never counts as already there.

## Open questions

- A snapshot of a volume catches a database as if the power had failed. Whether it can be told to hold still first was not read.
- What newer versions add. The support article speaks of 3.5 and of the T models, and Dell sells newer ones.
- Whether the array warns when its nightly traffic jumps as in step 5.
