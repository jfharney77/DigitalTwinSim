# Dell Pro 5 Wired ANC Headset (WH527): silences the fan it can predict and lets through the colleague it cannot

- **Twin:** [`DellPro5HeadsetWH527/`](../DellPro5HeadsetWH527/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProPremiumHeadset` counts what noise cancelling costs a battery. `DellPro5WirelessSpeakerphone` is about echo in a room. Nothing here explains what cancelling does to a sound, and this headset has no battery to talk about.

## The idea

Two things in a headset keep noise away, and people think it is one. The cushion is a wall. It stops high sounds, and low ones go through it as through any thin wall. The electronics do the opposite. Microphones hear the noise, and the speaker plays its mirror image, so that the two add up to nothing. That needs a moment, and it works while the sound changes slowly. The hum of a fan is ideal. A sharp consonant is over before the answer is ready. So one covers the low half and the other the high end, and between them is a gap. The gap is where speech is understood. That is why the office goes quiet and the person at the next desk does not.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Hybrid active noise cancellation", USB-C, $99.99 | read from Dell, summarised ([announcement](https://www.dell.com/en-us/blog/dell-raises-the-bar-for-business-headsets-with-smarter-audio-and-lasting-comfort)) |
| Hybrid means microphones outside and inside the ear cup. 5 microphones in all, about 185 g, a cable of 2 m. No figure for the cancelling is given | read from Dell, summarised ([Australian product page](https://www.dell.com/en-au/shop/client-audio-video/apd/dell-pro-5-wired-anc-headset-wh527/95p2t/-)) |
| Cancelling suits "constant droning sounds" and is "less effective on short/sharp sounds like voices". High sounds are left to the cushion | read in an encyclopedia, summarised ([Wikipedia](https://en.wikipedia.org/wiki/Noise-cancelling_headphones)) |
| In good over-ear headphones the electronics take off 30 to 35 dB at 200 Hz, 25 to 30 at 500, 15 to 20 at 1 kHz, 5 to 10 at 2 kHz and almost nothing above 4. The cushion takes 0 to 5 below 200 Hz and 15 to 25 above 2 kHz | read from one test site, summarised ([Product Lab Tested](https://productlabtested.com/reviews/noise-canceling-how-it-works/)). These are the best products it measured and not this one |
| Much of what makes words clear lies around 2 kHz | from memory. Check before building |
| Without the cable there is no cancelling | inferred: it has no battery |
| A band counts as quiet when 15 dB or more are taken off it | illustrative, and the choice decides the ledger |

**Added up:** hearing is cut into eight bands of an octave: 63, 125, 250 and 500 Hz, 1, 2, 4 and 8 kHz. By the figures above the electronics do the first five, the cushion the last two, and at 2 kHz neither reaches 15.

## The picture

Dell's product page has photographs, and no address of one was seen. Dell notes there that one picture shows another model, so check that the view is really this headset. Pair the ear cups, the arm with the microphone, the cable and the controls. The microphones inside are not visible and are listed so. Show it live from Dell (skill, step 8). Do not copy it.

## The map

One ear cup cut open: **the cushion**, the microphone outside, the microphone inside, the speaker, the chip between them. To the right **eight bars, one for each band, coloured by who quiets it**. Above the bars two shapes: the hum of a fan, low and wide, and a voice, whose peak stands over **the uncoloured bar**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `quiet`. **Ledger:** the eight bands: quieted by the electronics, quieted by the cushion, getting through. The total is 8 on every step.

| Step | What happens | Electronics / cushion / through |
|---|---|---|
| 1 | The headset is put on, cancelling off. The hiss is gone and the hum is not | 0 / 2 / 6 |
| 2 | Cancelling on | 5 / 2 / 1 |
| 3 | The fan. All of its sound lies in the lowest three bands. It disappears | 5 / 2 / 1 |
| 4 | The colleague at the next desk. Most of the voice is gone, and the part at 2 kHz is not. Two words are understood, and the thought is lost | 5 / 2 / 1 |
| 5 | The cable is pulled out | 0 / 2 / 6 |

Steps 3 and 4 make the claim together: the headset does exactly the same, and one noise is gone and the other is not. The cost is in the shape. A quieter office makes the voice stand out more.

## Components, builds and tour

- **Categories:** cushion, microphones outside and inside, the chip, bands of sound, hum and speech, the microphone for the other side, cable, controls, the wireless sisters.
- **Builds:** Somebody beside a ventilation shaft, for whom it does everything it promises. Somebody in an open office full of calls, who gains more from a closed door or from music that covers the gap.
- **Signature step:** `the-gap-is-where-words-are`
- **Question:** You switch cancelling on in an open office. Which sound is still clearest? A: the ventilation. B: the voice at the next desk. C: the traffic outside. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- Each band is given to whoever takes off 15 dB, from a table with a source. No step names a band by hand.
- Changing the source of the noise never changes the ledger. It changes only what is heard.
- With the cable out the electronics have no band.

## Open questions

- No figure for this headset exists in what was read, and the ones used come from the best products a test site measured. A measurement or a review with a curve is needed, or the page must say "a headset of this kind" throughout.
- Whether it sits on the ear or around it. The cushion does less if it sits on it, and then the last two bands may be open as well.
- The microphone on the arm removes noise for the person at the other end, by other means. The page should keep the two apart, because Dell's texts put them side by side.
