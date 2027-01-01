# DellNetWorker

A twin of NetWorker. Its one idea: **Backup software whose machine in the middle no longer carries the data: each server sends only what the store lacks, straight to it, and the machine that has almost nothing to do still cannot be missed.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellNetWorker.md`](../product_specs/DellNetWorker.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellNetWorker        # backend :8239, frontend :5412
```

Trace endpoint: `GET /api/night` (7 steps, the last 5 of them the act, `night`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `carries-nothing-cannot-be-missed` (`#tour/carries-nothing-cannot-be-missed`); the beat before it, `straight-there`, carries the question.

## The act

What becomes of tonight's data, in TB. The rows add to the last column on every step.

| Step | Label | Sent through the storage node | Sent straight to the store | Already in the store, not sent | Not protected tonight | On the twenty servers |
|---|---|---|---|---|---|---|
| 2 | The old way, through the middle | 40 | 0 | 0 | 0 | 40 |
| 3 | Each server sends its own | 0 | 2 | 38 | 0 | 40 |
| 4 | Two servers take the old road | 4 | 1.8 | 34.2 | 0 | 40 |
| 5 | The node is switched off | 0 | 0 | 0 | 40 | 40 |
| 6 | The node is back | 0 | 2 | 38 | 0 | 40 |

Under the map the reader sets "Servers that can't reach the store" (6 choices) and "New since last night" (4 choices) and "The storage node" (2 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **Dell's drawing of both roads:** 4 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/networker/networker_datadomainboost_integration_guide_19.10/client-direct-deduplication-environment?guid=guid-4481630b-ff35-431e-9c49-4b52e2f00829&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/networker_datadomainboost_integration_guide_19.10/images/GUID-73B1081C-AC34-40FC-9F77-DC71BA203F7A-low.png).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- With Client Direct, backups and restores "bypass the NetWorker storage node". The node "manages the devices that the clients use but does not handle the backup data". [Dell EMC NetWorker 19.8 Data Domain Boost Integration Guide, Client Direct data handling](https://www.dell.com/support/manuals/en-us/networker/nw_p_ddboost_int_guide_19.8/client-direct-data-handling?guid=guid-27b75ec2-a097-461b-ace4-718e926a23cf&lang=en-us), read 2026-12-30.
- Client Direct is on by default. A machine without a direct connection to the store uses the way through the storage node, by itself. [Dell NetWorker and Data Domain Boost 19.10 Integration Guide, Client Direct deduplication environment](https://www.dell.com/support/manuals/en-us/networker/networker_datadomainboost_integration_guide_19.10/client-direct-deduplication-environment?guid=guid-4481630b-ff35-431e-9c49-4b52e2f00829&lang=en-us), read 2026-12-30.
- Software on each machine finds out what the store already has, and sends only the rest. [Dell NetWorker and Data Domain Boost 19.10 Integration Guide, Client Direct deduplication environment](https://www.dell.com/support/manuals/en-us/networker/networker_datadomainboost_integration_guide_19.10/client-direct-deduplication-environment?guid=guid-4481630b-ff35-431e-9c49-4b52e2f00829&lang=en-us), read 2026-12-27.
- The usual reason for going through the node is a firewall. Ports 111, 2049, 2051 and 2052 have to be open between the machine and the store. [Dell support article 000068035, client goes through the storage node](https://www.dell.com/support/kbdoc/en-us/000068035/networker-client-direct-enabled-client-is-going-via-storage-node-rather-than-direct-to-the-dd), read 2026-12-30.
- When a machine goes the old way, NetWorker writes it in the log on its server: "Unable to perform direct file save", then "setting up traditional save". [Dell support article 000010035, how to debug NetWorker backups](https://www.dell.com/support/kbdoc/en-us/000010035), read 2026-12-30.
- The NetWorker server can be the storage node as well. Further storage nodes can stand on other machines. [article 000031214](https://www.dell.com/support/kbdoc/en-in/000031214/when-there-are-multiple-storage-node-resources-defined-for-the-networker-server), read 2026-12-31.

**Read elsewhere**

- Up to 98% less network traffic together with a Data Domain, by Dell's own claim. The version there is 19.14, with a 90-day trial. [NetWorker Virtual Edition on the AWS Marketplace](https://aws.amazon.com/marketplace/pp/B07FSQY1C9), read 2026-12-30.

**Worked out from those**

- No new backup starts while the only storage node is off. This follows from its managing the store's devices. No Dell page that was read says it in so many words.
- 20 x 2 TB are 40 TB, and at 2 TB an hour that is 20 hours. One part in twenty of 2 TB is 0.1 TB from each server, 2 TB in all, which is 95% less.

**Chosen for this example**

- 20 servers with 2 TB each, one part in twenty new since last night, a node that passes on 2 TB an hour, and a night of 8 hours.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec said that nobody is told when a server falls back to the node. Dell's article on debugging shows that NetWorker writes it in the log on its server, so the twin says that it is in a log somebody has to read.
- That no backup starts without the storage node is still an inference. Several Dell pages were tried and none says it plainly, so the fact list calls it worked out.
- The guides read are for 19.8 and 19.10. The current version is 19.14, and its guide was not found, so whether the default is unchanged there is open.
- In the third step the twin counts what reaches the node. The node may remove known pieces too, before it writes to the store.
- Each server's own program that removes known pieces is drawn as one block for all twenty.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every terabyte is on one road on every step
- the old way takes twenty hours
- sent straight the node has orders and no data
- a server that cannot reach the store is still protected
- with the node off nothing is protected although it carried nothing
- the first night sends everything on either road
- eight servers fill the nodes night

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
