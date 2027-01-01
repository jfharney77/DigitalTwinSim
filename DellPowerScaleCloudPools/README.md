# DellPowerScaleCloudPools

A twin of PowerScale CloudPools. Its one idea: **Old files sent to cheaper storage in the cloud, with a slip of 8 KB left under the same name: the folder looks complete, also on the day when the cloud can't be reached.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleCloudPools.md`](../product_specs/DellPowerScaleCloudPools.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleCloudPools        # backend :8318, frontend :5491
```

Trace endpoint: `GET /api/archive` (8 steps, the last 6 of them the act, `archive`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `gone-and-still-listed` (`#tour/gone-and-still-listed`); the beat before it, `before-the-night`, carries the question.

## The act

Where the content of the films is, in TB. The rows add to the last column on every step.

| Step | Label | Whole on the cluster | In the cloud, can be fetched | Out of reach | All films in the archive |
|---|---|---|---|---|---|
| 2 | Every film is at home | 100 | 0 | 0 | 100 |
| 3 | Four fifths leave, and the folder stays the same | 20 | 80 | 0 | 100 |
| 4 | Somebody watches an old film | 20 | 80 | 0 | 100 |
| 5 | A thousand films come home for good | 30 | 70 | 0 | 100 |
| 6 | A contract is ended that nobody claimed | 30 | 0 | 70 | 100 |
| 7 | The first person to open one finds out | 30 | 0 | 70 | 100 |

Under the map the reader sets "Films sent to the cloud" (6 choices) and "Of those, fetched home again" (4 choices) and "The cloud account" (2 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- An archived file "is truncated to an 8 KB file", called a SmartLink file. The content goes up in pieces of 2 MB. [Dell PowerScale: CloudPools and Amazon Web Services](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services), read 2026-12-30.
- "SmartLink files are the sole means to access file data" that was sent away. [Dell PowerScale: CloudPools and Amazon Web Services](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services), read 2026-12-30.
- "Any attempt to open a SmartLink file associated with a deleted account will fail." [Dell PowerScale: CloudPools and Amazon Web Services](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services), read 2026-12-30.
- What is read is kept on the cluster for one day, and changes go up every nine hours. Both are defaults that can be changed. [Dell PowerScale: CloudPools and Amazon Web Services](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services), read 2026-12-30.
- Fetching a file home for good is called recall. It is started from the command line only, and the copy in the cloud stays one more week by default. [Dell PowerScale: CloudPools and Amazon Web Services](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services), read 2026-12-30.
- Files under 32 KB should not be archived. Archived files still count towards a user's quota at their full size. [Dell PowerScale: CloudPools and Amazon Web Services](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services), read 2026-12-30.
- A copy command such as scp can't back up a SmartLink file. Backup software that speaks NDMP can store the slips, the content or both. [Dell PowerScale: CloudPools and Amazon Web Services](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services), read 2026-12-30.
- Every node needs two licences, SmartPools and CloudPools. The archive job runs once a day by default. [Dell PowerScale: CloudPools and Amazon Web Services](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services), read 2026-12-30.
- When the cloud can't be reached or refuses the account, the cluster writes an error into its log files. The page names no alarm. [Dell support, PowerScale: Reading CloudPools Log Messages](https://www.dell.com/support/kbdoc/en-vc/000155500/reading-cloudpools-log-messages?lang=en), read 2026-12-30.

**Worked out from those**

- 10,000 films of 10 GB are 100 TB. 8,000 of them are 80 TB, and their slips take 64 MB. One film is 5,000 pieces of 2 MB.

**Chosen for this example**

- The film archive: how many films there are, how many are old, how many are fetched home, the months, and the contract that somebody ends.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added, in which somebody opens a film after the account has gone. That is the moment when the loss is noticed.
- The spec asked whether the cluster notices a lost account. Dell's support page shows errors in the log files and names no alarm, so the twin says exactly that. Whether an alarm can be set up was not found.
- What a person sees on the screen when the opening fails is still not known. Dell says only that it fails.
- What the cloud provider charges for fetching is left out of the sums, because it depends on the provider.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the folder shows ten thousand names whatever happens
- the content adds up to 100 tb everywhere
- the story in terabytes
- reading a film moves nothing and only a recall does
- small files and young files never leave
- slips and pieces
- the loss doesn t show on the shelf or in the folder

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
