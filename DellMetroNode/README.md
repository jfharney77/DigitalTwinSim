# DellMetroNode

A twin of Dell metro node. Its one idea: **A pair of servers between the hosts and the storage, so that an old array can be swapped for a new one at noon: one last interruption lets them in, and every byte goes through them from then on.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMetroNode.md`](../product_specs/DellMetroNode.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMetroNode        # backend :8345, frontend :5518
```

Trace endpoint: `GET /api/swap` (8 steps, the last 6 of them the act, `swap`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-old-array-leaves-at-noon` (`#tour/the-old-array-leaves-at-noon`); the beat before it, `both-equal`, carries the question.

## The act

Where the data are, in TB. The rows add to the last column on every step.

| Step | Label | Only on the old array | On both arrays | Only on the new array | All the data |
|---|---|---|---|---|---|
| 2 | Straight to the old array | 100 | 0 | 0 | 100 |
| 3 | The metro node goes in between | 100 | 0 | 0 | 100 |
| 4 | A new array, and a mirror that grows | 60 | 40 | 0 | 100 |
| 5 | Both arrays hold everything | 0 | 100 | 0 | 100 |
| 6 | At noon the old array is let go | 0 | 0 | 100 | 100 |
| 7 | The day after, the counter stays | 0 | 0 | 100 | 100 |

Under the map the reader sets "Copied to the new array" (3 choices) and "The old array" (2 choices) and "Renewals of the storage in all" (5 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Move data non-disruptively between Dell storage arrays and non-Dell storage arrays without any downtime for the host." "The virtual volumes retain the same identities, and the same access goes to the host." [Dell Metro node 9.1 Product Guide, Metro node overview](https://www.dell.com/support/manuals/en-us/dell-mn-216/mn_p_product_guide_9.1/metro-node-overview?guid=guid-d39e7876-74f8-48f1-b3fc-971064bda7a5&lang=en-us), read 2026-12-30.
- "Deploying metro node after the Oracle database is in production will cause an application outage." Across two sites the links may take 5 ms at most, there and back. Writes go through to the disks before they are confirmed. [Dell PowerStore, metro node with Oracle](https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-node-with-oracle), read 2026-12-30.
- Model mn-216: two machines in 6U or four in 14U, which bring two network switches along. With two there are eight ports of 32 gigabits to the servers and eight to the arrays. PowerMax, PowerStore, Unity XT, PowerVault and many other makers' arrays may stand behind it. [Dell metro node spec sheet, H18593](https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h18593-metro-node-ss.pdf), read 2026-12-30.
- Up to 12,000 storage volumes, of 64 TB at most each. [Dell metro node spec sheet, H18593](https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h18593-metro-node-ss.pdf), read 2026-12-30.
- Renewing storage is one of the uses that Dell names for it. [Dell metro node solution brief, H19316](https://www.delltechnologies.com/asset/en-ie/products/storage/briefs-summaries/h19316-metro-node-appliance-sb.pdf), read 2026-12-29.
- "All device migrations are synchronous." A migration can be paused or canceled until it is committed. [Dell metro node Administrator Guide](https://dl.dell.com/topicspdf/dell-emc-metro-node_Administrator-Guide6_en-us.pdf), read 2026-12-30.
- A move is a mirror for a time: "the commit step detaches the source leg of the RAID 1". From a thread about VPLEX, the product before it. [Dell Community, using VPLEX for a storage upgrade](https://www.dell.com/community/en/conversations/vplex/using-vplex-for-storage-upgrade/647f793df4ccf8a8de7549e4), read 2026-12-30.
- Putting an existing disk behind it begins with "Bring down host and native LUN access". The data stay where they are, but the disk gets a new identity, so the server has to take it in again. Also about VPLEX. [Dell Community, VPLEX encapsulation](https://www.dell.com/community/en/conversations/vplex/vplex-encapsulation/647f565ef4ccf8a8de037796), read 2026-12-30.
- Dell's list of storage that is no longer sold, last changed on September 9, 2026, does not name the metro node. [Dell, end-of-life security support policy for storage](https://www.dell.com/support/kbdoc/en-us/000208328), read 2026-12-30.
- Security updates for it came out in August 2026. [Dell support, articles for the metro node mn-216](https://www.dell.com/support/product-details/en-ca/product/dell-mn-216/resources/articles), read 2026-12-30.
- A new PowerStore can join an existing cluster and take over volumes in a way that is "non-disruptive and transparent to the host". Then the old one can be removed from the cluster. [Dell PowerStore, clustering and high availability](https://www.dell.com/en-us/infohub/articles/dell-powerstore-clustering-and-high-availability), read 2026-12-31.

**Read elsewhere**

- The older models mn-114 and mn-215 have an end-of-life date, in 2024 and 2025. For the mn-216 there is none. [EOSL.date, Dell metro node](https://eosl.date/storage/san-storage/vendor/dell-emc/metro-node/), read 2026-12-30.
- VMware's Storage vMotion moves the disks of virtual machines from one array to another "without virtual machine downtime". A server whose storage is all virtual may need no metro node for a renewal. [VMware vSphere 8.0, migrating virtual machines](https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-vcenter-esxi-management/GUID-AB266895-BAA4-4BF3-894E-47F99DC7B77F.html), read 2026-12-31.

**Worked out from those**

- Each renewal without the metro node costs every server one interruption. With it there is one for each server in all, on the first day. Three servers and three renewals: 9 against 3.

**Chosen for this example**

- 100 TB, three servers, a renewal every five years, the days and times in the story, and the two customers on the use-case page. No Dell page read says how much time the way through the metro node adds to a request.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether it is still sold. Dell's list of withdrawn storage doesn't name it, the current spec sheet offers the mn-216, and only the two older models have end dates. Dell's full list is a spreadsheet that could not be opened here, so ask Dell before an order.
- The interruption on the first day was inferred in the spec. A Dell paper now says it for a database, and a forum answer describes the steps for the product before it.
- A disk can be taken over with its data on it. That was an open question, and the same forum answer settles it for the product before it.
- A sixth step was added on the day after, because the price of the last interruption is that every request goes through the two machines from then on.
- The tour asks what the servers do when the old array goes. The spec's question, when the interruption falls, would already be answered by the counter on the map.
- The panel asks when the old array may go, and its answer counts the interruptions over several renewals. That is where the gain begins, which one renewal can't show.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all the data are somewhere on every step
- the story in numbers
- the old array is let go only when nothing lies on it alone
- the servers stop once and never again
- from the second step on nothing goes round the metro node
- one renewal saves nothing and the second does
- in the panel the old array goes only after everything is copied

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
