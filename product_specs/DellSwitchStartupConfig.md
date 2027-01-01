# PowerSwitch startup configuration: a change works at once and for months, and is gone at the next restart if nobody saved it

- **Twin:** `DellSwitchStartupConfig` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellOS10Transaction` collects changes before they count. Here they count at once. `DellOS10ZeroTouch` fetches settings at the first start. The spec for `DellOS10TrialLicense` is about a licence that is missed after four months. This one is about two copies of the same settings, of which only one is seen.

## The idea

A switch has its settings twice. One copy is in its memory, and it works by that one. The other lies on its disk and is read only once, when it starts. Whoever types a change changes the first copy, and it holds in the same second. The new cameras get their network, the test is green, the ticket is closed. One more short line would have carried the change over into the second copy. Nobody typed it, and nothing looks any different for it. The switch doesn't restart for months, as a good switch should. In October there is a power cut of two seconds, and after it the switch does what it is meant to do. It reads the copy from its disk. That one is from March. Now the cameras are dark, and everybody says that the power cut has damaged the switch. It is whole. It has only forgotten what it was told and never asked to keep. And the person who told it may not work here any more.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dell's switches have at least two files of settings. The running one is what counts now, and most changes hold at once without a restart | read from Dell, summarised ([article 000121861](https://www.dell.com/support/kbdoc/en-bz/000121861/how-to-save-and-back-up-your-configuration-on-dell-powerconnect-force10-and-n-series-switches-via-cli)) |
| "The running-config is lost after the switch loses power or reboots." At the start the other one is copied over it | quoted in the same article |
| `copy running-config startup-config` saves the change | read in the same article |
| On OS10 the short form is `write memory`, and Dell's guide for a first set-up has it as a step | read from Dell, summarised ([article 000201924](https://www.dell.com/support/kbdoc/en-us/000201924/dell-emc-networking-os10-basic-switch-management-configuration)) |
| When OS10 is told to restart, it asks: "System configuration has been modified. Save?" | quoted from Dell ([article 000191944](https://www.dell.com/support/kbdoc/en-au/000191944/c&)) |
| That a power cut asks nothing | inferred |
| That the two files can be compared, to see what hasn't been saved | from memory. Nothing was read on how OS10 does it |
| 120 lines, 20 of them new, and two that are forgotten the second time | illustrative |

**Added up:** 100 lines were saved in March, and 20 came in later. From then on 120 work and 100 are kept. After the cut 100 are there. When somebody types them again from memory, 18 come back.

## The picture

No address of a picture was seen. Use a drawing of a blackboard beside a printed book. Do not copy anything.

## The map

A classroom with a large blackboard at the front. **On the board stands everything that holds today, 100 lines in print and below them 20 in chalk.** On the desk before it lies a thick book that is shut. **In the book are the 100 lines and nothing else, and on its cover is a date in March.** At the door is a light switch, and next to it the caretaker. **When the light goes out, the board is wiped, and when it comes on again, somebody copies the book on to the board, line by line.** On the edge of the desk lies a pen that nobody has picked up. Outside the window hang small cameras, and a thread leads from each of them to one of the chalk lines. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `chalk-and-print`. **Ledger:** the 120 lines that the switch should have: working and saved, working and not saved, missing. The total is 120 on every step.

| Step | What happens | Saved / not saved / missing | The new cameras |
|---|---|---|---|
| 1 | In March the switch runs with its old settings | 100 / 0 / 20 | not there yet |
| 2 | In April 20 lines are typed for them, and nobody saves | 100 / 20 / 0 | see |
| 3 | In October the power is away for two seconds | 100 / 0 / 20 | dark |
| 4 | The lines are typed again, from memory | 100 / 18 / 2 | nearly all see |
| 5 | This time they are saved | 118 / 0 / 2 | nearly all see |

Step 3 makes the claim: two seconds without power undo an evening's work from half a year ago. In step 2 everything was right and everything worked, and that is why nobody looked. There is a good side to it as well. Whoever types a line that cuts off their own connection can have the switch restarted, and the mistake is gone. So saving at once after every line is no rule for everybody. Saving at the end of the evening is.

## Components, builds and tour

- **Categories:** blackboard, chalk, print, book, pen, light switch, camera, date on the cover.
- **Builds:** Saved at the end. Never saved. Saved after a mistake. A restart on command, which asks first.
- **Signature step:** `the-book-is-from-march`
- **Question:** After a short power cut a switch no longer knows a network that was set up in spring. What is the likeliest reason? A: the switch is broken. B: the change was never saved. C: the cameras have forgotten their address. Answer: B.

## Tests that only this twin has

- The three figures add to 120 on every step.
- A line that is typed works at once, whether it is saved or not.
- After a restart nothing works that isn't in the saved file.
- No step without a restart changes what is missing.

## Open questions

- Does the newest OS10 save by itself in some cases, for example with transactions? Nothing was read on it.
- How does Dell's SONiC behave? It has files of its own, and one of Dell's articles has settings that are lost after an update.
- Does OpenManage or another of Dell's programs report a switch whose two copies differ? That would be the cheapest remedy, and it was not found.
- Which of today's switches does the first article cover? It names older lines and the N series.
