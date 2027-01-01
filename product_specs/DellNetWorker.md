# NetWorker: runs the backup without carrying it, because each machine sends its own new data straight to the store

- **Twin:** [`DellNetWorker/`](../DellNetWorker/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` is about the store and the copy no attacker can reach. This one is about the road to it, and who is on that road.

## The idea

For a long time a backup went through a machine in the middle. Every server sent its files to that machine, and it wrote them to disk or tape. When the company grew, the machine in the middle became the reason the night was too short. NetWorker still has it, and calls it a storage node. Since the store is on the network too, the servers no longer have to go through it. Each one works out by itself which pieces the store already has, and sends the rest straight there. The node keeps the keys: it manages the store's devices and handles no data. So it has almost nothing to do and cannot be missed, which is easy to forget.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With Client Direct, backups and restores "bypass the NetWorker storage node, which eliminates a potential bottleneck" | read from Dell, summarised ([data handling, 19.8](https://www.dell.com/support/manuals/en-us/networker/nw_p_ddboost_int_guide_19.8/client-direct-data-handling?guid=guid-27b75ec2-a097-461b-ace4-718e926a23cf&lang=en-us)) |
| "The storage node manages the devices that the clients use but does not handle the backup data" | read from the same page |
| It is on by default. A client with no direct connection to the store uses the old way by itself | read from Dell, summarised ([environment, 19.10](https://www.dell.com/support/manuals/en-us/networker/networker_datadomainboost_integration_guide_19.10/client-direct-deduplication-environment?guid=guid-4481630b-ff35-431e-9c49-4b52e2f00829&lang=en-us)) |
| Software on the client removes what the store already has before sending | read from the same page |
| "Up to 98%" less network traffic with a Data Domain, by Dell's claim | read in Dell's entry on Amazon's marketplace, summarised ([NetWorker Virtual Edition 19.14](https://aws.amazon.com/marketplace/pp/B07FSQY1C9)). The entry has a 90-day trial |
| Without the storage node no backup starts | inferred from its managing the devices. To check with Dell before building |
| 20 servers with 2 TB each, one part in twenty new since last night, a node that passes on 2 TB an hour | illustrative |

**Added up:** 20 x 2 = 40 TB. Through one node at 2 TB an hour that is 20 hours, which is not a night. One part in twenty is 2 TB, 0.1 from each server.

## The picture

- **The old way and the new one side by side:** [Dell's page](https://www.dell.com/support/manuals/en-us/networker/networker_datadomainboost_integration_guide_19.10/client-direct-deduplication-environment?guid=guid-4481630b-ff35-431e-9c49-4b52e2f00829&lang=en-us), [the drawing](https://dl.dell.com/content/guides/public/Html/networker_datadomainboost_integration_guide_19.10/images/GUID-73B1081C-AC34-40FC-9F77-DC71BA203F7A-low.png).

The address comes from Dell's page; the drawing was not looked at. It shows how the parts are connected and not a machine. Pair the client, the storage node and the store. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Left: twenty servers. Right: **the store**. Between them, on the upper road, **the storage node**, and on the lower road nothing. Above, the NetWorker server with its list of what was saved when. Thick lines are data and thin ones are orders. Each server has **a small sieve** where known pieces are dropped. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `night`. **Ledger:** TB to be protected tonight: sent through the node, sent straight to the store, already there and not sent, left unprotected. The total is 40 on every step.

| Step | What happens | Node / straight / not sent / unprotected (TB) |
|---|---|---|
| 1 | The old way. Everything goes through the node and takes 20 hours | 40 / 0 / 0 / 0 |
| 2 | Client Direct. Each server sends its own 0.1 TB, all at once | 0 / 2 / 38 / 0 |
| 3 | Two servers sit behind a firewall and cannot reach the store. They fall back to the node, and nobody is told | 4 / 1.8 / 34.2 / 0 |
| 4 | The node is switched off, since it carried nothing. No backup starts | 0 / 0 / 0 / 40 |
| 5 | The node is back | 0 / 2 / 38 / 0 |

Step 2 makes the claim. Step 4 is the catch. Another cost does not show in the ledger: the sieve runs on the twenty servers, so they do the work that the machine in the middle used to do.

## Components, builds and tour

- **Categories:** the server with the list, storage nodes, clients, the store, sending straight or through the node, first backup and later ones, databases, tape, restores, the older and the newer Dell backup programs.
- **Builds:** A university with 300 servers of every age, a tape library and one Data Domain, where some clients will always need the node. A company with only virtual machines, which may be better served by a newer product.
- **Signature step:** `carries-nothing-cannot-be-missed`
- **Question:** With Client Direct on, last night's backup sent no data through the storage node. Can you switch it off? A: yes. B: no, it still manages the store's devices. C: only at night. Answer: B.

## Tests that only this twin has

- The four figures add to 40 TB on every step.
- In step 2 the node's data is zero and its orders are not.
- A server that cannot reach the store is still protected in the trace, by the other road.
- The very first night sends all 40 TB, whichever road it takes. A test runs it.

## Open questions

- Whether a backup that is already running goes on when the node stops. Step 4 speaks only of new ones.
- In step 3 the node could also remove known pieces before it writes. The twin counts what reaches the node, and the page should say so.
- Whether the program warns when a client falls back. If it does, "nobody is told" is wrong.
- The guides read are for 19.8 and 19.10, and 19.14 is the current version. Check that the default is unchanged.
