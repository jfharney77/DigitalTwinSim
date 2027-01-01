# OS10 transaction mode: collects a switch's changes in a draft until you say go, but there is only one draft for everybody

- **Twin:** `DellOS10Transaction` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellSmartFabricManager` checks a plan before it pushes it to a whole fabric. The spec for `DellSmartFabricServices` takes the keyboard away. This one is about two people at two keyboards and one switch, and about whose changes go live when one of them presses the button.

## The idea

On a switch, a change normally counts as soon as the line is typed. If eight lines belong together, the network runs on half a change for as long as you are typing, and that may be enough to cut off the very line you are typing on. So OS10 has a second way. You say that a transaction begins, and from then on the lines go into a draft. Nothing happens on the switch. You can lay the draft beside what is running, look at the difference, and then make all of it count at once or throw it away. That is a good thing, and one would think that the draft is yours. It isn't. The switch has one. If a colleague starts a transaction as well, those lines go into the same draft, between yours. And if the colleague is finished first and says go, then everything goes, their four lines and your five of eight. What the draft was meant to prevent has then happened after all, and the person who did it doesn't even know.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In transaction mode a change isn't in force until the draft, which Dell calls the candidate configuration, is applied to the running one | read from Dell, summarised ([article 000120163](https://www.dell.com/support/kbdoc/en-ca/000120163/dell-emc-networking-os10-how-to-use-based-configuration-mode?lang=en)) |
| It is off by default, as of 10.4. It is begun with `start transaction`, ended with `commit`, and `discard` throws the draft away | read in the same article |
| The difference between draft and running can be shown before | read in the same article |
| All sessions in this mode share one draft. A commit in one also commits what the others have in it. Dell warns that this can bring in changes that don't fit together | read in the same article |
| A change typed in a session without a transaction has the same effect | read in the same article |
| Dell advises making changes from one session at a time | read in the same article |
| If a session ends before the commit, its lines stay in the draft, and another session can go on with them | read in the same article |
| After a commit the session goes back to the ordinary way | read in the same article, and in a copy of the user guide ([MX9116n guide](https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=64)) |
| There are commands called `lock` and `unlock` | read in the contents of Dell's guide, summarised ([OS10 10.5.0](https://www.dell.com/support/manuals/en-us/force10-s4048-on/smartfabric-os-user-guide-10-5-0/change-history)). What exactly they lock wasn't read |
| Two people, eight lines and four lines | illustrative |

**Added up:** Eight lines and four are twelve. If the second person commits when the first has typed five, nine are live, and five of those nine are half a change.

## The picture

No address of a picture was seen. Use a drawing of a kitchen table with one sheet of paper and two pencils. Do not copy anything.

## The map

On the right stands the switch, with cables that glow. On the left is a table with two chairs. **Between them lies a single sheet, and both people write on it, one in blue and one in green.** Over the sheet hangs a glass pane on which the running state is drawn, so that one can see what would be different. **At the edge of the table is one button for go, and it belongs to nobody.** When it is pressed, the whole sheet slides into the switch, blue and green together. **A blue sentence that breaks off in the middle slides in too, and a cable goes dark.** Beside the table is a basket for throwing the sheet away. **If someone gets up and leaves, the lines stay on the sheet.** On the wall hangs a key for the door of the room. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-sheet`. **Ledger:** 12 lines that two people want to bring in: not yet typed, in the draft, running. The total is 12 on every step.

| Step | What happens | Not typed / draft / running | Lines running that are half a change |
|---|---|---|---|
| 1 | Both have a plan, one of 8 lines and one of 4 | 12 / 0 / 0 | 0 |
| 2 | The first starts a transaction and types 5 of the 8 | 7 / 5 / 0 | 0 |
| 3 | The second starts one too and types all 4 | 3 / 9 / 0 | 0 |
| 4 | The second looks only at the own lines and commits | 3 / 0 / 9 | 5 |
| 5 | The same evening one after the other: 8 lines, look, commit, then 4 lines, look, commit | 0 / 0 / 12 | 0 |

Step 4 makes the claim: the person who pressed the button had finished properly, and five unfinished lines went live. Step 5 begins at step 1 again. It is the cost of doing it well. One of the two has to wait until the other is finished, and the switch doesn't tell them so.

## Components, builds and tour

- **Categories:** sheet, blue pencil, green pencil, pane, button, basket, running state, key.
- **Builds:** One person alone. Two at once. A colleague who types without a transaction.
- **Signature step:** `half-a-sentence-goes-live`
- **Question:** You are in the middle of a transaction on a switch. A colleague finishes theirs and commits. What happens to your lines? A: they wait for your commit. B: they go live with your colleague's. C: they are deleted. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- There is only ever one draft, however many sessions are open.
- After a commit the draft is empty.
- A session that ends doesn't change the draft.

## Open questions

- What does `lock` keep others from doing? If it reserves the draft, it is the better ending for step 5, and the twin should show it.
- What happens if a line in the draft can't be applied? Does the rest go in or nothing? No page read says so.
- The article speaks of 10.4. Whether the shared draft is the same in today's OS10 and in SONiC should be checked.
