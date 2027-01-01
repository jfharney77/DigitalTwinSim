# Dell desktop dust filter: reminds you by the calendar and not by the dust, even if there is no filter

- **Twin:** [`DellDesktopDustFilter/`](../DellDesktopDustFilter/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellAlienwareArea51` has filters in front of seven fans and works out the air when they are full. `PhysicsXR` lets dust grow and counts the fan's watts. The spec for `DellChassisIntrusion` has a switch that really feels something. This one is about a reminder that feels nothing.

## The idea

For a desktop in a dusty place there is a mat of fine mesh that is clipped on at the front. It catches what would otherwise settle on the fan. When it is full, less air gets through, and then it does harm where it was meant to help. So it has to be cleaned, and the computer offers to remind you. One would think that it notices. It could measure the air, or the heat, or the fan. It does none of that. In the BIOS there is a number of days, from 15 to 180, and when they are over, a message appears at the next start. A computer in a carpenter's shop and one in a library get the same message on the same day. The first has been gasping for a month and a half. The other is as clean as on the first day. And a computer that never had a filter gets it too, and its owner looks for a filter, for an hour, and then writes to a forum.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The reminder can be set to 15, 30, 60, 90, 120, 150 or 180 days | read in a copy of Dell's sheet for the OptiPlex 7090 Tower, summarised ([page 6](https://www.manualowl.com/m/Dell/OptiPlex-7090-Tower/Manual/705324?page=6)) |
| It is off if nobody sets it | read in the same sheet |
| It appears only when the computer restarts, and not while Windows is running | read in the same sheet |
| The filter is cleaned with a brush or a gentle vacuum cleaner | read in the same sheet |
| It is clipped on from outside and prised off at its lower edge | read in a copy of Dell's sheet for the Precision 3630, summarised ([sheet](https://content.etilize.com/Additional-pdf4/1077245192.pdf)) |
| In January 2025 an owner of an OptiPlex 5050 got the reminder and had no filter | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/optiplex-desktops/dust-filter-alert/678c59130f992710fc05758d)) |
| The answer there: the BIOS can't tell whether there is a filter. It is a calendar | read in the same thread, from another user and not from Dell |
| How long it takes until a filter is full, and how much warmer the computer then gets | not known |
| 100 computers: 20 in a workshop, where a filter is full after 45 days, 60 in offices, where it takes a year, and 20 without one | illustrative |

**Added up:** At 90 days each of the 100 gets one reminder, 100 in all. 20 of them come 45 days too late, 60 come nine months too early, and 20 are for nothing. Not one is on time.

## The picture

No address of a picture was seen. Use a drawing of a computer with a mat in front of it and a tear-off calendar. Do not copy anything.

## The map

Three computers stand side by side: one between wood shavings, one among books, one with a bare front. **In front of the first two hangs a mat, and one can watch it turn grey, on the left quickly and on the right hardly at all.** Behind the mat a fan turns, and the arrow of the air gets thinner as the mat gets darker. **Above all three hangs the same calendar, and each day a sheet falls. No line leads from the mats to the calendar.** **When the number is reached, all three screens light up at once and say the same sentence.** On the left the computer has long been panting. **In front of the third somebody kneels and looks for the mat.** A small thermometer hangs beside each, and nobody has connected it to anything. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `tear-off-calendar`. **Ledger:** 100 computers on day 89: filter clear enough, filter full, no filter. The total is 100 on every step.

| Step | What happens | Clear / full / no filter | Reminders by day 90 |
|---|---|---|---|
| 1 | Nobody has set anything | 60 / 20 / 20 | 0 |
| 2 | Everyone gets 90 days | 60 / 20 / 20 | 100 |
| 3 | Everyone gets 30 days | 80 / 0 / 20 | 300 |
| 4 | The workshop gets 30, the offices 180, the others none | 80 / 0 / 20 | 60 |
| 5 | The same, but in the workshop nobody ever restarts | 60 / 20 / 20 | 0 |

Step 2 makes the claim: 100 messages, and the three figures are the same as without any. Step 3 is the cost of making it work by force, for 300 reminders are 240 too many, and after the third needless one nobody reads the next. Step 4 is right because a person has looked at the rooms. The computer still knows nothing about them.

## Components, builds and tour

- **Categories:** mat, dust, fan, calendar, message, restart, thermometer, room.
- **Builds:** The workshop. The library. The one without a mat.
- **Signature step:** `the-same-day-for-everyone`
- **Question:** The computer says that the dust filter is due. What does it know about the filter? A: how full it is. B: that there is one. C: nothing. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- More dust in the room never changes the day of the message.
- A computer without a filter gets as many messages as one with.
- Without a restart there is no message.

## Open questions

- Is the filter still sold for the Dell Pro desktops of today? The shop's page led to a general list, so neither a price nor a list of models was read.
- 45 days and a year are assumed. The twin should let the visitor choose the room, and it must say that Dell gives no figure.
- Does the calendar begin again when the message has been seen, or only when somebody confirms it? It wasn't read, and it decides what happens to someone who clicks it away.
