# PowerEdge power button: once it is disabled, still switches the server on, and no longer off, not even when somebody means it

- **Twin:** `DellServerPowerButton` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellIDRACLockdown` guards the settings and not the button. The spec for `DellVirtualACCycle` pulls the plug from afar. The spec for `DellAutoOnTime` starts a PC by the clock. This one is about a button that keeps one half of its work.

## The idea

On the front of a server, where everybody passes, there is a button, and whoever presses it ends the work of two hundred people. It may be a sleeve, a cleaning cloth, or a visitor who wants to see what it does. So there is a setting that disables it. That word is a little too strong. The button can still wake the server when it is off. All it can't do any more is send it to sleep. That is well thought out, since nobody is harmed if a server starts, and after a power cut somebody who stands in front of it may have to start it. But the setting doesn't know why somebody presses. It stops the cloth, and it stops the colleague who smells smoke and wants the machine off at once. They press, and hold, and press again, and the server runs on. They don't know of the setting, because nothing on the button shows it. From now on there are two ways to turn it off, from a computer or at the cables, and somebody has to have said so beforehand.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The setting stands in the BIOS under the security settings and is called Power Button. It is enabled by default | read from Dell's manual for the R760xa, summarised ([page 51](https://www.manualowl.com/m/Dell/PowerEdge-R760XA/Manual/705342?page=51)), in a copy |
| When it is disabled, the server can't be shut down on site with the button on the front. The button can still turn on a server that is off | read from Dell, summarised ([article 000187765](https://www.dell.com/support/kbdoc/en-ng/000187765/poweredge-&)) |
| The server can still be turned off from its operating system and from the iDRAC | read in the same article |
| It applies to servers of the 12th generation and later | read in the same article |
| That a short press asks the operating system to shut down, and a long one cuts the power | from memory. What a short press does is up to the operating system |
| That nothing on the front shows that the button is disabled | not known. No page mentions a sign |
| Ten occasions in a year, and what they were for | illustrative |

**Added up:** ten occasions: three to start, five by mistake, two to stop in earnest. Enabled, the button does 3 and 2 as wanted and 5 to everybody's harm. Disabled, it does 3 as wanted, lets 5 go by, and leaves 2 people standing.

## The picture

No address of a picture was seen. Use a drawing of a button beside a narrow corridor. Do not copy anything.

## The map

A narrow corridor with a machine on the left, and at hip height on it a round button. **A cleaner with a bucket goes past, and the handle of the mop touches the button.** Nothing happens, and the machine hums on. **From the button two thin wires run into the wall: one leads to a small sun and is whole, the other leads to a small moon and has been cut.** Further along, where a little smoke comes from a gap, a colleague presses the same button with a flat hand. **Above the hand hangs the same moon, and it stays dark.** At the back of the machine are two thick cables, and beside them, on the wall, is an empty frame where a note could hang. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `only-one-way-round`. **Ledger:** the 10 occasions in a year on which a hand comes to the button: it went as it should, it didn't, still to come. The total is 10 on every step.

| Step | What happens | As it should / not as it should / still to come | The server |
|---|---|---|---|
| 1 | As delivered: three times somebody starts it with the button | 3 / 0 / 7 | starts |
| 2 | Five times it is touched by mistake | 3 / 5 / 2 | shuts down each time |
| 3 | The same year with the button disabled: started three times, touched five times | 8 / 0 / 2 | starts, and then runs on |
| 4 | Twice somebody wants it off at once and presses | 8 / 2 / 0 | runs on |
| 5 | The same year with a note on the wall that says where to turn it off | 10 / 0 / 0 | is off when it has to be |

Step 4 makes the claim: the setting stops the accident and the emergency alike, because both are the same movement. The note in step 5 costs a sheet of paper, and it is part of the setting, though no manual lists it there. Pulling both cables has a price of its own. Whatever the server had in its memory and not yet on a disk is gone, as with a long press on the button.

## Components, builds and tour

- **Categories:** button, mop, wire to the sun, wire to the moon, smoke, cables, empty frame.
- **Builds:** Button as delivered. Button disabled. Button disabled, with a note. A locked door on the rack in place of the setting.
- **Signature step:** `the-moon-stays-dark`
- **Question:** The power button of a server has been disabled in its settings, and the server is off after a power cut. What does a press on the button do? A: nothing. B: it starts the server. C: it turns the setting off. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- A disabled button starts a server that is off on every try.
- A disabled button never ends the work of a running server, however long it is held.
- Turning it off from the iDRAC works with both settings.

## Open questions

- Does a long press also do nothing when the button is disabled? Dell's article speaks of shutting down with the button and doesn't name the long press. It should be tried on a server that may fail.
- Do the newest servers behave the same? The article names the 12th generation and later, and the manual that was read is for the 16th.
- Is the button hidden behind the front cover on most builds? Then mistakes are rarer than in the trace.
- The case with the smoke must not read as advice. In a fire people come first and the room is left, and the twin has to say so.
