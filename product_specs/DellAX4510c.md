# AX-4510c for Azure Local: runs where there is no internet, and after thirty days without it stops accepting anything new

- **Twin:** `DellAX4510c` · **Family:** edge · **Status:** proposed
- **Nearest twin:** the spec for `DellAX770` is about data that survives a server and a drive at once. The spec for `DellPowerEdgeXR4000` is about the third vote in the same kind of box. Here all the hardware is well, and what runs out is a permission.

## The idea

This small rugged server is made for places at the end of the line: a ship, a mine, a radar station. It runs Microsoft's Azure Local, which is a piece of the cloud that you can take with you. It is still the cloud, though, and wants to hear from home once in thirty days. If the line breaks, nothing happens at first. Everything goes on, for a day or for three weeks. On the thirty-first day everything still goes on that was there before, but a new machine can't be made. Nobody aboard has done anything wrong, and no part has failed. A few minutes of connection in the next port put it right.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Azure Local must sync successfully with Azure once per 30 consecutive days" | read from Microsoft, summarised ([questions and answers](https://learn.microsoft.com/azure/azure-local/faq)) |
| After that the system is "Out of policy" and in a "reduced functionality mode". "All current VMs continue to run normally. However, new VMs can't be created until Azure Local can sync again" | read from the same page |
| It is paid for by the processor core, and the connection carries the count. It can be sent by hand with one command | read from Microsoft, summarised ([billing](https://learn.microsoft.com/en-us/azure/azure-local/concepts/billing?view=azloc-2504)) |
| AX-4510c: one Xeon D with up to 20 cores, 64 to 512 GB of memory, up to 15.36 TB, one to four of them in a chassis | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/fr-ch/products/converged-infrastructure/technical-support/ax-for-azure-local-spec-sheet.pdf)) |
| Works from minus 5 to 55 degrees, and is tested to MIL-810H and NEBS Level 3 | read from the same sheet |
| Microsoft also has a version for places that never have a connection. It needs a cluster of its own for the control, a contract, a reason, and Microsoft's approval | read from Microsoft, summarised ([overview](https://learn.microsoft.com/azure/azure-local/manage/disconnected-operations-overview)) |
| Whether that version runs on this small model | not found. Microsoft says that it asks for more hardware than usual |
| A voyage of 60 days, with the satellite lost on day 10 and a port on day 52 | illustrative |

**Added up:** 10 days with a connection, 30 without one that are allowed, 12 beyond that, and 8 after the port. 10 + 30 + 12 + 8 = 60. In touch 18 days, out of touch 42.

## The picture

- **Front:** [Dell's support page](https://www.dell.com/support/product-details/en-us/product/ax-4510c/resources/articles), [the picture](https://i.dell.com/is/image/DellContent/content/dam/images/products/servers/poweredge/xr4000r/dell-pexr4000r-chasis-l5-dell-bzl-f.psd?qlt=95&fit=constrain,1&hei=808&wid=3321&fmt=png-alpha).

The address comes from Dell's page; the picture was not looked at. Its name says that it is the PowerEdge XR4000r, the chassis for these sleds. Pair the sleds and the bezel. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A ship in section, with the box in a cabinet and four virtual machines at work in it. **A thread goes up to a satellite and down to a cloud, and on the thread hangs a sand glass that is turned whenever the thread holds.** Beside the four machines is an empty chair for a fifth. **When the sand has run out, a rope is drawn across the empty chair, and the four go on working.** Beneath the picture runs a calendar of sixty days. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `voyage`. **Ledger:** the 60 days of a voyage: in touch, out of touch and allowed, reduced, still to come. The total is 60 on every step.

| Step | What happens | In touch / allowed / reduced / to come |
|---|---|---|
| 1 | The ship leaves with four virtual machines | 0 / 0 / 0 / 60 |
| 2 | Day 10. The satellite dish breaks | 10 / 0 / 0 / 50 |
| 3 | Day 40. Thirty days have gone by, and all four are at work | 10 / 30 / 0 / 20 |
| 4 | Day 45. A pump needs a new program in a machine of its own. The system refuses | 10 / 30 / 5 / 15 |
| 5 | Day 52 in port, a few minutes of connection, and the machine is made. On day 60 the ship is home | 18 / 30 / 12 / 0 |

Step 4 makes the claim. The four old machines didn't lose a second, and the fifth waited a week for something that has nothing to do with the pump.

## Components, builds and tour

- **Categories:** sleds, chassis, virtual machines, connection, sand glass, count of cores, port, version without a connection.
- **Builds:** A research ship that is home every three months. A shop with a bad line that is down for an hour now and then, where the thirty days never matter.
- **Signature step:** `the-fifth-chair-is-roped-off`
- **Question:** The line has been dead for five weeks. What happens to the virtual machines that are running? A: they stop. B: they run, but slowly. C: they run as before. Answer: C.

## Tests that only this twin has

- The four figures add to 60 on every step.
- No running machine is ever stopped by the calendar.
- "Reduced" is zero as long as no gap is longer than 30 days.
- One successful connection sets the count back to zero, however long the gap was.

## Open questions

- Can a machine that was switched off be started in the reduced mode, or only one that runs? Microsoft's sentence speaks of current ones.
- Can the message be carried by hand, on a stick or over a telephone, or does the box itself need the line?
- Is the AX-4510c still being sold with a processor two generations older than the newest in the family? Dell's shop lists the AX-4000 family.
