# DellStorageDirect

A twin of Storage Direct Protection for PowerStore. Its one idea: **A backup that goes from the array straight to the backup store with no server in between: volumes no longer need the porter, and file shares still do.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellStorageDirect.md`](../product_specs/DellStorageDirect.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellStorageDirect        # backend :8273, frontend :5446
```

Trace endpoint: `GET /api/straight` (7 steps, the last 5 of them the act, `straight`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `no-porter` (`#tour/no-porter`); the beat before it, `the-porter`, carries the question.

## The act

Where the night's changes are, in GB. The rows add to the last column on every step.

| Step | Label | Through the server | Straight across | In the store already | Not saved | One night's changes |
|---|---|---|---|---|---|---|
| 2 | The old way, through a server | 2,400 | 0 | 0 | 0 | 2,400 |
| 3 | The porter is sent home | 0 | 500 | 1,500 | 400 | 2,400 |
| 4 | The server is back, for the shares | 400 | 500 | 1,500 | 0 | 2,400 |
| 5 | The server breaks down at two | 0 | 500 | 1,500 | 400 | 2,400 |
| 6 | Four times the usual traffic | 400 | 2,000 | 0 | 0 | 2,400 |

Under the map the reader sets "In file shares" (6 choices) and "Of the volumes, in the store already" (4 choices) and "The backup server" (2 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Storage Direct backs up volumes and volume groups straight to a Data Domain store and "eliminates the requirement of a backup host". It speaks Dell's DD Boost protocol, over an ordinary network and not over Fibre Channel. [Dell PowerStore: Replication Technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-replication-technologies), read 2026-12-30.
- From PowerStoreOS 3.5 on. "File Systems are not supported for PowerProtect DD backup. Only volumes and volume groups are supported." The array runs it, or Data Manager does: "Do Not use both combined!" [How to Integrate PowerStore with PowerProtect Data Domain for Data Backup](https://www.dell.com/support/kbdoc/000215639), read 2026-12-30.
- The first backup is a full copy. After that "only the changes from the last backup are copied". The copies are "crash-consistent and there is no application integration". A copy can be opened in the store without bringing it back first. [PowerStore, Protecting Your Data: Remote backup](https://www.dell.com/support/manuals/en-us/powerstore-1200t/pwrstr-protect-data/remote-backup?guid=guid-4f983ba2-6792-4c35-bca0-c081261e891c&lang=en-us), read 2026-12-30.
- Remote backup rules "can be applied only to volumes and volume groups". For file shares the array offers NDMP, an older way in which a backup program fetches the files. [PowerStore, Protecting Your Data: Data protection](https://www.dell.com/support/manuals/en-us/powerstore-1000/pwrstr-protect-data/data-protection?guid=guid-19c6d0e1-fa20-4fb5-9983-61c17abaf21b&lang=en-us), read 2026-12-30.
- With DD Boost the sender leaves out what the store has: it sends "only unique data segments across the network". [Dell PowerProtect Data Domain family data sheet](https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-datasheet.pdf), read 2026-12-30.
- If the program that makes the backup encrypts it, the store can no longer leave out what it has. That "prevents the Data Domain from further deduplicating the data", Dell writes about one such program. [Dell support 000218278, DDBoost best practices for Commvault v11](https://www.dell.com/support/kbdoc/en-uk/000218278/data-domain-ddboost-best-practices-for-commvault-v11), read 2026-12-31.

**Worked out from those**

- 2,000 GB of changes in volumes and 400 GB in file shares make 2,400 GB. Three quarters of 2,000 are 1,500, so 500 GB travel.

**Chosen for this example**

- The 2,400 GB, the split between volumes and shares and the three quarters are invented. So is the old server, which here carries everything. Many backup servers speak DD Boost too and send less.
- The two firms on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The tour's main beat stands on the step where the server is switched off, and not on the one where it comes back, because that is where its question is answered.
- Dell's data sheet now covers the sentence that the sender leaves out what the store has, which the spec had from memory.
- The spec's open question about databases is settled: Dell's guide says the copies are crash-consistent, with no application integration.
- No page was found on whether the array warns when the nightly traffic jumps, so the last step says to watch it yourself.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the night is 2400 gb on every step
- the steps read as the spec has them
- a breakdown of the server never touches the volumes
- file shares never go straight across
- without the direct way a dead server costs the whole night
- encrypted data is never in the store already
- the drawing has a square for every 25 gb

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
