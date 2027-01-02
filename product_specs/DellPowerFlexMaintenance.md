# PowerFlex maintenance modes: lets a server step out in a moment and goes without a second copy, or copies for hours first

- **Twin:** `DellPowerFlexMaintenance` · **Family:** platform · **Status:** proposed
- **Nearest twin:** `DellPowerFlex` rebuilds when a server is lost. `DellPowerFlexPublicCloud` keeps room for a zone that goes dark. `DellOpenManageVMware` updates eight servers one by one while the machines move aside. `DellAX770` keeps four copies so that two things may go wrong. Here nothing has gone wrong yet, and the question is how to send one server out without inviting it.

## The idea

A cluster of storage servers keeps every piece of data twice, and never on the same server. One of them is to get new firmware and will be away for twenty minutes. It can step out at once. It takes its data along, or rather it leaves them lying, and the others serve from the second copies. On its return it is told what has changed meanwhile, and that is all. But for twenty minutes a part of the data exists only once within reach. If another server fails just then, everything that these two had in common can't be reached by anyone. The other way is a careful one. Before the server goes, the others make a third copy of all that it holds. That takes a good while and needs free room, and then it may stay out as long as it likes. Dell's rule is half an hour. Below that one takes the risk, above it one takes the time. Nothing ever happens in those twenty minutes, except once.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In instant mode the data stay on the server, nothing is rebuilt, and for a time only one copy can be reached. Dell calls that the main disadvantage | read from Dell, summarised ([InfoHub](https://www.dell.com/en-us/infohub/articles/dell-powerflex-maintenance-modes)) |
| "If the maintenance window is expected to be longer than 30 minutes, an alternative maintenance option is preferred." | quoted from the same page |
| In protected mode a temporary third copy is made on the others first. It is slower to enter and just as fast to leave. It needs more free room | read on the same page |
| On return only what has changed is brought over, in both modes | read on the same page |
| A third way: take the server out of the cluster altogether and add it again. That is slow in both directions | read on the same page |
| If another server fails in instant mode, data can be out of reach, and in the worst case lost | read on the same page |
| 11 servers with 110 TB of data, each piece on two of them, spread evenly | illustrative |

**Added up:** 11 servers make 55 pairs, and 110 TB over 55 pairs are 2 TB a pair. Each server is in 10 pairs, so it holds 20 TB. If two are away, the 2 TB of their pair are out of reach. 18 and 18 have one copy, and 72 have two: 72 + 36 + 2 = 110.

## The picture

No address of a picture was seen. Use a drawing of a round dance from which one person steps out. Do not copy anything.

## The map

Eleven people stand in a circle, and from each to every other a thread is stretched. On each thread hangs a small parcel, and both ends hold it. **One person has let go of their ten threads and is sitting at the edge with a cup.** The ten parcels now hang by one end. **Opposite, someone stumbles. One single thread runs between that person and the one with the cup, and its parcel lies on the floor.** Nobody else can reach it, though it isn't broken. Beside that is a second circle. **There the ten threads have been tied to other people before the one with the cup sat down, and everyone holds a bit more.** On the wall hangs a large clock with a red mark at thirty minutes. **Under the first circle lies a small hourglass, and under the second a large one, and the large one runs before the break, not during it.** In the corner stands a third circle that has closed up, with ten people, and one is standing outside with a suitcase. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-steps-out`. **Ledger:** the 110 TB of data: with two copies within reach, with one, with none. The total is 110 on every step.

| Step | What happens | Two / one / none | None, if the third copy had been made first |
|---|---|---|---|
| 1 | All eleven are there | 110 / 0 / 0 | 0 |
| 2 | One steps out in instant mode | 90 / 20 / 0 | 0 |
| 3 | In the twelfth minute another one fails | 72 / 36 / 2 | 0 |
| 4 | The first is called back in a hurry | 90 / 20 / 0 | 0 |
| 5 | The others have rebuilt what the second one held | 110 / 0 / 0 | 0 |

Step 3 makes the claim: 2 of 110 are gone, and that sounds like little. But a volume is spread over all the servers, so nearly every one of them has a hole somewhere. For the programs on it that isn't two percent but a standstill. The last column costs something too. Twenty terabytes must be copied first, and there has to be room for them. If it is done for each of the eleven in turn, a job of an afternoon becomes one of several nights. That is why both doors exist. The rule of thirty minutes doesn't say that the quick one is safe. It says how long one may keep one's fingers crossed. And a server that doesn't come back after its update turns a short break into a long one, in the wrong mode.

## Components, builds and tour

- **Categories:** circle of people, thread, parcel, cup, hourglass, clock with a mark, suitcase.
- **Builds:** Instant and nothing happens. Instant and another one fails. Protected and another one fails. Protected without enough room. Taken out altogether.
- **Signature step:** `the-thread-between-these-two`
- **Question:** A server of a storage cluster is to be away for three hours. Each piece of data is there twice. What is wise? A: let it go at once. B: let the others make a further copy of its data first. C: switch off all the servers. Answer: B.

## Tests that only this twin has

- The three figures add to 110 on every step.
- With one server away nothing is ever out of reach.
- What is out of reach is exactly the share of the pair that is missing.
- In protected mode the break doesn't begin until the third copy is complete.

## Open questions

- From which version on does the protected mode exist? Dell's page was summarised with 3.6, and the guide for 3.5 seems to have it too. To be read again before building.
- PowerFlex 5 may protect data in another way than with two copies. Then the whole sum changes, and the twin needs a version in its title.
- How fast is a third copy of 20 TB made? No figure is known here, so the trace names none.
- What happens in protected mode if there isn't enough room? The page has a formula for it. Presumably the cluster refuses, and that was not read.
