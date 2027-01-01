# PowerSwitch minimum links: shuts a bundle with one good cable left, so that the traffic takes the other bundle and arrives

- **Twin:** `DellPortChannelMinLinks` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellUplinkFailureDetection` puts out the lights on the server side when the way up is dead. The spec for `DellLACPFallback` opens one cable of a pair to somebody who can't speak. Here the way up isn't dead at all. It has become too narrow, and nobody would say so.

## The idea

Two bundles of cables lead up from a switch, three cables in each. The switch shares the traffic between the bundles, half and half. If one cable breaks, the bundle has two left, and nobody notices. If a second breaks, it has one left. And the bundle still says "I'm up". That is true. So the switch goes on sending it half of everything, and half of everything doesn't fit through one cable. The other bundle is half empty beside it. Part of the work is slow and part is not, depending on which bundle a conversation happens to be on, and those are the worst faults to find. With a rule called minimum links one can say beforehand: with fewer than two, don't pretend. Then the switch takes the bundle down, although a healthy cable is in it, and everything goes to the other one, where there is room. It gives up a hundred gigabits and gains forty that used to be lost.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On Dell switches with SONiC the command `min-links` sets how many cables a bundle needs. The default is 0 | read from Dell, summarised ([article 000217739](https://www.dell.com/support/kbdoc/en-us/000217739/dell-networking-sonic-static-and-lacp-portchannel)) |
| In Dell's example it is set to 2. When only one cable is left, the bundle goes down, and the reason shown is min-links | read in the same article |
| All cables in a bundle must have the same speed | read in the same article |
| That a switch with two equal ways up shares by conversation and doesn't look at how wide each way is | from memory. It is the usual behaviour, and some switches can weigh the ways |
| Two bundles of three cables of 100 Gb/s, and 280 Gb/s to carry | illustrative |

**Added up:** each bundle gets 140 of the 280. With three cables it has room for 300, with two for 200, with one for 100. At one cable 40 are lost. If that bundle is shut, the other one gets all 280 and has room for 300.

## The picture

No address of a picture was seen. Use a drawing of two bridges with three lanes each. Do not copy anything.

## The map

A river with two bridges, each with three lanes. **On the near bank stands a signpost that sends every second car to the left and every second one to the right, without looking up.** Over each bridge hangs a green lamp. **On the left bridge two lanes have fallen into the water, and the lamp is still green.** Cars are pushed off the edge in front of the one lane that is left. On the right bridge there is more room than anybody needs. **Then a hand hangs a sign on the left bridge that says "not with fewer than two". The lamp goes red and a barrier comes down, in front of a lane that is perfectly sound.** **The signpost turns, and everybody drives over on the right.** Later a lane falls on the right as well, and on the left the sound one still lies behind its barrier, with nobody on it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `not-with-fewer-than-two`. **Ledger:** the 6 cables: carrying, sound but shut, broken. The total is 6 on every step.

| Step | What happens | Carrying / sound but shut / broken | Lost, in Gb/s |
|---|---|---|---|
| 1 | Two bundles of three | 6 / 0 / 0 | 0 |
| 2 | A cable breaks in the left bundle | 5 / 0 / 1 | 0 |
| 3 | A second one breaks there, and there is no rule | 4 / 0 / 2 | 40 |
| 4 | The same again, with a minimum of two | 3 / 1 / 2 | 0 |
| 5 | Now a cable breaks in the right bundle too | 2 / 1 / 3 | 80 |

Step 4 makes the claim: one cable fewer is at work than in step 3, and more arrives. Step 5 is the cost. Two cables have to carry everything, 80 are lost, and a sound one lies idle beside them because a rule says so. With nowhere else to go, half a bridge is better than none, and where there is only one bundle the rule does nothing but harm.

## Components, builds and tour

- **Categories:** bundle, cable, signpost, lamp, barrier, rule, lost traffic.
- **Builds:** No rule. A minimum of two. A minimum of three. One bundle only, with the rule.
- **Signature step:** `fewer-cables-more-arrives`
- **Question:** Two bundles of three cables share the traffic equally. In one of them only one cable is left, and the other has room for everything. What is best? A: keep the one cable in use. B: shut that bundle. C: add a rule for more speed. Answer: B.

## Tests that only this twin has

- The three figures add to 6 on every step.
- The signpost never looks at how wide a bundle is, only at whether its lamp is green.
- A minimum of 0 never shuts a sound cable.
- With only one bundle, the rule can lose traffic and can't save any.

## Open questions

- Dell's article shows the command and not the reason for it. The reason here is the usual one and should be found in Dell's own words.
- Is there the same rule in OS10? The article is about SONiC. A search found only the page for SONiC.
- Can Dell's SONiC weigh two ways by their width? Then step 3 would be milder, and the rule would matter less.
- Must both ends be set alike? If one end shuts and the other doesn't, it could look odd for a while. It wasn't read.
