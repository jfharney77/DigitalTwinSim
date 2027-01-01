# PowerVault ME52 controller: falls once, gets up and walks more slowly from then on, so that it won't fall again

- **Twin:** `DellVaultMemoryStepDown` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellMixedMemorySpeed` has one slow module that slows the rest. `DellPowerLossThrottle` slows a server while a cord is out. `DellPowerProtectDD9410` has a second controller that takes over. Here the machine lowers its own speed after an accident, keeps it low for good, and tells nobody to come and repair it.

## The idea

A storage box has two controllers, and if one fails the other does all the work. In a few of these boxes it happened that a controller restarted for no visible reason. The other took over, the first came back, and some time later it happened again. What Dell did about it isn't a new part. It is a rule for the controller: if you fall, get up, and from now on set your memory to run a tenth slower. That tenth seems to be enough to keep it on its feet. Reading isn't touched, and writing so little that hardly anybody will notice. What remains is a box whose two halves no longer match, one at the old pace and one at the new, with a line in the log that looks like a fault and isn't one. The person who reads it wants to replace something. There is nothing to replace. The slower pace is the repair.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With firmware ME5.2.0.2.0 a controller of an ME5212, ME5224 or ME5284 that meets a certain rare instability restarts and lowers its memory from 1333 to 1200 MHz. The lower pace stays | read from Dell, summarised ([article 000515892](https://www.dell.com/support/kbdoc/ar-qa/000515892/)) |
| The firmware came out on October 9, 2026. Installing it changes no speed by itself | read in the same article |
| Each controller does this alone. One can run at 1333 and the other at 1200 | read in the same article |
| Before that, a few boxes had unexpected restarts of a controller, and the other took over | read in the same article |
| Reading is unaffected, and writing may be slowed a very little | read in the same article |
| The entry in the log is Event 698. It is for information, and the controller doesn't need to be replaced | read in the same article |
| While the one restarts, the partner keeps the data within reach | read in the same article |
| That both controllers fall in the same box, one after the other | illustrative. Dell speaks of a small number of systems |
| 24 volumes, half with each controller | illustrative |

**Added up:** 1333 to 1200 is 133 less, and that is a tenth. The 24 volumes are 12 and 12, and while one controller restarts they are 0 and 24.

## The picture

No address of a picture was seen. Use a drawing of two waiters with a tray each. Do not copy anything.

## The map

A dining room with 24 tables and two waiters, who look after twelve each. **On each waiter's wrist is a dial that shows the pace, and at first both stand at the same mark.** In one place on the floor is a spot that nobody can see. **When a waiter slips there, the other takes all 24 tables, and the first gets up and turns their own dial down by one notch.** The dial has a catch, and it doesn't turn back. On the wall hangs a book, and in it stands who has changed pace and when. **Beside the entry is a green tick and not a red cross.** The guests in the room notice nothing. Their water comes as fast as ever, and only the plates that go back to the kitchen take a moment longer. By the door stands somebody with a toolbox who has read the book and is looking for the broken part. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-notch-slower-for-good`. **Ledger:** the 24 volumes: served by controller A, served by controller B, served by nobody. The total is 24 on every step.

| Step | What happens | A / B / nobody | Memory of A / of B in MHz |
|---|---|---|---|
| 1 | The box works with its new firmware | 12 / 12 / 0 | 1333 / 1333 |
| 2 | A meets the rare condition and restarts. B takes everything | 0 / 24 / 0 | restarting / 1333 |
| 3 | A comes back with its memory a tenth slower and takes its half | 12 / 12 / 0 | 1200 / 1333 |
| 4 | Weeks later the same happens to B | 24 / 0 / 0 | 1200 / restarting |
| 5 | B is back, and the two match again | 12 / 12 / 0 | 1200 / 1200 |

Step 3 makes the claim: the volumes are spread exactly as at step 1, and one controller is no longer what it was. Nothing in the daily work shows it. It is a repair that leaves the patient a little weaker on purpose. The cost is a tenth of the memory's pace for good, and a question that the log raises with everybody who reads it. And it works only once. If the restarts go on after that, the rule has nothing left to give, and then it is indeed time to call Dell.

## Components, builds and tour

- **Categories:** waiter, table, dial, hidden spot, book, green tick, toolbox.
- **Builds:** Old firmware that falls again and again. New firmware and no fall. One fall. A fall on each side.
- **Signature step:** `the-slower-pace-is-the-repair`
- **Question:** After a restart one controller shows 1200 MHz and its partner 1333. What should be done? A: replace the slow controller. B: nothing, because it slowed itself down to stay up. C: switch the box off. Answer: B.

## Tests that only this twin has

- The three figures add to 24 on every step, and the third is always 0.
- A controller's pace changes only through a restart of its own.
- No step raises a pace again.
- One controller's fall leaves the other's pace as it was.

## Open questions

- What exactly is the instability? Dell says that it concerns few systems and lowers the memory's speed against it, and it doesn't explain the fault itself.
- The message in the log, as the article shows it, names a change to 1333 MHz from 0 and not to 1200. Perhaps it also appears at an ordinary start. Somebody with a box should look.
- Is there a way back, say after a controller has been exchanged or with later firmware? The article says that the pace stays and no more.
- The smaller sisters ME5012, ME5024 and ME5084 got another cure. The twin shouldn't show this rule for them.
