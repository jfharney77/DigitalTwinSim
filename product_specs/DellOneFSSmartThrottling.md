# OneFS SmartThrottling: lets housekeeping work as hard as it likes until people begin to wait, and listens to the people instead of the disks

- **Twin:** `DellOneFSSmartThrottling` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellOneFSJobEngine` decides how many jobs may be in the house at once. The spec for `DellPowerStorePerformancePolicy` ranks volumes against each other. This one is about how hard a job that is already in the house may work, and by what it can tell that it is too much.

## The idea

A file system has to clean up now and then, and it does it on the same disks from which people are reading. If it works too hard, they wait. If it holds back, it is never finished. The old way was to give each job a pace, low, medium or high, and to look now and then at how busy the disks are. But busy disks aren't a bad thing in themselves. At night they may be as busy as they like, for nobody is there. What one really wants to know is how long somebody has to wait for a file. SmartThrottling measures just that. As long as people are served quickly, housekeeping may take on more. When the waiting comes near a limit, it takes on no more, and beyond it, it lays work down. It is a good helper, who steps aside as soon as someone wants to pass. And there lies the catch, for in a corridor where someone always wants to pass, the floor stays unswept.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It watches how long the clients' requests take. Near the limit the Job Engine stops adding work, and beyond it, it puts workers to rest | read in Dell's paper on the Job Engine, summarised ([paper](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-job-engine-1)) |
| If there are no clients, a second gauge watches the disks, so that jobs don't take everything | read in the same paper |
| It is switched off by default in OneFS 9.8, and recommended to those whose work has suffered from jobs | read in the same paper |
| The goal for reading and for writing is 12 ms each, and 10 ms for the wait at a disk | read in the same paper |
| A medium job gets 12 ms on top, a high one 24 | read in the same paper |
| For a medium job it begins to brake at about 20 ms and brakes hard at 24. For a high one it is 30 and 36 | read in the same paper |
| The limits are the same for the whole cluster. All-flash clusters often do well with less than 12 ms | read in the same paper |
| It makes jobs take longer. By how much, the paper doesn't say | read in the same paper |
| Switching it on or off restarts the Job Engine. Running jobs pause and go on where they were | read in the same paper |
| The shares of the disks and the waiting times in the trace | illustrative |

**Added up:** 12 and 12 are 24 ms, 12 and 24 are 36. The brake begins at five sixths of that, at 20 and at 30.

## The picture

No address of a picture was seen. Use a drawing of a corridor with a sweeper and people passing. Do not copy anything.

## The map

A long corridor has a counter at its end, where people fetch files. **A sweeper works in the corridor with a broom that can be made wide or narrow.** At the counter hangs a clock that shows how long the last person waited. **A string leads from the clock to the broom. At 20 it grows no wider, and at 24 it shrinks almost to nothing.** An older string leads from the floor to the broom, and it only knows how much is being trodden on. **At night the corridor is empty, the clock stands at nothing, and the broom fills the whole width.** On the wall is a dial for low, medium and high. For high the marks on the clock slide to 30 and 36. **At the far end lies a heap of dust that shows how much is left to do.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-clock-at-the-counter`. **Ledger:** 100 shares of what the disks can do in a minute: for people, for housekeeping, idle. The total is 100 on every step.

| Step | What happens | People / housekeeping / idle | Wait at the counter |
|---|---|---|---|
| 1 | Noon, a medium job, SmartThrottling off | 55 / 45 / 0 | 28 ms |
| 2 | The same noon, switched on | 70 / 15 / 15 | 19 ms |
| 3 | Night, nobody there, the same job | 0 / 85 / 15 | none |
| 4 | Noon, the job is set to high | 60 / 35 / 5 | 29 ms |
| 5 | A cluster that is as full as at noon day and night | 85 / 3 / 12 | 23 ms |

Step 2 makes the claim: people get more, although nobody told the job what time it is. Step 3 shows that it isn't simply slower. Step 5 is the cost. With 3 shares instead of 85 the job needs 28 times as long as at night, and nothing reports a fault, for everything is working as intended.

## Components, builds and tour

- **Categories:** broom, clock, string, old string, dial, counter, heap of dust, night.
- **Builds:** An office cluster with quiet nights. A cluster that is never quiet. An all-flash cluster with a lower goal.
- **Signature step:** `the-broom-listens-to-the-clock`
- **Question:** SmartThrottling is on, and a tiering job hasn't finished for a week. Nothing is broken. Why? A: the people never wait short enough for it to get going. B: it only runs at weekends. C: the disks are too slow for tiering. Answer: A.

## Tests that only this twin has

- The three figures add to 100 on every step.
- With no clients, the wait at the counter never brakes a job.
- For the same wait, a high job never brakes before a medium one.
- Switching it on doesn't make a job begin again.

## Open questions

- Is it still off by default in the newest OneFS? The paper speaks of 9.8.
- How are the repair after a dead disk and SmartThrottling reconciled? It would be bad if a repair stepped aside for a week. The paper read doesn't make this clear, and it must be asked before step 5 is built.
- The figures for a low job weren't in the part that was read. 12 ms with nothing on top would fit, but that is inferred.
