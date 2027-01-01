# PowerStore import: moves a volume while it is being used, and keeps the old one up to date so that you can still turn back

- **Twin:** [`DellPowerStoreImport/`](../DellPowerStoreImport/README.md) · **Family:** storage · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerStoreElite` lets a new appliance join a cluster of its own kind. The spec for `DellMetroNode` also swaps an old array for a new one while people work, with a pair of servers that stays in between. Here nothing is in between. The new system does it itself, and the idea is the way back, which lasts until one button is pressed.

## The idea

Everybody who buys a new storage system has an old one with everything on it. Copying is the easy part. The hard part is that people go on working. What was copied in the morning is out of date by noon. One could close on a Friday evening, copy all weekend and pray. This function does it the other way round. First the servers are led to the new machine, though it is still empty. If they ask for something that isn't there yet, it fetches it from the old one. Meanwhile it copies the rest in the background. And everything new is written twice, to itself and to the old one. This last thing looks like a waste, as the old one is to be scrapped anyway. It is the most important part. It means that the old machine is as good as the new one at every moment. If anything is wrong on the third day, one turns back and has lost nothing. Then somebody presses the last button, and from the next write on the old one is a museum.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| When the import begins, the servers' paths are turned from the old system to the PowerStore. It copies in the background, and new writes are also passed on to the old system, to keep the way back open | read from Dell, summarised ([paper on migration](https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies)) |
| The last step is allowed only when both are equal. After it the copying and the passing on stop, and there is no way back | read in the same paper |
| If it is cancelled before, everything that was copied is removed, and the old one is in charge again | read in the same paper |
| Without interruption it works only with a helper program on each server, which may need a restart to be installed. Without the helper there is a short interruption at the start | read in the same paper |
| Dell's Unity, SC, PS, VNX2, XtremIO, VMAX3 and PowerMax can be the old system, and NetApp's AFF. From PowerStoreOS 4.0 there is a general way for others | read in the same paper |
| Reads of something that hasn't been copied yet are fetched from the old system | from memory |
| A volume of 10 TB. In the days that both are equal, 1 TB of it is written anew | illustrative |

**Added up:** Before the start all 10 TB are only on the old system. When both are equal, 10 are on each, so 20 TB are taken up for 10. A day after the last step, with 1 TB written, 9 are still the same on both and 1 is only on the new one.

## The picture

No address of a picture was seen. Use a drawing of two houses, and a removal van that drives in both directions. Do not copy anything.

## The map

On the left is an old storage system, and on the right a new one. Above them are the servers. **Their lines end at the new one from the first day on.** Between the two there are two arrows. **The thick one goes from left to right and gets thinner as the copy goes on. The thin one goes from right to left, and it never stops: every new write is carried back to the old house.** Under the old house a sign says "still as good". **Between them stands a gate that is open, with a button beside it that lights up only when both are equal.** If one presses it, the thin arrow ends, the gate falls shut, and the sign under the old house gets a date. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `both-ways`. **Ledger:** 10 TB: only on the old system, the same on both, only on the new one. The total is 10 on every step.

| Step | What happens | Old / both / new (TB) | Can one turn back? |
|---|---|---|---|
| 1 | The servers are turned to the new system | 10 / 0 / 0 | yes |
| 2 | Half has been copied, and people are working | 5 / 5 / 0 | yes, nothing would be lost |
| 3 | Both are equal, and the button lights up | 0 / 10 / 0 | yes, nothing would be lost |
| 4 | One waits three days, and 1 TB is written anew, to both | 0 / 10 / 0 | yes, nothing would be lost |
| 5 | The button is pressed, and another 1 TB is written | 0 / 9 / 1 | no |

Step 4 makes the claim: after three days of work on the new system the old one is missing nothing. Step 5 is the cost. One has to give up the way back to be rid of the old machine, and nobody can say when is the right day.

## Components, builds and tour

- **Categories:** old system, new system, paths, background copy, passing back of writes, button, helper program, cancelling.
- **Builds:** With the helper on each server, without interruption. Without it, with a short pause at the start. An old system of another maker, by the general way.
- **Signature step:** `the-old-one-still-counts`
- **Question:** The servers have been working on the new system for two days. Why does it still write everything to the old one as well? A: as a backup for ever. B: so that one can turn back without losing anything. C: because the old one is faster. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- Before the last step nothing is ever only on the new system.
- The button never lights up as long as anything is only on the old one.
- After the last step the part that is the same on both never grows.

## Open questions

- Does each write wait for both systems? If so, the new and fast system is only as fast as the old one until the last day. The paper as read doesn't say.
- Can one leave it in step 4 for weeks? No limit was read.
- What happens if the old system fails in the middle? In step 2, half of the data is only there.
