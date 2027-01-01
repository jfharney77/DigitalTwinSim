# Dell Auto On Time: starts the computers before anybody comes, and knows neither holidays nor how to turn them off

- **Twin:** [`DellAutoOnTime/`](../DellAutoOnTime/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellPeakShift` takes laptops off the mains at certain hours. The one for `DellTrustedUpdateExperience` is about updates, which need a computer that is running. This one is about how it comes to be running at all, when it is off and nobody is there.

## The idea

In a school 30 computers stand in a room. In the evening they are off, as they should be. In the morning 30 children press 30 buttons, and then all of them wait. So somebody leaves them on overnight, and they burn power for 128 hours a week for nobody. There is a setting for this deep in the computer, below Windows. It is an alarm clock. The machine is off, but a tiny part of it keeps the time, and at seven it presses its own button. By eight all of them are ready, and the updates are done as well. It costs nothing and needs no server and no network. But it is a very simple clock. It has one time, for all days. It knows weekdays and no holidays. And above all it only knows how to wake. If a child sits down and turns the computer off at the end, all is well. On the day when no one comes, it starts at seven, and there it stands until somebody comes.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The setting has four choices: off, every day, weekdays, chosen days | read from Dell, summarised ([article 000146342](https://www.dell.com/support/kbdoc/en-ca/000146342/dell-command-powershell-provider-autoon-feature)) |
| There is one hour and one minute for all days, and a different time for each day isn't possible | read in the same article |
| It can be set from Windows on many computers with Dell's PowerShell tool, with the BIOS password if there is one | read in the same article |
| On certain Dell desktops a mistake in the BIOS made them start on Saturday and Sunday too, though only Monday to Friday had been chosen. It was corrected with BIOS 1.9.0 | read from Dell, summarised ([article 000206660](https://www.dell.com/support/kbdoc/en-ca/000206660/auto-on-time-bios-setting-issue-on-dell-desktops)) |
| That it only turns on, and nothing in it turns off | inferred. Neither article mentions turning off |
| That it doesn't work without mains power | from memory |
| School from 8 to 16 on five days. The clock is set to 7. A start with everything takes 6 minutes | illustrative |

**Added up:** A week has 168 hours. 40 of them are lessons. If the computers are never turned off, 128 are for nobody. With the clock it is five, one for each morning. On a holiday Monday the machine runs from Monday at 7 to Tuesday at 7, which is 24 hours, and with the four other mornings it is 28.

## The picture

No address of a picture was seen. Use a drawing of an alarm clock with one hand, wired to a power button. Do not copy anything.

## The map

A long strip shows the week from Monday to Sunday, hour by hour. Lessons are dark on it. **Inside the computer, which is off and dark, a very small clock is lit. From it a finger points at the power button.** At seven the finger presses. **There is no second finger for the evening. In that place stands a child with a hand on the mouse.** A calendar hangs on the wall with a red holiday on it. **No line leads from the calendar to the clock.** On the strip the hours when the machine runs for nobody are yellow. **On most days it is a narrow strip before the lessons, and on the holiday a broad one.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `seven-oclock`. **Ledger:** the 168 hours of a week for one computer: used, on for nobody, off. The total is 168 on every step.

| Step | What happens | Used / on for nobody / off (hours) | Minutes of waiting in lessons |
|---|---|---|---|
| 1 | It is never turned off | 40 / 128 / 0 | 0 |
| 2 | It is turned off each day, and on by hand | 40 / 0 / 128 | 30 |
| 3 | The clock starts it at 7 on weekdays | 40 / 5 / 123 | 0 |
| 4 | Monday is a holiday | 32 / 28 / 108 | 0 |
| 5 | A normal week, but with the faulty BIOS that also starts it on Saturday | 40 / 53 / 75 | 0 |

Step 3 makes the claim: for five hours of power a week nobody waits any more. Step 4 is the cost. On the one day without lessons it runs for more hours than on all the others together before them.

## Components, builds and tour

- **Categories:** clock, power button, weekdays, one time for all, holiday, turning off, updates, tool for many computers.
- **Builds:** A classroom with the clock on weekdays. The same with a rule in Windows that turns off a machine nobody uses. A laptop, which isn't always on the mains.
- **Signature step:** `it-only-knows-how-to-wake`
- **Question:** Auto On Time is set for weekdays at 7. On a holiday nobody comes to the school. When does the computer turn off again? A: at 16. B: not by itself. C: it doesn't start on a holiday. Answer: B.

## Tests that only this twin has

- The three figures add to 168 on every step.
- The start is at the same time on every chosen day.
- Without somebody or something that turns it off, a started computer runs until the next time it is used.
- A holiday never changes when the clock starts the machine.

## Open questions

- Windows usually goes to sleep by itself after a while. Then the 24 hours of step 4 would be far fewer. The twin should let the visitor set it, and start without it.
- Is the setting there on the newest Dell Pro computers, and under the same name? The articles read speak of older ones.
- What does the machine draw while it is off and the clock is running? No figure was read.
