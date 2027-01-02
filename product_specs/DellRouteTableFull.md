# PowerSwitch route table: learns 40,000 ways and has room in its chip for 32,768, so it knows the rest and can't use them

- **Twin:** `DellRouteTableFull` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellEnterpriseSONiC` restarts parts of its software while the chip goes on with the table it has. `DellPowerSwitchZ9864F` runs out of ports before it runs out of speed. The spec for `DellSwitchPolicyRouting` has a rule in two places. This one has one list in two places, and the second is shorter.

## The idea

A switch that also routes has two memories for the ways. One is large and belongs to its software. There it collects what the neighbors tell it: this town is over here, that one over there. The other is small and very fast and lies in the chip. Only from that one are packets sent, because nobody has time to ask the software for each. As long as there are few ways, the two lists are the same, and no one remembers that there are two. Then the neighbor begins to pass on everything it knows, and one evening the fast one is full. The software goes on learning. If one asks the switch whether it knows the way to a certain town, it says yes and shows it. But the packets for that town don't get there, for the place that decides has never heard of it. One can get more room for ways. It is taken from the room for something else.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| If the chip's table is full, new routes aren't put into it. It can happen with any version of OS10, and Dell won't repair it in software, since it is a limit of the hardware | read from Dell, summarised ([article 000322394](https://www.dell.com/support/kbdoc/ar-qa/000322394/dell-networking-os10-routes-are-not-being-installed)) |
| On the S5248F the ordinary profile has room for 163,840 device addresses, 147,456 hosts and 32,768 routes | read in the same article |
| The profile "scaled-l3-routes" has room for 32,768 device addresses, 16,384 hosts and 131,072 routes | read in the same article |
| A route of the newer address kind, IPv6, takes two places | read in the same article |
| Other ways out are to hold back routes that aren't needed, or a switch with a larger table | read in the same article |
| A change of profile takes effect only after a restart | from memory |
| What becomes of the packets for a way that isn't in the chip | inferred. They follow a more general way if there is one, and are dropped if not |
| 40,000 routes, all of the older kind | illustrative |

**Added up:** 40,000 less 32,768 is 7,232, and so many have no place. With the other profile there are 131,072 places for routes, four times as many, and for hosts 16,384, which is a ninth of before.

## The picture

No address of a picture was seen. Use a drawing of a large atlas and a small card beside the steering wheel. Do not copy anything.

## The map

A sorting hall with a long belt. At the belt stands a sorter with a card on a string, and looks at it for every parcel. **The card has a fixed number of lines, and the last one is written full.** In the office behind a pane of glass sits somebody with a thick atlas, and adds ways whenever the telephone rings. **Between the office and the belt is a slot for slips, and behind it on the floor lie slips for which there was no line any more.** **A parcel for a small town comes along. In the atlas the town has a red circle. On the card it isn't there.** The sorter puts it into the bin for everything else, if there is one. On the wall hang three other cards. They are equally large and ruled in another way, one with more lines for towns and fewer for houses. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `known-in-the-office`. **Ledger:** the 40,000 routes that the neighbor has to offer: in the chip, known only to the software, not learned yet. The total is 40,000 on every step.

| Step | What happens | Chip / software only / not learned | Room for hosts |
|---|---|---|---|
| 1 | In the first months the neighbor passes on half | 20000 / 0 / 20000 | 147,456 |
| 2 | It passes on more, and the last line of the card is filled | 32768 / 0 / 7232 | 147,456 |
| 3 | The rest arrives. The software takes it in, and the chip has no place | 32768 / 7232 / 0 | 147,456 |
| 4 | Another profile is chosen. The switch restarts and knows nothing for a while | 0 / 0 / 40000 | 16,384 |
| 5 | It has learned everything anew, and all of it fits | 40000 / 0 / 0 | 16,384 |

Step 3 makes the claim: whoever asks the switch gets the right answer for all 40,000, and 7,232 of them can't be used. The knowledge is there, one pane of glass too far back. So one looks for the fault at the neighbor and at the cable and everywhere but in the chip. Step 5 isn't growth, it is another division. The card hasn't become larger, and for hosts a ninth is left. For a switch with servers under it that may be the greater trouble. The quieter way is to ask the neighbor for less, since most of the 40,000 lead in the same direction anyway.

## Components, builds and tour

- **Categories:** belt, sorter, card, atlas, slot, slips on the floor, parcel, cards on the wall.
- **Builds:** Few routes. A full table. The profile for routes. Fewer routes from the neighbor.
- **Signature step:** `in-the-atlas-not-on-the-card`
- **Question:** A switch shows a route when asked, and packets for it still don't arrive. Other routes work. What might be the reason? A: the route is wrong. B: the chip's table was full, and only the software knows it. C: the town doesn't exist. Answer: B.

## Tests that only this twin has

- The three figures add to 40,000 on every step.
- The first figure is never above what the chosen profile has room for.
- A packet is sent by what is in the chip and by nothing else.
- No profile has more room than another for everything at once.

## Open questions

- Does the switch warn when the table is nearly full? The article shows how to look with a command for experts. A plain message would be half the cure.
- Which routes are left out, the newest or some others? The trace takes the newest.
- Do the three kinds of room really share one memory? It fits the figures, and the article gives only the table.
- With the new kind of address the table would be full at 16,384 routes. That makes a build of its own.
