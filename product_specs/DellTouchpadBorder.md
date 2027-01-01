# Latitude touchpad border: a strip at the edge that feels like the rest and does nothing, because palms come from there

- **Twin:** `DellTouchpadBorder` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellRuggedTouchModes` has a screen that takes rain for fingers. `DellSE2726HGS` and others trade one quality for another. `DellLatitude7350Detachable` holds itself back because of two hands. This one gives up part of its own surface, and keeps quiet about where it ends.

## The idea

Touchpads have grown, because people like the room. But a larger pad reaches to where the palms lie while somebody types. So each brush of a palm would be a touch, the cursor would jump into another line, and half a sentence would land there. Dell's answer on some Latitudes is a border along the edge that takes no notice of anything. One can't see it. The surface is the same piece, just as smooth. It only doesn't answer. For the palms that is exactly right, and nobody ever thanks it, for who notices a jump that didn't happen? What people do notice is the other thing. They press in the lowest corner, where the click was on the last laptop, and nothing comes. They drag a file to the edge and it falls from their finger. Then they call support, and support says that the laptop is well.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On the Latitude 9440 and 9450 2-in-1 the strip that does nothing is 10 mm deep at the top, 9 at the bottom and 3 at each side | read from Dell, summarised ([article 000223569](https://www.dell.com/support/kbdoc/en-au/000223569/&)) |
| Something that is being dragged may be let go when the finger comes into the strip | read in the same article |
| On the Latitude 7450 the strip is about 2 to 4 mm all round, and Dell names as reasons unwanted touches, palms and the stiffness of a larger pad | read from Dell, summarised ([article 000225571](https://www.dell.com/support/kbdoc/en-us/000225571/edge-of-the-touchpad-on-latitude-7450-does-not-respond-to-input?lang=en)) |
| In both articles Dell says that this is as designed, and offers no change | read in both |
| On the XPS 9500 and some sisters there was a strip of 8.2 mm and a dead square of 1 cm in the lower corners. A later update took the squares away and cut the strip at the top to 4 mm | read from Dell, summarised ([article 000184090](https://www.dell.com/support/kbdoc/en-nz/000184090/xps-9700-precision-5750-touchpad-functional-area)) |
| A pad of 140 by 90 mm | illustrative. The articles give no size |
| 100 touches in a morning, 24 of them palms | illustrative |

**Added up:** 140 less 3 and 3 is 134, and 90 less 10 and 9 is 71. 134 times 71 is 9,514 square millimetres out of 12,600, so 3,086 or about a quarter of such a pad would do nothing. Of the 100 touches 24 are palms at the edge, 6 are fingers at the edge, and 70 are fingers in the middle.

## The picture

No address of a picture was seen. Use a drawing of a garden with an invisible fence. Do not copy anything.

## The map

A laptop seen from above, with two hands over the keys. Below the keyboard is a large pad in one piece. **In the drawing a strip around it is shaded, and a switch takes the shading away, for on the real pad one can't see it.** **At the upper corners lie the two palms, half on the pad, and under them little waves go out and die in the strip.** In the middle a finger moves, and above it a cursor follows on the screen. **At the lower edge a second finger presses, and nothing on the screen moves.** Halfway across, a small file hangs from a third finger, and a dotted line shows where it will drop. On the screen stands a letter, and every sentence in it is where it belongs. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `where-the-pad-stops-listening`. **Ledger:** the 100 touches of one morning: let through, kept out, still to come. The total is 100 on every step.

| Step | What happens | Let through / kept out / to come | Times the cursor jumped while typing |
|---|---|---|---|
| 1 | The laptop is opened, and a letter has to be written | 0 / 0 / 100 | 0 |
| 2 | The person types. Palms brush the upper edge 24 times | 0 / 24 / 76 | 0 |
| 3 | 70 touches in the middle do what they should | 70 / 24 / 6 | 0 |
| 4 | Six times a finger works at the edge, and nothing happens | 70 / 30 / 0 | 0 |
| 5 | The same morning on a pad that listens everywhere | 100 / 0 / 0 | 24 |

Step 4 makes the claim: the strip has kept out thirty touches, 24 that nobody wanted and 6 that somebody did, and it can't tell them apart. It goes by the place and not by who is touching. So every millimetre more keeps out palms and fingers alike. Step 5 isn't a cure, it is the other bill. The cost of the strip falls entirely on those who don't know of it. Whoever does know it simply moves a finger's width inward, and the pad says nothing of it. A thin line on the surface would tell everybody, and it would spoil the look.

## Components, builds and tour

- **Categories:** pad, strip, palm, finger, cursor, letter, file, switch for the shading.
- **Builds:** The strip of the 9440. The thinner one of the 7450. No strip. The old XPS before and after its update.
- **Signature step:** `the-strip-cannot-tell-a-finger`
- **Question:** A new laptop's touchpad does nothing along its lowest edge, and works everywhere else. What is most likely? A: the pad is defective. B: the edge is meant to ignore touches. C: the battery is low. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Whether a touch is let through depends on its place alone.
- A wider strip never lets more through.
- The cursor jumps only when a palm has been let through.

## Open questions

- Modern pads also judge the size and shape of a touch, from memory. If Dell's do that as well, the strip is only a part of the defence, and step 5 would show fewer jumps.
- How large is the pad of the 9440 really? The quarter depends on it, and somebody could measure one.
- The XPS got a smaller strip through an update. Might the Latitudes get one too? Dell's articles say nothing of it.
- A pad that really is broken at its edge looks just like this one. The page needs a simple test that tells them apart, and none was read.
