# Dell Edge Gateway 3200: restarts itself when it stops showing a sign of life, and can't tell a sign of life from work

- **Twin:** `DellEdgeGateway3200` · **Family:** edge · **Status:** proposed
- **Nearest twin:** `NvidiaIGX` also listens for a heartbeat, and stops a machine when it falls silent so that nobody gets hurt. This one starts again so that nobody has to drive there. The twin's second half is about the case in which the heart beats and nothing else does.

## The idea

A small box without a fan hangs in a pumping station, reads the instruments and sends the values home. The next person with a key is an hour away. If the box freezes, somebody would have to come and pull the plug. So there is a clock inside that has nothing to do with the rest. A little program has to press its button every few seconds, and if nobody presses for 20 seconds, the clock pulls the plug itself. A frozen box is back after a minute. But the clock only knows the button. When the program that reads the pumps dies and the little one lives on, the button is pressed on time, all looks well, and no values arrive for the rest of the hour.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Atom x6425RE with 4 cores and 12 W, no fan, minus 20 to 60 degrees with a little moving air (0.6 m/s), on a wall or a rail | read in Dell's spec sheet at a dealer, summarised ([sheet](https://netsolutionworks.com/datasheets/dell-edge-gateway-3200-5200-spec-sheet.pdf)) |
| 9 to 36 volts, or power through the network cable. Two serial ports, 6 inputs and 6 outputs for signals | read from the same sheet |
| The watchdog is "a hardware mechanism provided to reset the system if the operating system or an application stalls". With the setting of 20 the box restarts after 20 seconds | read in Dell's software guide on a manuals site, summarised ([guide](https://www.manualslib.com/manual/2806353/Dell-Egw-3200.html)) |
| Under Ubuntu it has to be installed and switched on by the owner | read from the same guide |
| The little program can also watch a certain other program, if its owner names that program's file, or run a test of the owner's own | read in the Debian manual, summarised ([page](https://manpages.debian.org/trixie/watchdog/watchdog.8.en.html)) |
| Without such a line it doesn't notice that another program has ended | inferred from the same page |
| Dell's shop no longer shows it at three addresses that a search still finds | read on 2026-12-28, summarised |
| It doesn't matter to the clock why the button wasn't pressed | from memory |
| One hour, a freeze at minute 15, a restart of 60 seconds, a dead program at minute 40 | illustrative |

**Added up:** an hour has 3,600 seconds. 900 of work, 20 of waiting and 60 of starting make 980. From there to minute 40, which is second 2,400, are 1,420 more. 900 + 1,420 = 2,320 seconds of work. The last 1,200 bring nothing. 2,320 + 20 + 60 + 1,200 = 3,600.

## The picture

Dell's shop pages for this product led to the home page on 2026-12-28, and no picture by Dell was seen. Microsoft's [page on the gateway](https://learn.microsoft.com/en-gb/azure/defender-for-iot/organizations/appliance-catalog/dell-edge-3200) shows its front and back.

The pictures were not looked at. Pair the network sockets, the power terminal and the two serial ports. Link to the page and do not copy anything.

## The map

The box, opened, with a shelf inside on which two small figures sit. One reads the instruments and hands slips of paper out of the window. **The other does nothing but press a button on a clock that hangs on a wire of its own.** The clock's hand runs from 20 to zero and holds the plug. **When the first figure falls asleep, the second goes on pressing.** Outside, a pump, a long road and a van that stays where it is. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `watch`. **Ledger:** the 3,600 seconds of one hour: values arrive, silence, still to come. The total is 3,600 on every step.

| Step | What happens | Arrive / silence / to come |
|---|---|---|
| 1 | Fifteen minutes of ordinary work | 900 / 0 / 2,700 |
| 2 | The whole box freezes, and nobody presses the button. After 20 seconds the clock pulls the plug, and 60 later the box is back | 900 / 80 / 2,620 |
| 3 | Work until minute 40 | 2,320 / 80 / 1,200 |
| 4 | The reading program ends with an error. The button is pressed as before | 2,320 / 80 / 1,200 |
| 5 | The hour is over. The box was on all the time, and the clock is content | 2,320 / 1,280 / 0 |

Step 2 makes the claim: 80 seconds in place of a drive. Step 5 is the cost of trusting it, and it can be cured with one line in a file that names the program to be watched. Then the second silence would be 80 seconds too.

## Components, builds and tour

- **Categories:** clock, button, little program, reading program, instruments, power, network, restart, person with a key.
- **Builds:** A water company with forty stations and one van. A box on a desk in the office, where somebody sees the light go out.
- **Signature step:** `nobody-pressed-the-button`
- **Question:** The watchdog is on and has never restarted the box. No values have come for a day. Is that possible? A: no. B: yes, if only the reading program has stopped. C: yes, but only in a power cut. Answer: B.

## Tests that only this twin has

- The three figures add to 3,600 on every step.
- A freeze of the whole box never costs more than 20 seconds plus the restart.
- The end of a program that isn't named never causes a restart.
- With the program named, the two faults cost the same.

## Open questions

- Is the clock switched on when the box is delivered, under Windows and under Ubuntu? The guide describes how to do it by hand.
- What does the box do when the fault is still there after the restart? It could restart for ever.
- Is the 3200 still sold? Dell's American, British and Irish shop addresses for it no longer show it. If it has gone, the same idea can move to its larger brother, the 5200, once that one's own guide has been read.
