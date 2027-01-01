# Unisphere for PowerMax: keeps its promise to one program by making another wait

- **Twin:** [`DellUnispherePowerMax/`](../DellUnispherePowerMax/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerMax` shows the array itself as it starts, and mentions service levels in a sentence. `PhysicsStorage` shows where a queue begins. This one is about who has to stand in the queue.

## The idea

A large array serves the bank's bookings and the copy of last year's mail at the same time. As long as there is enough for all, nobody asks who comes first. On the day when it is not enough, everything gets slower alike, the bookings too. In Unisphere, the screen with which PowerMax is run, you can give each group of volumes a rank, from Diamond to Bronze. Each rank has a time in which it should be answered. When the Diamond group comes close to its limit, the array does not work harder. It cannot. It lays a pause on every request of the lower ranks, longer and longer, until Diamond is well again. And there is a second half that few expect. Bronze is held back even when nobody else is there.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Aims for the answer: Diamond 0.6 ms, Platinum 0.8, Gold 1, Silver 3.6, Bronze 7.2. A sixth, Optimized, has none | read from Dell, summarised ([paper on service levels](https://www.delltechnologies.com/asset/da-dk/products/storage/industry-market/h17108-dell-emc-service-levels-for-powermaxos.pdf)) |
| Lower ranks get a pause when a higher one nears its limit. The pause grows step by step, to about five times the aim of the lower rank | read in the same paper |
| Silver and Bronze also have a floor. On average they are not answered faster than 3.6 and 7.2 ms, even with nothing else to do | read in the same paper |
| Optimized takes what it can get and is not held back for others. Dell advises against mixing it with the ranks | read in the same paper |
| Unisphere looks every 30 minutes at the last four hours and the last two weeks, and calls a group stable, marginal or critical | read from Dell, summarised ([KB 000022528](https://www.dell.com/support/kbdoc/en-us/000022528/how-does-the-workload-planner-function)) |
| An array that can do 400,000 requests a second, and all loads and times in the trace except the aims | illustrative |

**Added up:** 120 + 80 + 60 + 140 = 400. The longest pause for Bronze is about 5 x 7.2 = 36 ms.

## The picture

This is software. The paper has pictures of the screen, and their addresses were not seen. The machine under it is shown in the twin `DellPowerMax`. Pair the list of groups, their ranks and the coloured signs. Show it live from Dell (skill, step 8). Do not copy it.

## The map

One wide pipe with room for 400. Three streams flow into it, in three colours. **Before the pipe stands a gate for each of the lower two streams, and on the gate hangs a clock with the pause.** The Diamond stream has no gate, only **a needle that shows how near it is to its limit**. A rod leads from the needle to the gates. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `rank`. **Ledger:** the 400 thousand requests a second that the array can do: Diamond, Silver, Bronze, unused. The total is 400 on every step.

| Step | What happens | Diamond / Silver / Bronze / unused | Diamond waits, ms |
|---|---|---|---|
| 1 | A quiet morning | 120 / 80 / 60 / 140 | 0.4 |
| 2 | A large copy starts in the archive. Nobody has given out ranks | 90 / 60 / 250 / 0 | 1.2 |
| 3 | The same with ranks. The archive gets a pause | 120 / 80 / 200 / 0 | 0.6 |
| 4 | Payday. The bookings double, and the pause grows | 240 / 80 / 80 / 0 | 0.6 |
| 5 | At night the array is nearly empty. The archive still gets its answer after 7.2 ms and not sooner | 20 / 10 / 60 / 310 | 0.3 |

Steps 3 and 4 make the claim. Step 5 is the cost, and it is meant so: whoever pays for Bronze shall not get used to Diamond.

## Components, builds and tour

- **Categories:** ranks, groups of volumes, aims and floors, pauses, signs and alarms, planning before a new load, the array below, the fast memory drives with their own aims, many arrays on one screen.
- **Builds:** A provider that sells three prices from one array. A firm whose array is never more than half busy, where ranks only make things slower.
- **Signature step:** `somebody-has-to-wait`
- **Question:** The array is almost idle and a Bronze group asks for data. How fast is the answer? A: as fast as for Diamond. B: no faster than about 7.2 ms. C: it has to wait for the morning. Answer: B.

## Tests that only this twin has

- The four figures add to 400 on every step.
- A higher rank is never given a pause for a lower one.
- With every group on Optimized no pause is ever laid.
- No pause for Bronze is longer than about 36 ms.

## Open questions

- The paper is for PowerMaxOS as it was some years ago. Check the aims for today's 2500 and 8500.
- How fast the pause grows. The paper says that it rises step by step and gives no figure.
- Whether floors can be switched off for one's own company, where nobody pays by rank.
