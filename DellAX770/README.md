# DellAX770

A twin of AX-770 for Azure Local. Its one idea: **Two servers that keep every piece of data four times, so that one can be off for an update while a drive dies in the other: the work goes on, and of four terabytes bought one holds something.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAX770.md`](../product_specs/DellAX770.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAX770        # backend :8217, frontend :5390
```

Trace endpoint: `GET /api/both` (7 steps, the last 5 of them the act, `both`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-last-copy-has-a-twin` (`#tour/the-last-copy-has-a-twin`); the beat before it, `one-is-off`, carries the question.

## The act

Sixteen drives of 4 TB, in TB. The rows add to the last column on every step.

| Step | Label | Holding copies | Free | Out of reach | Bought |
|---|---|---|---|---|---|
| 2 | Every piece is kept four times | 56 | 8 | 0 | 64 |
| 3 | One server is switched off | 28 | 4 | 32 | 64 |
| 4 | In that hour a drive dies | 24.5 | 3.5 | 36 | 64 |
| 5 | The missing copies are made again | 28 | 0 | 36 | 64 |
| 6 | The same hour with only two copies | 24.5 | 3.5 | 36 | 64 |

Under the map the reader sets "Copies of everything" (2 choices) and "Server A" (2 choices) and "Drives that die at once in server B" (3 choices). The page looks up one of 12 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The AX-770 is Dell's server for Azure Local with two Intel Xeon 6 processors and NVMe drives only, 245 TB at most. [AX System for Azure Local, Dell](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ax-system-for-azure-local), read 2026-12-29.
- Up to 16 drives in a server, the largest of 15.36 TB. A cluster has 1 to 16 servers. [AX for Azure Local spec sheet, Dell](https://www.delltechnologies.com/asset/fr-ch/products/converged-infrastructure/technical-support/ax-for-azure-local-spec-sheet.pdf), read 2026-12-29.
- Two servers can be joined back to back for storage, with no switch between them. Up to four can do without one. [Deployment and operations guide with switchless networking, Dell InfoHub](https://www.dell.com/en-us/infohub/articles/deployment-and-operations-guide-with-switchless-networking), read 2026-12-29.
- Dell's own example for two servers uses the plain mirror: it takes off one drive for each server and halves the rest. The other form isn't mentioned there. [Calculating Cluster Shared Volume disk size, Dell support](https://www.dell.com/support/kbdoc/da-dk/000227068/calculating-cluster-shared-volume-disk-size?lang=en), read 2026-12-29.

**Read elsewhere**

- "If two drives fail at the same time, or if a server goes down and a drive fails, volumes that use nested resiliency stay online and accessible", unlike with a plain mirror. [Nested resiliency for Azure Local, Microsoft](https://learn.microsoft.com/en-us/azure/azure-local/concepts/nested-resiliency), read 2026-12-29.
- Four copies, two in each server on different drives. A quarter of the space is usable. A mixed form with parity gives about 35 to 40%. [Nested resiliency for Azure Local, Microsoft](https://learn.microsoft.com/en-us/azure/azure-local/concepts/nested-resiliency), read 2026-12-29.
- It is offered for exactly two servers. A plain mirror cannot be turned into it later: new space is made and the data moved. Each server needs at least four drives. [Nested resiliency for Azure Local, Microsoft](https://learn.microsoft.com/en-us/azure/azure-local/concepts/nested-resiliency), read 2026-12-29.
- Microsoft recommends it for two servers doing real work, and advises keeping one drive for each server free. A plain mirror across two servers gives half the space, and three copies, for three servers or more, a third. [Plan volumes on Azure Local, Microsoft](https://learn.microsoft.com/en-us/azure/azure-local/concepts/plan-volumes), read 2026-12-29.
- With three copies on three servers, a server and a drive can fail at the same time and the data stays available. Two of three servers failing at once is too much. [Microsoft, fault tolerance and storage efficiency](https://learn.microsoft.com/en-us/azure/azure-local/concepts/fault-tolerance), read 2026-12-30.
- A witness is an extra vote kept outside the two servers. When they lose contact, it settles which one goes on. Microsoft requires one for two servers. [Microsoft, cluster and pool quorum](https://learn.microsoft.com/en-us/windows-server/storage/storage-spaces/quorum), read 2026-12-30.

**Worked out from those**

- 2 x 8 x 4 is 64 TB. One free drive in each server is 8. The other 56 hold 14 TB of data four times, or 28 TB twice.
- Data and free room are spread evenly over all drives, so a dead drive takes 3.5 TB of copies and 0.5 TB of free room with it.
- That missing copies are made again while the other server is off is this twin's assumption. The pages describe the free room and not what happens in that hour.

**Chosen for this example**

- The branch office, the update and the hour in which a drive dies. Drives of 4 TB make round numbers; the nearest size sold is 3.84.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether Dell's setup offers the form with four copies. Dell's support page works out space for two servers with the plain mirror and does not mention the other, so the twin says that somebody has to choose it. Dell's setup program itself was not seen.
- The question is asked with the four copies already in place, because the page shows that state. The case of the plain mirror comes two steps later.
- What the server does with its free room while the other is off was not settled. Step 4 of the act says that it is assumed.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the drives bought are the total on every step
- the rows of the story
- the same ledger and two different evenings
- no two copies share a drive
- the drive that dies holds the piece in both stories
- what each form survives
- four copies hold half of what two do
- four copies are refused for any other number of servers
- nothing is lost from the count

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
