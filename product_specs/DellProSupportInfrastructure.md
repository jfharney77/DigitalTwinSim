# ProSupport for Infrastructure: starts its four hours when the talking ends, so the talking is the part you can shorten

- **Twin:** [`DellProSupportInfrastructure/`](../DellProSupportInfrastructure/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeT160` counts the hours a small server is down when it has one of everything. `DellSecureConnectGateway` carries the news of a fault to Dell. The spec for `DellTechDirect` is about ordering a part yourself. This one reads the contract and asks when its clock starts.

## The idea

A firm pays for four hours, and one night at ten a server stops. The manager looks at the clock and expects the repairer at two. The contract doesn't say that. It says four hours after the fault has been found and set apart from everything else, and that is done by telephone. First somebody has to notice. Then somebody has to find the number of the machine, send the logs, pull a cable and put it back. All that time the four hours haven't begun. The van can't be made any faster, but the hours before it can. A machine that reports itself, with the logs already sent, saves more than a dearer contract with a shorter number in it might. The dearest level does something else: it sends the van while the talking is still going on.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A technician "typically arrives on-site within 4 hours after completion of troubleshooting and isolating the issue" | read from Dell, summarised ([contract text](https://i.dell.com/sites/csdocuments/legal_docs/en/us/dell-prosupport-for-infrastructure-sd-en.pdf), version 17, July 2026) |
| Four hours are offered day and night, holidays included, in certain places only. Outside the US that means within 160 km of a Dell location in the same country | read from the same text |
| Whole machines may not be in stock for the same day, and unusual parts may come on the next business day | read from the same text |
| The four hours need Dell's own gateway to be switched on and looked after | read from the same text |
| With ProSupport Plus, in the most serious cases, a senior engineer can be sent "in parallel with phone-based troubleshooting". Dell decides when | read from Dell, summarised ([contract text](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-plus-for-infrastructure-sd-en.pdf), version 16.5, July 2026) |
| There the aim is a repair within 6 hours of sending, within 80 km of certain Dell locations. It is an aim and not a promise | read from the same text |
| Dell also sells a service that leaves out the telephone and sends somebody at once | read from Dell, summarised ([special services](https://www.dell.com/en-sg/lp/dt/specialty-support-services-for-infrastructure)) |
| How long people notice nothing, talk and screw in the part | illustrative |

**Added up:** noticing 60 minutes, talking 150, driving 240, fitting 60. That is 510 minutes, or eight and a half hours, on a contract for four. Without the wait before the call, and with the logs sent, the talking shrinks to 60. Then it is 360 minutes.

## The picture

This is a contract, so there is no product to show. Dell's [contract text](https://i.dell.com/sites/csdocuments/legal_docs/en/us/dell-prosupport-for-infrastructure-sd-en.pdf) is the source, and no picture address was seen. Use a drawing of a night as a long strip, and say that it is drawn. Do not copy anything.

## The map

A strip of twelve hours, from ten at night to ten in the morning. At the left end a server goes dark. Along the strip lie three stretches in different colours: finding out, waiting, working. **Over the strip hangs a stopwatch that says four hours, and it hangs over the second stretch, not over the first.** A telephone sits on the first, a van on the second. **Between them stands a gate with a label: fault found.** Below the strip a second van, on a road that goes round the gate. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `night`. **Ledger:** the 720 minutes from ten to ten: finding out, waiting and fitting, working again. The total is 720 on every step.

| Step | What happens | Finding out / waiting and fitting / working |
|---|---|---|
| 1 | The four-hour contract. Nobody notices for an hour, and the call takes two and a half | 210 / 300 / 210 |
| 2 | The same contract. The server reports itself and the logs are there before the call | 60 / 300 / 360 |
| 3 | ProSupport Plus, and Dell sends the van after half an hour while the talking goes on | 30 / 300 / 390 |
| 4 | As in step 2, but with next business day in the contract | 60 / 660 / 0 |
| 5 | As in step 2. The technician is there in time, and the part comes four hours later | 60 / 540 / 120 |

Step 2 makes the claim: two and a half hours saved with the same contract. Step 5 is the cost that no reading of the clock removes. The four hours are about a person at the door, and the part can still be somewhere else.

## Components, builds and tour

- **Categories:** noticing, the call, the logs, the gate, sending, the van, the part, fitting, the gateway, level of contract.
- **Builds:** A hospital in a big city with the gateway on. A factory 200 km from the nearest Dell location, where four hours can't be bought.
- **Signature step:** `the-clock-waits-for-the-talk`
- **Question:** Your server fails at ten at night and your contract says four hours. When do they begin? A: at ten. B: when you ring. C: when the fault has been found. Answer: C.

## Tests that only this twin has

- The three figures add to 720 on every step.
- The stopwatch never runs while the fault is unknown, except with sending in parallel.
- A shorter call never changes the time the van takes.
- No build further away than the limit gets four hours.

## Open questions

- How long does the call take on average for a server? No figure was found, and the 150 minutes are invented.
- Is the four hours an aim or a duty? The text says "typically". The twin should use that word.
- Prices were not read, so the twin can't say what an hour saved costs.
