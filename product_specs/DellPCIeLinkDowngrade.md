# PowerEdge PCIe link check: counts the lanes once at the start, and doesn't look up when the road is halved an hour later

- **Twin:** `DellPCIeLinkDowngrade` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR670` shows which drive hangs on which processor's lanes. The spec for `DellMixedMemorySpeed` has one slow module that slows all the others, and the server says so at the start. `PhysicsFabric` has a fault in a network that reads green. This one is inside the box, and its subject is the moment of the check: it comes before the fault.

## The idea

In a server a card and the processor agree each time it starts how fast they will talk. Both could do 32 steps, so they try 32, and if the signal isn't clean they take half. That is a good quality, because a slow connection is better than none. The firmware knows that this may happen and looks at it. It goes round when the server starts, compares what each place can do with what it does, and writes down where something is missing. Then it goes off duty. But a connection can be agreed on anew at any time afterwards. If a contact is a bit loose, or warm, or if an error occurs, the two let go and find each other again, more cautiously this time. Nobody goes round any more. The server runs, every lamp is green, its log is empty, and a job that took six hours now takes longer. And an empty log is the very thing by which one decides not to look.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "A server may experience performance issues due to a downgraded PCIe link, but not log it" in its two logs | quoted from Dell, summarised ([article 000412311](https://www.dell.com/support/kbdoc/en-us/000412311/poweredge-systems-may-not-log-downgraded-pcie-links)) |
| The firmware looks for such a link at the start. If it happens after the check, it may not be logged | read in the same article |
| It concerns the XE servers. Dell advises looking from the operating system, and shows a switch chip that runs at 16 GT/s and could do 32 | read in the same article |
| On the XE9685L one network card always shows "downgraded", and Dell says that this can be ignored. The port it hangs on can't do more | read from Dell, summarised ([article 000308325](https://www.dell.com/support/kbdoc/en-pa/000308325/poweredge-xe9685l-linux-command-lspci-vvv-shows-downgraded-on-the-nvidia-cx7-device)) |
| 16 lanes at 32 GT/s carry about 64 GB/s each way, and at 16 GT/s about 32 | arithmetic, before the losses of packing |
| Why a link falls back in the middle of work | inferred. The article gives no cause |
| That a restart and a card seated afresh bring the full speed back | illustrative |

**Added up:** 32 GT/s times 16 lanes are 512 Gb/s, and that is 64 GB/s. At half the speed it is 32 GB/s. Moving 1,152 GB takes 18 seconds on the one and 36 on the other.

## The picture

No address of a picture was seen. Use a drawing of a wide road with half its lanes coned off. Do not copy anything.

## The map

A factory gate in the early morning. From the gate a road with sixteen lanes leads to a hall. **A guard with a clipboard walks along it, counts, and ticks a box for each lane.** The guard then hangs the clipboard on a nail and goes home. Above the nail is a clock. **It shows eight, and on the clipboard stands "checked at seven".** In the meantime the sign on the road has changed from a large number to one half as large. **All sixteen lanes are open and busy, but everything on them goes at half the pace.** In front of the gate there is a queue of lorries. In the office window a green lamp is on, and beside it lies the book for incidents. **It is open at today's page, and the page is empty.** At the side stands somebody with a stopwatch of their own. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `after-the-rounds`. **Ledger:** the 64 GB/s that the connection is built for: carried, missing and noted down, missing and noticed by nobody. The total is 64 on every step.

| Step | What happens | Carried / noted / unnoticed | Entries in the log |
|---|---|---|---|
| 1 | The server starts. The firmware checks, and everything is as it should be | 64 / 0 / 0 | 0 |
| 2 | An hour later the card and the processor lose each other, and agree on half | 32 / 0 / 32 | 0 |
| 3 | Three weeks of work. People say that the server has become slow | 32 / 0 / 32 | 0 |
| 4 | Somebody asks the operating system what the link could do and what it does | 32 / 32 / 0 | 0 |
| 5 | The card is seated afresh. The server starts and is checked | 64 / 0 / 0 | 0 |

Step 3 makes the claim: half of the road is missing, and the server's own diary knows nothing of it. The diary isn't wrong. It tells of what was so at seven in the morning. Step 4 costs one command and the thought of giving it, and the thought is the dear part. It also needs somebody who knows what is normal, for on another model the same word "downgraded" stands beside a card that is in perfect order. So a list of what each link showed on the first day is worth more than any alarm. Step 5 costs the work of a server for an hour.

## Components, builds and tour

- **Categories:** gate, guard, clipboard, nail, clock, road, sign, queue, book of incidents, stopwatch.
- **Builds:** A fault before the check. A fault after it. A card that is always slower by design. A look each night from the operating system.
- **Signature step:** `checked-at-seven`
- **Question:** A server has grown slow, and its log has no entry about the cards. What does the empty log prove? A: that the cards are in order. B: that they were in order when the server started. C: that the log is full. Answer: B.

## Tests that only this twin has

- The three figures add to 64 on every step.
- A fault before the check is noted, and the same fault after it isn't.
- The log never changes between step 2 and step 4.
- A link that the port itself limits isn't counted as missing.

## Open questions

- Has a later firmware learned to look again while the server runs? The article describes the gap and names no version that closes it.
- Does the processor or the card report the change in some other place, such as the operating system's own log? Linux prints a line on that for some cases, from memory.
- How often does it happen at all? The article doesn't say, and the page mustn't sound as if it were common.
- The three weeks are made up. A build with a job's real running time before and after would show it better than the speed of the road.
