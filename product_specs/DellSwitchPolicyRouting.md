# PowerSwitch policy routing in a pair: two switches with the same clever rule send a packet back and forth until it dies

- **Twin:** `DellSwitchPolicyRouting` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchS5448F` is a pair that servers see as one switch. The spec for `DellSwitchManagementVRF` has two address books in one switch. `DellSRDFAsynchronous` and others lose things in between on purpose. Here both switches are right, both follow the same order, and together they do something that neither would do alone.

## The idea

Normally a switch looks at where a packet wants to go and sends it along the shortest way. Sometimes one wants something else: whatever comes from the accounts department should take the long way past the inspector. For that there is a rule, and the rule goes before the map. Two switches that work as a pair both get it, for they are supposed to do the same. Now a packet arrives at the first. The rule holds, the way leads over the partner, so it goes across. The partner looks at it, and the rule holds there too. So it follows the rule, and doesn't ask whether somebody has already done that. It sends the packet where the rule says, and that is the wrong way from there, or straight back. Each packet carries a number that goes down by one at every station. At nought it is thrown away. With one switch alone everything runs, and that is the oddest thing about the fault.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On Dell's OS10, such a rule in a pair of switches can send traffic wrongly when it comes over the link between the two | read from Dell, summarised ([article 000357162](https://www.dell.com/support/kbdoc/en-us/000357162)) |
| "Traffic works correctly when it uses only one VLT peer switch." | quoted from the same article |
| The reason is that the rule also matches what arrives at the second switch over the link between them | read in the same article |
| The message "Time To Live exceeded" may be seen | read in the same article |
| The cure is to switch the rule off for the pair, or to build it anew in two parts: first what is to be routed in the ordinary way, and then the rest | read in the same article |
| The number in a packet often starts at 64 and falls by one at each station | from memory |
| That a packet goes back and forth between the two until the number is used up | inferred from the message. The article speaks of a wrong destination and draws no loop |
| 100 packets, half of which land at each switch | illustrative |

**Added up:** 64 less one for each station is nought after 64 stations. Between two switches that is 32 times there and 32 times back. Of 100 packets 20 come in the quiet beginning, 20 in the pair, 20 in the test and 40 after the repair.

## The picture

No address of a picture was seen. Use a drawing of two porters and one parcel. Do not copy anything.

## The map

Two doors side by side with a passage between them, and at each door a porter. **Over both desks hangs the same order in the same frame: blue parcels go by way of the inspector.** From the first door the way to the inspector leads through the passage and past the second porter. **The second takes the blue parcel, looks up at the order and sends it on its way, and the way begins with the passage.** On the parcel is a strip with 64 small tabs, and each porter tears one off. **On the floor of the passage lie torn tabs, a whole heap.** At the far end stands the inspector with folded hands. On the wall leans a second frame, not hung up yet. It has two lines, and the first says: what comes through the passage has already been dealt with. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-same-order-over-both-desks`. **Ledger:** 100 blue packets: arrived, died on the way, still to come. The total is 100 on every step.

| Step | What happens | Arrived / died / to come | Switches at work |
|---|---|---|---|
| 1 | One switch is set up with the rule, and it does what it should | 20 / 0 / 80 | 1 |
| 2 | The second joins with the same rule. Half of the next twenty come in at the wrong side | 30 / 10 / 60 | 2 |
| 3 | One packet is followed. It crosses the passage until its last tab is gone | 30 / 10 / 60 | 2 |
| 4 | For a test the second is switched off, and all is well again | 50 / 10 / 40 | 1 |
| 5 | Both get the order in two parts | 90 / 10 / 0 | 2 |

Step 3 makes the claim: sixty-four times somebody did exactly what the order says, and the packet got nowhere. Nobody made a mistake at any station. The order was written for one desk and hung over two. Step 4 misleads, for it seems to prove that the second switch is broken. The cost of the repair is a longer rule that has to say what it doesn't mean. And whoever adds a network later must think of the first part as well as the second.

## Components, builds and tour

- **Categories:** porter, passage, order in a frame, parcel, strip of tabs, inspector, second frame.
- **Builds:** One switch. Two with the simple rule. Two with the rule in two parts. Two with the rule switched off.
- **Signature step:** `sixty-four-times-correct`
- **Question:** With either switch alone a rule works, and with both together some packets vanish. Why? A: one switch is broken. B: the second applies the rule again to what the first has already sent on. C: the cable is too short. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- At every station the order is followed to the letter.
- A packet's number only ever falls, and at nought it is gone.
- With one switch at work nothing dies, whichever of the two it is.

## Open questions

- Is it a ping-pong between the two or a wrong exit with a loop further off? The article fits both, and the picture of the passage depends on it.
- Is this a fault that later software repairs, or how the thing is meant? Dell offers a way around and names no version.
- Does the switch name the packets that died? It may send a message to the sender, and then the sender's own tool would show the sixty-four stations.
- Half of the traffic at each side is an assumption. In practice the sender's own sorting decides, and it may be far from even.
