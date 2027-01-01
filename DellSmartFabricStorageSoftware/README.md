# DellSmartFabricStorageSoftware

A twin of SmartFabric Storage Software. Its one idea: **A register for storage over Ethernet: sixty servers ask one address and each gets its own list, instead of 480 entries typed by hand, but it gives out addresses and guards no door.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSmartFabricStorageSoftware.md`](../product_specs/DellSmartFabricStorageSoftware.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSmartFabricStorageSoftware        # backend :8268, frontend :5441
```

Trace endpoint: `GET /api/register` (7 steps, the last 5 of them the act, `register`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `ask-once-get-your-list` (`#tour/ask-once-get-your-list`); the beat before it, `one-more-box`, carries the question.

## The act

Pairs of a server and a storage system, in pairs. The rows add to the last column on every step.

| Step | Label | Joined by a typed entry | Joined by the register | Not joined | Every server with every system |
|---|---|---|---|---|---|
| 2 | The eighth system arrives | 420 | 0 | 60 | 480 |
| 3 | Half of the entries are typed | 450 | 0 | 30 | 480 |
| 4 | Everybody asks one register | 0 | 480 | 0 | 480 |
| 5 | Two systems for the databases only | 0 | 380 | 100 | 480 |
| 6 | An hour without the register | 0 | 350 | 130 | 480 |

Under the map the reader sets "Servers" (5 choices) and "Storage systems" (5 choices) and "Who joins them" (3 choices). The page looks up one of 75 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Without a register the same three steps are repeated "on all hosts for each subsystem": connect the server to the storage system's address, let the storage admit the server, and connect to what it offers. [Dell, Why Automated Discovery Changes the Game for NVMe/TCP](https://www.dell.com/en-us/blog/why-automated-discovery-changes-the-game-for-nvme-tcp/), read 2026-12-30.
- The register's answers "only include subsystems zoned for the querying host". Dell calls this soft zoning. It also tells servers and storage when something changes. [SmartFabric Storage Software Deployment Guide](https://www.dell.com/en-us/infohub/articles/smartfabric-storage-software-deployment-guide), read 2026-12-30.
- Tested limits: a server is told of up to 16 storage systems, and up to 64 servers may use one storage port. [SmartFabric Storage Software Deployment Guide](https://www.dell.com/en-us/infohub/articles/smartfabric-storage-software-deployment-guide), read 2026-12-30.
- There is one register for each of the two networks. They "are not synchronized with each other and do not fail over to each other". [SmartFabric Storage Software Deployment Guide](https://www.dell.com/en-us/infohub/articles/smartfabric-storage-software-deployment-guide), read 2026-12-30.

**Read elsewhere**

- A base licence covers 48 end points. The register's own traffic "does not use the storage data path". [StorageReview, Dell SmartFabric Storage Software Makes PowerStore NVMe/TCP Deployments Easy](https://www.storagereview.com/review/dell-smartfabric-storage-software-makes-powerstore-nvme-tcp-deployments-easy), read 2026-12-30.
- On a Linux server with the open nvme-stas program, a system that disappears from the server's list is disconnected too. That is the default setting, and it can be switched off. [nvme-stas documentation, stacd.conf](https://nvme-stas.readthedocs.io/en/latest/stacd.conf.html), read 2026-12-30.

**Worked out from those**

- 60 servers times 8 systems is 480 pairs. With two systems kept for ten servers it is 60 x 6 + 10 x 2 = 380. One connection from each server and each system makes 68 end points in one network, more than the 48 of the base licence.
- What happens while the register is off follows from the data going another way: servers that are connected carry on, and a server that starts then has nobody to ask. Dell's guide does not describe it, and some servers may remember their last list.

**Chosen for this example**

- The company: 60 servers, 8 storage systems, 10 database servers, and the five servers that start again in the wrong hour.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The tour's question asks how many addresses are typed once the register runs, because the question has to stand directly before the signature step. The spec's own question, whether the register stops a server that knows the address, is answered in the beat after it.
- The spec asked whether leaving a system out of a list also cuts a connection that exists. On a Linux server with nvme-stas it does by default. For other systems it is still open, and the step says so.
- The spec's test that no pair is lost while the register is off holds for servers that keep running. The five that start again lose theirs, as in the spec's own table.
- Dell's support page lists versions up to 1.4.6 and a security notice of November 2025, and no end of life was found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the pairs add to 480 on every step
- the rows are the story
- no data passes through the register
- only servers that start again lose their storage
- nobody is told of more than dell tested
- this company outgrows the base licence

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
