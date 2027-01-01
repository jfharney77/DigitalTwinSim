# Networking MX5108n: has one port for each of the eight servers in its chassis, and none for the ninth

- **Twin:** `DellNetworkingMX5108n` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for [`DellPowerSwitchMX9116n`](DellPowerSwitchMX9116n.md) is about one switch that serves ten chassis. `DellPowerEdgeMX7000` has this switch in its catalog. This one is about the opposite wish, which is never to have more than one.

## The idea

Dell's MX7000 chassis takes eight servers, and in its back are bays for switches. There are two to choose from. The large one is made to grow. It has ports to which nine more chassis can be connected, and one pays for them whether they ever come or not. The small one is this. It has eight ports to the inside, exactly as many as there are places for servers, and enough to the outside that none of them has to wait. It fits like a glove. With a single chassis there is nothing it lacks and nothing that lies idle. That is also its limit. When a ninth server is wanted, it goes into a second chassis, and this switch can't reach it. There it all begins again, with two more switches, and the two halves now talk to each other through somebody else's network.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Eight ports of 25 gigabits to the inside. To the outside two of 100, one of 40 and four of 10 for copper cables | read in Dell's spec sheet at a dealer, summarised ([sheet](https://www.netsolutionworks.com/datasheets/DellEMCNetworkingMX5108nSpecSheet.pdf)) |
| 960 gigabits a second counted in both directions, 65 W at most | read in the same sheet |
| Dell calls it an "economical solution for single chassis configurations" | read from Dell, summarised ([MX I/O guide](https://delltechnologies.com/asset/en-ie/products/networking/briefs-summaries/PowerEdge_MX_IO_Guide.pdf)) |
| The larger MX9116n has 16 ports to the inside and 12 double ports for growing. This one has none | read in the same guide |
| It works with all Ethernet cards for the chassis except one with four ports | read in the same guide |
| Up to 20 chassis can be managed together | read in the spec sheet. That is about managing, not about one switch for many |
| Each outer port can lead outwards or to the second switch | read from Dell, summarised ([MX networking guide](https://www.dell.com/en-us/infohub/articles/dell-poweredge-mx-networking-deployment-guide-1)), in a copy from 2026-12-24 |
| The 40-gigabit port links the two switches of a pair | assumed for the twin |
| Whether it is still sold new | not known |

**Added up:** 8 x 25 are 200 gigabits to the inside. 2 x 100, 40 and 4 x 10 are 280 to the outside. Together that is 480, and in both directions 960, just as the sheet says. All eight servers at full speed need 200, and the two large ports alone carry 200.

## The picture

No address of a picture was seen. Use a drawing of the back of the chassis with its bays. Do not copy anything.

## The map

A chassis is cut open. **In front stand eight servers in a row, and from each a line runs straight to the back.** **There lies a flat switch with eight sockets, and each line has its own.** On the outer side it has seven more, two of them large. Below lies a second one just like it, and a short link joins the two. **To the right stands a second chassis with a single server in it. Its line runs towards the switch and stops in the air.** Behind it, faintly, is the larger switch with its twelve empty double ports. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fit`. **Ledger:** the switch's 480 gigabits of sockets: to the servers, outwards and to its twin, unused. The total is 480 on every step.

| Step | What happens | Servers / outwards / unused | Servers without a place |
|---|---|---|---|
| 1 | The switch is in and linked to its twin | 0 / 40 / 440 | 0 |
| 2 | Four servers and one large cable | 100 / 140 / 240 | 0 |
| 3 | All eight servers and the second cable | 200 / 240 / 40 | 0 |
| 4 | A ninth server is bought | 200 / 240 / 40 | 1 |
| 5 | A second chassis with two more switches takes it | 200 / 240 / 40 | 0 |

Step 3 makes the claim: every inner port is in use, and as much goes out as comes in. Step 4 is the cost. There are 40 gigabits free, on four copper sockets on the outside, and the ninth server isn't there. In step 5 nothing about this switch has changed, and just that is the point.

## Components, builds and tour

- **Categories:** inner ports, large outer ports, copper ports, link to the twin, chassis, larger switch, extender, network cards.
- **Builds:** A company with one chassis for good. One that knows it will have three. A chassis with four servers of double width, each with two cards.
- **Signature step:** `eight-and-not-nine`
- **Question:** All eight places in the chassis are taken, and you buy a second chassis. What does the MX5108n in the first one do for it? A: it serves it too, by an extender. B: nothing, the second needs switches of its own. C: it shares its eight ports. Answer: B.

## Tests that only this twin has

- The three figures add to 480 on every step.
- The first figure is never above 200.
- With both large cables in, servers at full speed never wait for the way out.
- A second chassis always brings two switches with it, however little is in it.

## Open questions

- Is it still on Dell's price list? The pages read are from the years after 2018 and say nothing about an end.
- Which port do Dell's own guides use for the link between the two? If it takes a 100-gigabit port as well, step 3 isn't free of waiting any more.
- From how many chassis on is the larger switch cheaper? That is the question of every buyer, and no price was read.
