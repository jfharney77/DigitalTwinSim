# DellOneFSSmartDedupe

A twin of OneFS SmartDedupe. Its one idea: **A job that finds data stored twice long after it was written: the first round takes weeks, the space comes back only then, and not at all while an old snapshot holds the blocks.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOneFSSmartDedupe.md`](../product_specs/DellOneFSSmartDedupe.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOneFSSmartDedupe        # backend :8423, frontend :5596
```

Trace endpoint: `GET /api/night-round` (7 steps, the last 5 of them the act, `night-round`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `back-after-twenty-five-nights` (`#tour/back-after-twenty-five-nights`); the beat before it, `the-estimate`, carries the question.

## The act

What people have written, in TB. The rows add to the last column on every step.

| Step | Label | Kept once | Still lying double | Given back | All of it |
|---|---|---|---|---|---|
| 2 | All 100 TB are there | 70 | 30 | 0 | 100 |
| 3 | A trial run says what could be had | 70 | 30 | 0 | 100 |
| 4 | The first round is finished | 70 | 5 | 25 | 100 |
| 5 | The same, but an old snapshot is kept | 70 | 30 | 0 | 100 |
| 6 | Two weeks of ordinary work | 74 | 8 | 18 | 100 |

Under the map the reader sets "Days since the job started" (6 choices) and "Nodes in the cluster" (3 choices) and "A snapshot from before the job" (2 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- It works after the writing: data is stored first and looked through later, so that writing isn't slowed down. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- Dell's own rough guide to savings: 35% for the disks of virtual machines, 10% for media files. Real results vary widely. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- Only one such job can run at a time, and it walks through the folders that were chosen for it. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2026-12-31.
- It compares blocks of 8 KB. By default it picks one block in sixteen to look for a match, and before it shares anything it compares the blocks byte by byte. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- "SmartDedupe does not attempt to deduplicate files smaller than 32 KB." [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- The single copies lie in shadow stores of about 2 GB each. One block there can serve up to 32,000 files. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- "SmartDedupe typically processes around 1 TB of data per day, per node." The paper doesn't say for which node. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- Data in a snapshot isn't deduplicated. "Running deduplication before enabling snapshots saves more space on a cluster." [Dell white paper H12395, SmartDedupe](https://www.delltechnologies.com/resources/en-us/asset/white-papers/products/storage/h12395-isilon-smartdedupe-wp.pdf), read 2027-01-01.
- If people keep writing to the files, little is saved, "because the deduplicated blocks are constantly being removed from the shadow store". [Dell white paper H12395, SmartDedupe](https://www.delltechnologies.com/resources/en-us/asset/white-papers/products/storage/h12395-isilon-smartdedupe-wp.pdf), read 2027-01-01.
- After the first round Dell recommends another one every two weeks, as a general rule. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- A trial run estimates the gain and changes nothing. It needs no license. SmartDedupe itself has to be activated with a license key. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- Files that are copied to another cluster arrive there in full size. The job can then run on that cluster too. [Dell, Next generation storage efficiency with PowerScale SmartDedupe](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe), read 2027-01-01.
- Many PowerScale nodes can also find doubles while data comes in, among them F910, F900, F600, F200, H700 and A300. On new clusters with OneFS 9.4 or later that is on by default. [Dell, Next generation storage efficiency with PowerScale inline data reduction](https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-inline-data-reduction), read 2027-01-01.

**Worked out from those**

- Four nodes do about 4 TB a day, so the first round over 100 TB takes 25 days and frees 25 TB, one for each day.
- If a snapshot from before the first round still holds the old blocks, the round frees nothing until the snapshot is deleted. This follows from the paper, which doesn't say it in these words.

**Chosen for this example**

- 100 TB on four nodes, written without the check at the door. 30 of them are doubles, and 5 of the 30 lie in files that are too small.
- In two weeks of ordinary work 4 TB of shared blocks are edited, and 3 TB are saved again as new copies. Space is counted as given back on the day the round ends.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec warned that flash nodes can find doubles as they come in. Dell's paper says so for many nodes, by default on new clusters from OneFS 9.4. The page says from the first step that this cluster writes without that check, and offers it as the other way.
- The license question is settled: SmartDedupe needs a key, the trial run doesn't.
- Which node does 1 TB a day is still not stated in the paper.
- That a snapshot keeps the space from coming back is worked out from two sentences of the paper and marked so.
- The figures of the last step come from a rule for two weeks of work, 4 TB edited and 3 TB copied again, so that the menu can answer for other days.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- what people wrote is the total on every step
- nothing is given back before the round is over
- an older snapshot keeps everything however long one waits
- small files are never replaced
- two weeks of work cost seven of the twenty five
- the gain only shrinks once the round is done

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
