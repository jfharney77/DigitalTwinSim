# PowerSwitch BPDU guard: turns a desk's port off as soon as another switch speaks on it, and takes the people behind it off the network too

- **Twin:** `DellBPDUGuard` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellSpanningTree` has the switches choose a head among themselves. The spec for `DellPortSecurity` counts the devices at a port. The spec for `DellStormControl` counts the noise once it is there. This one waits for a single sentence that a desk should never say.

## The idea

Switches talk to each other every few seconds. They say who they are and which of them is the head of the network, and from that they work out which cables to use. A laptop never says such a thing. So a port at a desk needs no counter and no list to notice that something is wrong. If the sentence arrives there, somebody has plugged in a switch. That is mostly harmless and well meant: four people around one socket, and an old switch from the storeroom. But the old one may have a lower number than the switch in the cellar, and then the whole building takes it for the head. The guard doesn't discuss it. It turns the port off at the first sentence. The building notices nothing, and the four people at that desk have no network at all. Dell's switch leaves it that way until somebody turns the port on again by hand, unless a timer has been set. And the timer doesn't ask whether the old switch is gone.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| When OS10 finds a violation of the BPDU guard at a port, it turns the port off. It can be told to block the port instead | read in Dell's guide for OS10 10.4.3, summarised ([page 324](https://www.manualowl.com/m/Dell/PowerSwitch-S5212F-ON/Manual/592172?page=324)) |
| Turning off is the default. Coming back by itself is not: without that option the port stays down until somebody resets it | read in Dell's guide for OS10 10.5.0, summarised ([page 460](https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=460)) |
| With the option the port comes back after 300 seconds. Any time from 30 to 65,535 seconds can be set | read in the same guide |
| The guard is switched on port by port, with `spanning-tree bpduguard enable` | read in the US military's security rules for OS10, summarised ([audit page](https://www.tenable.com/audits/items/DISA_STIG_Dell_OS10_Switch_Layer_2_Switch_v1r1.audit:92784436cf5bc6b2739982461c639712)) |
| The reason the rules give is a strange switch with a lower number, which becomes the new head and has the network arranged afresh | read on the same page |
| That a very simple switch says nothing of its own, so that the guard doesn't hear it until its cables make a loop | from memory |
| 48 people on a floor, four of them behind one socket, and a floor that stands still for a moment when the head changes | illustrative |

**Added up:** 48 people less the 4 behind the socket are 44. An hour has 3,600 seconds, and with 300 seconds between two tries the port comes up and is turned off again 12 times.

## The picture

No address of a picture was seen. Use a drawing of a corridor with doors and a porter. Do not copy anything.

## The map

A corridor is seen from above, with 48 doors, and at the end sits the head of the house with a crown of paper. **At every door hangs an ear, and beside the ear is written one single sentence: "I am a switch".** Behind the doors people work, and nobody says it. **At one door four people stand round a small grey box, and the box opens its mouth.** Its crown is older than the one at the end of the corridor, and the number on it is lower. **The door falls shut at the first word.** The paper crown at the end doesn't even move. **Beside the shut door hangs a clock without hands.** Somebody can give it hands, and then it opens the door every five minutes, the box says its sentence, and the door falls shut again. Farther along a second box stands behind a door and is silent, and its ear hangs there and hears nothing. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-sentence`. **Ledger:** the 48 people on a floor: working, cut off by the guard, cut off by the disturbance. The total is 48 on every step.

| Step | What happens | Working / by the guard / by the disturbance | Times the port is turned off in an hour |
|---|---|---|---|
| 1 | Every person has a socket | 48 / 0 / 0 | 0 |
| 2 | Without the guard, the old switch is plugged in and becomes the head | 0 / 0 / 48 | 0 |
| 3 | The same with the guard | 44 / 4 / 0 | 1 |
| 4 | The timer is set to 300 seconds, and the old switch is still in | 44 / 4 / 0 | 12 |
| 5 | A simple switch that says nothing takes its place | 48 / 0 / 0 | 0 |

Step 3 makes the claim: 44 people don't notice anything, and 4 pay for it. They have done nothing bad. They wanted four sockets. Step 4 is the cost of comfort, because the timer brings the same quarrel back twelve times an hour. Step 5 looks like the good end and isn't one. The guard hasn't allowed the box. It hasn't heard it.

## Components, builds and tour

- **Categories:** ear, sentence, door, crown, old switch, silent switch, clock, corridor.
- **Builds:** Guard off. Guard on, reset by hand. Guard on, with a timer.
- **Signature step:** `one-sentence-shuts-the-door`
- **Question:** A port with the BPDU guard is turned off, and the timer is on. The strange switch is still plugged in. What happens after 300 seconds? A: the port stays off. B: the port comes up and is turned off again. C: the switch is let in. Answer: B.

## Tests that only this twin has

- The three figures add to 48 on every step.
- With the guard on, a switch that speaks never becomes the head.
- The number of people cut off by the guard is always the number behind that one socket.
- A silent box never sets the guard off.

## Open questions

- How long does the floor stand still in step 2? With today's protocol it may be a second or less, and the step should then say "for a moment" beside the 48. It has to be measured or read before building.
- The guide's page about the commands was read, and the page that explains the guard and the edge port together wasn't.
- The time of 300 seconds comes from the guide for 10.5.0. A newer one should be read for the same figure.
