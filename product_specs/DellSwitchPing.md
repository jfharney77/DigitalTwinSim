# PowerSwitch ping: answers late for itself while it passes everybody else's traffic on time

- **Twin:** `DellSwitchPing` · **Family:** network · **Status:** proposed
- **Nearest twin:** `PhysicsFabric` has a fault that every green light hides. This is the reverse, an alarm with no fault behind it. `DellStormControl` counts noise at a port. The spec for `DellSFlow` takes samples from what goes past. This one is about asking the switch itself.

## The idea

The file share is slow, and somebody wants to know whether it is the network. So they ping the switch. Mostly the answer comes in a thousandth of a second, and now and then it takes fifty. There it is, they say, the switch is overloaded. But a switch has two halves. One is a chip that takes packets in at one port and sends them out at another, and it does nothing else. It does so at full speed, and no packet waits for a decision. The other half is a small computer that reads commands, writes logs and talks to other switches. A ping **through** the switch goes only over the chip. A ping **to** the switch is a letter to the small computer, and it answers when it has the time. Answering pings is the last thing on its list, and that is on purpose. So the test that everybody does first measures the one part that the traffic never touches.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Now and then high ping times to a switch are "normal and expected behavior due to CPU scheduling and queuing" | quoted from Dell ([article 000135228](https://www.dell.com/support/kbdoc/en-qa/000135228/dell-networking-intermitterende-hoge-icmp-latentie-in-switches-uit-de-s-serie-met-os9-firmware?lang=en)). It is about S-series switches with OS9 |
| In Dell's test single answers took 32 to 55 ms, the average was about 1 ms, and none was lost | read in the same article, summarised |
| Pings between two PCs through the switch were fast all the time | read in the same article |
| A busy processor in the switch makes it worse | read in the same article |
| Dell advises using ping to see whether something can be reached, and not to measure delay or loss | read in the same article |
| OS10 limits how much of each kind of traffic may reach the switch's processor, and drops what is over | read in Dell's guide for the S4128F-ON, summarised ([page 968](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=968)), in a copy |
| How many of 100 pings are late or lost in the trace | illustrative, apart from the kind of result in step 2 |

**Added up:** in step 2, 97 answers at about 0.5 ms and 3 at 45 ms make an average of 1.8 ms. Three letters that lay in a tray are enough to make the average look nearly four times as bad, and no packet of the file share was among them.

## The picture

No address of a picture was seen. Use a drawing of a sorting office with a front desk. Do not copy anything.

## The map

A sorting office, seen from above. **Through the middle runs a wide belt, and letters go in at one side and out at the other without stopping.** **At the edge there is a small desk with one clerk.** On the desk lie a telephone, a diary, orders from the office next door, and at the very bottom a tray with "how are you?" on it. **Somebody in the street throws in letters addressed to the office itself, and they land in that tray.** **They stand there with a watch and write down how long the answer takes.** Meanwhile the belt runs, and none of its letters ever passes the desk. Above the tray there is a slot of a fixed width, and when too many come at once, some of them fall on the floor. In the street there is a second person with a watch. They have sent a letter to the house on the other side, and their watch shows nothing worth noting. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-clerk-and-the-belt`. **Ledger:** 100 pings: answered at once, answered late, lost. The total is 100 on every step.

| Step | What happens | At once / late / lost | What people with files notice |
|---|---|---|---|
| 1 | 100 pings through the switch, to a PC behind it | 100 / 0 / 0 | nothing |
| 2 | 100 pings to the switch itself | 97 / 3 / 0 | nothing |
| 3 | The same while the switch's processor is busy | 80 / 15 / 5 | nothing |
| 4 | At that very moment, 100 pings through it again | 100 / 0 / 0 | nothing |
| 5 | A cable on the way is bad, and the pings go through | 90 / 0 / 10 | slow copying |

Steps 3 and 4 make the claim together: the same switch at the same moment looks ill and is well. Step 5 is the one that should worry somebody, and it doesn't show if one pings only the nearest switch. The cost of Dell's advice is that the simple test isn't enough any more. One needs something behind the switch that answers, and one has to know the way there.

## Components, builds and tour

- **Categories:** belt, desk, clerk, tray, slot, letter to the office, letter through it, watch.
- **Builds:** A quiet switch. One with a busy processor. One with a bad cable behind it.
- **Signature step:** `slow-to-answer-quick-to-pass`
- **Question:** Pings to a switch sometimes take 50 ms, and pings through it to a PC always take less than one. What is wrong with the network? A: the switch is overloaded. B: nothing that these pings show. C: the PC is too fast. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The load on the switch's processor never changes a ping that goes through.
- A bad cable behind the switch never changes a ping to the switch.
- No step calls the switch faulty on the strength of pings to itself.

## Open questions

- The article is about OS9. The guide for OS10 shows the same two halves and a limit in front of the processor, but no numbers for ping were read.
- Some traffic does go over the small computer, for example what the chip has no entry for yet. Then a busy processor does slow somebody down. The twin should have that as a build.
- Programs that watch a network often ping switches and raise an alarm after a few lost ones. Is there advice from Dell on that? None was found.
