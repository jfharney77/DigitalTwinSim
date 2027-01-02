# Connectrix optics readings: measures the light at both ends, and finds the guilty part by moving one plug there and back

- **Twin:** `DellConnectrixSFPReadings` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellFiberCleaning` has a dirty plug that passes its dirt on. The spec for `DellCopperCableTest` listens for an echo in copper. `DellConnectrixDS8820B` takes three speeds and no more. This one is about three numbers in a row, and about the order in which one must take them.

## The idea

In each port of a storage switch sits a small lamp with an eye beside it. Both can count. The lamp says how much light it sends out, and the eye says how much arrives. If you read the lamp at one end and the eye at the other, you know how much was lost on the way. That sounds like the end of the search, and it is the beginning. Too little light can come from a tired eye, from dust on a plug or from a bent fiber in the wall. To find out which, one moves the plug to the neighboring port, reads, and then, and that is what most people leave out, puts it back and reads again. If the light is good over there and bad again at home, it is the port. If it is bad in both places, it is the line. But if it is good at home too, all at once, nothing was broken. It was a grain of dust, and it fell off when you pulled the plug. Whoever stops after the second reading throws away a good part and is praised for it.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Each connection has a sender and a receiver in each direction. The value sent at one end and the one received at the other belong together | read from Dell, summarised ([article 000028053](https://www.dell.com/support/kbdoc/en-us/000028053/how-to-interpret-sfp-transceiver-tx-and-rx-power-levels-as-part-of-troubleshooting-the-sfp-transceiver)) |
| The example there shows 560.4 µW sent and 466.6 µW received, and a lower alarm at 31.6 µW for receiving | read in the same article |
| The test has three readings: before, moved, and moved back. Low, good, low means the port's part. Low, good, good means dirt. Low three times means the line or the other end | read in the same article |
| If too little is sent, the sender itself is to blame | read in the same article |
| "The number 1 issue related to link related problems are dirty cables and optics." | quoted from the same article |
| The sent 560 and the received 467 are taken here as the two ends of one line | illustrative. In the article they are readings of one and the same part |
| 25 µW with the dust on it | illustrative |

**Added up:** 560 sent and 467 received leave 93 on the way. That is a sixth, or 0.8 dB. With dust 25 arrive, and 535 are lost. 25 is below the alarm at 31.6.

## The picture

No address of a picture was seen. Use a drawing of two people with lanterns on two hills. Do not copy anything.

## The map

Two hills with a valley between them. On each stands a small house with a lamp and a window. From the left lamp a beam goes over to the right window. **Beside the lamp is a dial, and beside the window there is one too, and between the two stands a third that only shows the difference.** On the right, where the beam enters, there are two windows side by side, and the beam can be swung from one to the other by a lever. **On the pane of the first sits a speck, no larger than a fly, just where the beam comes in.** **On the sill lie three cards in a row: "here", "next door", "here again". On the third there is no figure yet.** A hand is already reaching for a box with a new window in it. **On the floor below the pane lies the speck.** In the valley one sees a tree that could stand in the way, but it doesn't. On the wall hangs a cloth on a nail, as good as new. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `here-next-door-here-again`. **Ledger:** the 560 µW that the far lamp sends: arrived, lost on the way. The total is 560 on every step.

| Step | What happens | Arrived / lost | What one would conclude now |
|---|---|---|---|
| 1 | A good line | 467 / 93 | nothing |
| 2 | Months later there are errors. First reading, at home | 25 / 535 | port, plug or line |
| 3 | Second reading, at the neighboring port | 460 / 100 | the port is broken |
| 4 | Third reading, at home again | 460 / 100 | it was dust |
| 5 | Plug and port are cleaned | 467 / 93 | it was dust |

Step 4 makes the claim: the third reading turns the verdict of the second into its opposite, and costs half a minute. After step 3 everything speaks for a broken port. A new part is ordered and put in, and it works. It would have worked with the old one too, and nobody will ever know. Dell's article says what is most often to blame, and it isn't the optics. Step 5 is part of it, for dust that has fallen off may have fallen on the plug next door. What the test costs is a connection that is cut three times for a moment. On a line that isn't doubled one can't do that at noon.

## Components, builds and tour

- **Categories:** hill, lamp, window, beam, dial, lever, speck, cards, cloth.
- **Builds:** A speck of dust. A port that has really failed. A bent fiber in the wall. A lamp that has grown weak.
- **Signature step:** `the-third-reading-turns-it-round`
- **Question:** A port receives too little light. At the neighboring port the same cable is fine, and back at the first port it is fine as well. What was it? A: a broken port. B: dust that came off when the plug was moved. C: a broken cable. Answer: B.

## Tests that only this twin has

- The two figures add to 560 on every step.
- After two readings a broken port and a speck of dust give the same picture.
- A weak lamp shows at the far dial before anyone moves a plug.
- No verdict before the third reading.

## Open questions

- Can one always take the far end's value? If at the other end there is a server and not a switch, its card may not show one. Then only the eye is left, and the third dial falls away.
- The two figures in the ledger come from one example part in the article. Real values from the two ends of one line would be better.
- Do both makers of Connectrix switches show the same four limits? The article has an example for each, and they look different.
- The swap test on a live storage line needs a second path. The page should say that loudly, perhaps with a link to `DellPowerPath`.
