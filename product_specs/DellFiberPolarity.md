# Dell fiber links: light up only if the two strands change sides an odd number of times on the way

- **Twin:** `DellFiberPolarity` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellFiberCleaning` has a speck of dust on a plug. The spec for `DellConnectrixSFPReadings` measures how much light is lost. `DellTransceiver100GSR12` sends both ways through one strand, and so has no sides to change. Here no light is lost, each part is good, and still nobody hears anything.

## The idea

A fiber link is two strands of glass side by side. On one somebody talks, on the other they listen. So the strand that begins at a lamp must end at an eye. That means that somewhere on the way the two have to change places. An ordinary short cord does that by itself: what goes in on the left comes out on the right. With one cord between two switches it is always right. But in a building there are five pieces in a row: a cord, a panel in the wall, a long cable, another panel, another cord. Each of them either changes the sides or it doesn't. What counts is only whether the changes add up to an odd number. If there are three, it works. If one of the panels was wired by somebody with another habit, there are four, and then lamp shines on lamp and eye looks at eye. Anyone who tests a piece finds it sound. The light pen shows light at the far end. New optics change nothing. The cure is absurd and takes ten seconds: turn round one plug, anywhere.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In a 10G link between two Dell switches the lamps stayed off. There was light in the fiber, and other optics didn't help. A patch panel between the two sites had the wrong polarity. Turning the cord at that panel brought the link up | read in Dell's forum, summarised ([conversation](https://www.dell.com/community/en/conversations/networking-general/10g-link-between-switches-does-not-work/64a3fbbff4ccf8a8dea4deb4)) |
| Dell sells a fiber cable with many strands under the name "MPO Type B Crossover Cable" | read from Dell's shop, summarised ([470-ABPV](https://www.dell.com/en-us/shop/dell-networking-mpo-type-b-crossover-cable-multi-mode-fiber-om4-10-meter-customer-kit/apd/470-abpv/wifi-and-networking)) |
| Each connection has a sender and a receiver, and the sender at one end belongs to the receiver at the other | read from Dell, summarised ([article 000028053](https://www.dell.com/support/kbdoc/en-us/000028053/how-to-interpret-sfp-transceiver-tx-and-rx-power-levels-as-part-of-troubleshooting-the-sfp-transceiver)) |
| An ordinary two-strand cord changes the sides, and on many the two plugs can be taken apart and swapped | from memory |
| Five pieces, of which three change the sides | illustrative |

**Added up:** Two cords and the long cable change the sides, and the two panels don't. That is 3 of 5, and 3 is odd. With one panel that changes too it is 4, and then nothing works. With one cord turned it is 3 again.

## The picture

No address of a picture was seen. Use a drawing of two lanes that cross. Do not copy anything.

## The map

A long road seen from above, with two lanes, one red and one blue. At each end stands a house with a mouth on the left and an ear on the right. **The road consists of five pieces that have been laid one behind the other, and on three of them the lanes cross.** So from each mouth one comes to an ear. **Below is the same road once more, and there the lanes cross on four pieces: mouth ends at mouth, and ear at ear.** In both houses people are talking loudly. On each piece stands an inspector with a green tick. **A small counter hangs over the road. It doesn't show a number but only "odd" or "even".** At the far end somebody holds a hand in front of the road, and a red spot of light shines on it, and they nod. Beside them lies a heap of new mouths and ears in their boxes. **A hand lifts up the last piece and lays it down the other way round.** On it there is a yellow label: don't tidy this up. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `odd-or-even`. **Ledger:** the five pieces of the way: change the sides, go straight. The total is 5 on every step.

| Step | What happens | Change / straight | Link |
|---|---|---|---|
| 1 | The way as it was planned | 3 / 2 | up |
| 2 | A panel is replaced. The new one changes the sides as well | 4 / 1 | down |
| 3 | The pen shows light. New optics go in on both sides | 4 / 1 | down |
| 4 | Somebody turns round the plug of one cord | 3 / 2 | up |
| 5 | A year later a tidy person puts in an ordinary cord | 4 / 1 | down |

Step 3 makes the claim: there is no broken part here, and one can go on exchanging parts for as long as one likes. The fault isn't in a piece but in the number of them. That is why no test of a single piece finds it, and why the pen deceives. It shows that light arrives. It doesn't show at whose door. Step 4 makes it work and leaves a cord that is odd, and nobody can see that by looking at it. So step 5 is the price. Better would be to turn the panel back. But that hangs in the other building, and the cord is in one's hand. A label costs nothing.

## Components, builds and tour

- **Categories:** mouth, ear, two lanes, cord, panel, long cable, counter, inspector, label.
- **Builds:** One cord and nothing else. Five pieces as planned. One panel the other way. Two panels the other way. Twelve strands in one plug.
- **Signature step:** `every-piece-is-good`
- **Question:** Between two switches lie five good pieces of fiber. Light arrives, and the link stays down. What should you try first? A: stronger optics. B: turn one plug round, so that the strands change sides. C: a longer cable. Answer: B.

## Tests that only this twin has

- The two figures add to 5 on every step.
- The link is up exactly when the number of changes is odd.
- Two wrong panels cancel each other out, and nobody notices.
- New optics never change the state of the link.

## Open questions

- Which plugs can be turned round on the cords that Dell sells? On some the two are joined for good. It should be looked up, for step 4 depends on it.
- With plugs of twelve strands there are three ways to wire a cable, called A, B and C. Dell's shop names B, and no page of Dell's that explains it was found. For that build a standard would have to be read.
- Would a switch show that it hears nothing at all? From the readings one should see light sent and none received, at both ends. That would be the quickest way to find it.
- The case comes from one conversation in a forum. It fits what is generally known, but it isn't a page of Dell's own.
