# PowerSwitch storm control: lets the first thousand cries through each second and throws the rest away, without listening to who is crying

- **Twin:** [`DellStormControl/`](../DellStormControl/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsFabric` has traffic that takes the same way and gets in its own way. The spec for [`DellUplinkFailureDetection`](DellUplinkFailureDetection.md) turns off ports that lead nowhere. This one leaves the port on and counts.

## The idea

In a network a device sometimes has to ask everybody. Who has this address? A switch then passes the question out of every port. That is fine as long as it is asked seldom. But if somebody plugs a cable from the switch back into the switch, the question comes in again, goes out again, and with every round there are more of them. In a second there are a million, and nothing else gets through. Storm control doesn't look for the cable. It only counts. If more than a set number of such calls come in at a port in a second, it lets that many pass and drops the others. The network lives. But a counter can't hear. Among the million there were also a few honest questions, and these are thrown away with the rest. And if the number was set too low, it throws away honest ones on a day when there is no storm at all.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On Dell's OS10 it limits broadcasts, multicasts and packets for unknown receivers, each by a number of packets a second at a port | read in Dell's guide to OS10 at a manuals site, summarised ([page 983](https://www.manualowl.com/m/Dell/PowerSwitch-S5212F-ON/Manual/592172?page=983)) |
| At fixed intervals it compares the rate with the number and drops what is above | read in the same guide |
| It is off on all ports as delivered | read in the same guide |
| The guide's own example is 1,000 broadcasts a second | read in the same guide |
| On Dell's N series the number can be a share of the port's speed, and the port can be turned off altogether or a report sent | read from Dell, summarised ([article 000136869](https://www.dell.com/support/kbdoc/ro-md/000136869/how-to-configure-storm-control-on-dell-emc-networking-n-series-switch?lang=en)) |
| A loop is normally prevented by another protocol, spanning tree. Storm control is the second net | from memory |
| Ten ports with ten honest questions each a second, and a storm of a million at one of them | illustrative |

**Added up:** At the port with the loop 1,000 out of 1,000,010 come through, one in a thousand. Of its ten honest questions, on average not one is left. The 90 from the other nine ports aren't touched.

## The picture

No address of a picture was seen. Use a drawing of a hall with ten doors. Do not copy anything.

## The map

A hall is seen from above, with ten doors, and behind each door people are waiting. **Whoever comes in calls a question, and it is heard at all the other doors.** **At one door a pipe leads back in from outside, and the same question comes in again and again, more of it each time.** **At this door stands somebody with a counter who holds up a hand after the thousandth.** They look at the counter and not at the faces. In the heap in front of the door lie the same grey slips by the thousand, **and between them a few coloured ones.** At the other doors the counters stand almost at zero. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `count`. **Ledger:** the 100 honest questions of one second: answered, drowned, thrown away by the counter. The total is 100 on every step.

| Step | What happens | Answered / drowned / thrown away | Storm packets that get through |
|---|---|---|---|
| 1 | A quiet second | 100 / 0 / 0 | none |
| 2 | Somebody plugs in the wrong cable, and nobody counts | 0 / 100 / 0 | 1,000,000 |
| 3 | The same with a limit of 1,000 at each port | 90 / 0 / 10 | 1,000 |
| 4 | The cable is out. Somebody has set the limit to five | 50 / 0 / 50 | none |
| 5 | Back at 1,000 | 100 / 0 / 0 | none |

Step 3 makes the claim: the wrong cable is still in, and nine out of ten don't notice. Step 4 is the cost of a counter. There is no storm anywhere, and every second question goes unanswered.

## Components, builds and tour

- **Categories:** ports, questions to everybody, loop, counter, limit, dropping, turning off the port, report, spanning tree.
- **Builds:** An office floor where people plug in cables themselves. A data hall in which nobody does. A network with much multicast, such as video, where the limit has to be higher.
- **Signature step:** `the-cable-is-still-in`
- **Question:** A loop floods a port with a million broadcasts a second, and storm control is set to 1,000. What does the switch do? A: it finds the loop and closes it. B: it lets 1,000 a second through and drops the rest. C: it asks the sender to be quiet. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- What comes through at a port is never more than its limit.
- A storm at one port never costs another port's questions, once the limit is on.
- The counter treats honest and repeated packets alike.

## Open questions

- Is a thousand a second small enough? Each device has to look at every one of these packets, and for a small device that may already be too many.
- In step 3 the 1,000 that pass go out of nine ports and come back by the loop. Does the storm then keep itself alive at just this level? It should, until the cable is out.
- What is the right limit? Dell's guide gives an example and no advice, and it is the only thing one has to decide.
