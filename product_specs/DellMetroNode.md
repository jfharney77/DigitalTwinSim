# Dell metro node: stands between the servers and their storage, so that a whole array can be swapped at noon

- **Twin:** [`DellMetroNode/`](../DellMetroNode/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellPowerStore1200T`](DellPowerStore1200T.md) keeps one volume in two sites, and `DellPowerStoreElite` lets a new array join its own kind. Here the old array and the new one may come from different makers, and neither knows of the other.

## The idea

Every five to seven years the storage in a data centre gets old. The new array stands beside it, everything has to go across, and every server knows the old one by name. So there is a weekend with a plan, pizza and an interruption. The metro node ends this by coming in between. It is a pair of servers through which all requests to the storage run from then on. The servers see only a disk that the metro node shows them. What lies behind it is its own affair. It can put a new array beside the old one, let a mirror grow, and when both are equal it lets go of the old one, at noon on a Tuesday. The price is paid at the beginning and then for ever. To get between them there is one last interruption. And from that day no byte reaches a server without having gone through it.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It moves data between arrays without interruption, and is meant among other things for renewing storage | read from Dell, summarised ([solution brief H19316](https://www.delltechnologies.com/asset/en-ie/products/storage/briefs-summaries/h19316-metro-node-appliance-sb.pdf)) |
| Behind it may stand PowerMax, PowerStore, Unity XT and PowerVault, some older Dell arrays and many from other makers | read from Dell, summarised ([spec sheet H18593](https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h18593-metro-node-ss.pdf)) |
| Two nodes in 6U or four in 14U. With two nodes there are eight 32G ports to the servers and eight to the arrays | read in the same sheet |
| Up to 12,000 storage volumes, of 64 TB at most each | read in the same sheet |
| The volume that the server sees doesn't change while its data moves to another array | read from Dell, summarised ([paper on PowerStore, metro node and Oracle](https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-node-with-oracle)), in a copy from 2026-12-01 |
| A move is a mirror for a time. When both sides are equal, one lets go of the old one | read in Dell's forum, summarised ([thread on VPLEX](https://www.dell.com/community/en/conversations/vplex/using-vplex-for-storage-upgrade/647f793df4ccf8a8de7549e4)), the product before it |
| Used across two sites, it keeps both equal, over links with 5 ms or less there and back | read in the Oracle paper |
| Dell still brought out security updates for it in August 2026 | read on Dell's support page, summarised ([mn-216](https://www.dell.com/support/product-details/en-ca/product/dell-mn-216/resources/articles)), in a copy from 2026-10-30 |
| Putting it in costs one interruption for each server | inferred, since the server has to be shown a new disk. To be checked |
| 100 TB, one renewal every five years | illustrative |

**Added up:** Three renewals in 15 years are three interruptions without it. With it there is one, on the first day. After the first renewal both ways stand at one, so the gain only begins with the second. The 6U are in the rack for all 15 years.

## The picture

No address of a picture was seen. Use a drawing of a counter between two rooms. Do not copy anything.

## The map

On the left stand the servers, and on the right two storage arrays, one worn and one new. **Between them runs a counter across the whole picture, and there is no way round it.** On the counter's left side lies a disk with a name on it. **On its right side two threads lead from the same disk, one to the old array and one to the new.** The thread to the new one gets thicker as the mirror fills. **When both are equally thick, a pair of scissors cuts the old one, and on the left nothing moves.** Two people stand behind the counter, and if one drops out the other goes on. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `swap`. **Ledger:** 100 TB of data: only on the old array, on both, only on the new one. The total is 100 on every step.

| Step | What happens | Old / both / new | Interruptions so far |
|---|---|---|---|
| 1 | The servers talk to the old array directly | 100 / 0 / 0 | 0 |
| 2 | The metro node goes in between, on a Saturday night | 100 / 0 / 0 | 1 |
| 3 | The new array is connected, and the mirror grows | 60 / 40 / 0 | 1 |
| 4 | Both sides are equal | 0 / 100 / 0 | 1 |
| 5 | On Tuesday at noon the old one is let go and carried out | 0 / 0 / 100 | 1 |

Step 5 makes the claim, and its last column does not move. Step 2 is the cost, and in it no data has moved at all. Whoever only wants to renew once has gained nothing. They have moved the weekend forward and own two more servers.

## Components, builds and tour

- **Categories:** nodes, ports to the servers, ports to the arrays, volumes, mirror, letting go, witness, second site, rack space.
- **Builds:** One site with an array from another maker that has to go. Two sites that are kept equal. A single PowerStore cluster, which can do this among its own kind and needs none of it.
- **Signature step:** `the-old-array-leaves-at-noon`
- **Question:** In which step is the work of the servers interrupted? A: when the metro node goes in. B: when the old array is let go. C: while the mirror grows. Answer: A.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The old array is only let go when nothing lies on it alone.
- The number of interruptions never rises after step 2, however many arrays come and go.
- Every request goes through the metro node from step 2 on.

## Open questions

- Is it still sold in 2026 or only supported? The updates speak for support. No page was read that names an end of sale.
- How much time does the way through the counter add to a request? The brief speaks only of no load on the array, which is something else.
- Can a disk with data on it be taken over as it is? For the product before it this was usual, but it was not read for this one.
