# PowerEdge mixed memory speeds: can make a server slower by replacing a dead module than by leaving it out

- **Twin:** `DellMixedMemorySpeed` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR6715` slows its memory with a second module on each channel. `DellPowerEdgeR7615` has modules whose label is faster than the processor allows. This one is about a single module that sets the pace for fifteen others.

## The idea

There are sixteen memory modules in a server, and each can do 5600 million transfers a second. One dies. In the drawer there is another one of the same size that came out of last year's server, and it can do 4800. It fits in the slot. The server starts, counts, finds all its memory again and doesn't complain. The repair has worked. But modules in one server don't each run at their own speed. They agree on one, and it is the one that the slowest can keep up with. So fifteen good modules run slower from now on, because the sixteenth can't do better. If one adds it up, it is odd. The dead module had cost one sixteenth of the speed. The repair costs more than twice that. Whoever looks at the amount of memory sees a server that is whole again. Whoever looks at how fast the work goes sees one that was quicker with a hole in it.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "If memory modules with different speeds are installed, they operate at the speed of the slowest installed memory module(s)" | quoted from Dell's service manual for the R760xa, in a copy ([page 96](https://www.manualowl.com/m/Dell/PowerEdge-R760XA/Manual/705342?page=96)) |
| Mixing different sizes is not supported, nor is mixing x4 and x8 chips | read in the same manual |
| A faster module beside a slower one steps down to match it, and this goes by itself | read from Dell, summarised ([article on 3200 MT/s modules](https://www.dell.com/en-us/infohub/articles/3200mt-s-dimm-support-for-poweredge-servers)). It is about an earlier generation |
| Dell's service replaces parts "with like or better" | read in the same article |
| Modules of 5600 are meant for the 5th generation of Xeon in this family. With the 4th one uses 4800 or less | read from a Dell moderator in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/error-on-ddr5-ram-5600-r760/678b9eb4efb69d2956649444)) |
| A module moves 8 bytes at a time, so 5600 gives 44.8 GB/s and 4800 gives 38.4 | arithmetic |
| Sixteen modules, one to a channel, and work that is limited by memory speed | illustrative |

**Added up:** 16 x 44.8 = 716.8 GB/s. Without the dead one: 15 x 44.8 = 672. With the slower one in its place: 16 x 38.4 = 614.4. The hole costs 44.8 and the repair costs 102.4. These are ceilings and not measurements.

## The picture

No address of a picture was seen. Use a drawing of sixteen rowers in a boat. Do not copy anything.

## The map

A long boat with sixteen seats and sixteen people rowing, seen from above. **All oars go into the water at the same moment, because somebody at the stern calls the stroke.** One seat becomes empty, and the boat goes on, a little slower. **Then somebody from another crew climbs into it, with a shorter breath.** **The caller looks along the row, finds who can do the least, and calls for everybody at that pace.** On the bank there are two boards. **One shows how many are rowing, and it says sixteen again.** The other shows how far the boat gets in a minute, and its number has gone down for a second time. On fifteen backs there is still a shirt with "5600". The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-pace-for-all`. **Ledger:** sixteen modules: running at the speed on their label, held below it, dead. The total is 16 on every step.

| Step | What happens | At their label / held back / dead | Ceiling in GB/s |
|---|---|---|---|
| 1 | Sixteen modules of 5600 | 16 / 0 / 0 | 716.8 |
| 2 | One dies, and the server runs on without it | 15 / 0 / 1 | 672.0 |
| 3 | One of 4800 from the drawer takes its place | 1 / 15 / 0 | 614.4 |
| 4 | One of 5600 takes its place instead | 16 / 0 / 0 | 716.8 |
| 5 | The other way round: one of 5600 among fifteen of 4800 | 15 / 1 / 0 | 614.4 |

Step 3 makes the claim: the memory is whole again and slower than with the hole. The size on the board comes back from 15 to 16, and that is worth something if the programs need the room. Then the slower module is the right choice for the night, and the right one is ordered in the morning. Step 5 shows the harmless case. A better part in an older server costs nothing except what one paid for it.

## Components, builds and tour

- **Categories:** module, channel, label, caller, board for size, board for speed, drawer.
- **Builds:** All alike. One missing. One slower. One faster among slower ones.
- **Signature step:** `whole-again-and-slower`
- **Question:** In a server with sixteen modules of 5600 one is replaced with one of 4800. How many now run at 5600? A: fifteen. B: eight, the ones on the other processor. C: none. Answer: C.

## Tests that only this twin has

- The three figures add to 16 on every step.
- The speed of all modules is always the lowest label among those that work.
- The ceiling in step 3 is lower than the one in step 2.
- A module that is faster than the rest never changes the ceiling.

## Open questions

- May a server of this kind run with fifteen modules at all? Dell prescribes which slots are filled together. It may turn off more than the dead one, or refuse the arrangement. Then step 2 would be lower, and the claim has to be worked out again.
- Does the slowest module set the pace for both processors or only for its own? The manual's sentence reads like all of them.
- Does the server say anything? A note in the log about the lower speed would be the thing to look for, and none was read.
- Few programs are limited by memory speed alone. The twin has to say that the ceiling isn't the speed of the work.
