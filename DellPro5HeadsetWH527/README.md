# DellPro5HeadsetWH527

A twin of Dell Pro 5 Wired ANC Headset. Its one idea: **An office headset that silences the fan and lets the colleague through: electronics take the low bands, the cushion takes the high ones, and speech is clearest in the gap between them. Dell gives no figures, so the numbers come from similar headsets.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPro5HeadsetWH527.md`](../product_specs/DellPro5HeadsetWH527.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPro5HeadsetWH527        # backend :8246, frontend :5419
```

Trace endpoint: `GET /api/quiet` (8 steps, the last 5 of them the act, `quiet`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-gap-is-where-words-are` (`#tour/the-gap-is-where-words-are`); the beat before it, `the-fan-goes`, carries the question.

## The act

Who quiets each band of sound, in bands. The rows add to the last column on every step.

| Step | Label | Quieted by the electronics | Quieted by the cushion | Getting through | All bands |
|---|---|---|---|---|---|
| 3 | Put on, with cancelling off | 0 | 2 | 6 | 8 |
| 4 | Cancelling switched on | 4 | 2 | 2 | 8 |
| 5 | The fan in the ceiling | 4 | 2 | 2 | 8 |
| 6 | The colleague at the next desk | 4 | 2 | 2 | 8 |
| 7 | The cable is pulled out | 0 | 2 | 6 | 8 |

Under the map the reader sets "The noise" (4 choices) and "The electronics" (4 choices) and "Quiet means at least" (4 choices). The page looks up one of 64 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- On-ear headset of about 185 g with a 200 cm USB-C cable and buttons on the cable. Hybrid noise cancelling with microphones outside and inside the ear cup. Five microphones in all, one of them on an arm. No figure is given for how much noise is taken off. [Dell Australia, Dell Pro 5 Wired ANC Headset WH527](https://www.dell.com/en-au/shop/client-audio-video/apd/dell-pro-5-wired-anc-headset-wh527/95p2t/-), read 2026-12-30.
- $99.99. "Desk-based professionals who want advanced noise cancellation without managing battery life." Ear cushions can be replaced. [Dell, business headsets announcement](https://www.dell.com/en-us/blog/dell-raises-the-bar-for-business-headsets-with-smarter-audio-and-lasting-comfort), read 2026-12-30.

**Read elsewhere**

- Electronics alone, measured on an over-ear headphone of about 305 euros: 19.0 dB at 63 Hz, 25.8 at 125, 24.4 at 250, 17.2 at 500, and nothing listed from 800 Hz up. Two other headphones, of about 330 and 90 euros, are in the same tables. [Zatorska, Łuczyński and Bartnik, Convergence Time Measurement Method of Active Noise Cancelling Headphones, Acoustics 2024](https://www.mdpi.com/2624-599X/6/4/60/html), read 2026-12-30.
- Cushion alone, measured on one Logitech Zone Wireless: a little above 6 dB at 2 kHz and 33 dB at 7 kHz, and none given for low sounds. On that headset the electronics took off about 10 dB at 230 Hz and more than 2 dB below 600 Hz. [Allion Labs, ANC headphone measurement](https://www.allion.com/anc-headphone/), read 2026-12-30.
- The Logitech Zone Wireless is worn "Over the head, on ear", like the WH527. [Logitech, Zone Wireless specifications](https://hub.sync.logitech.com/zonewireless/post/specifications---zone-wireless-WIuMK8gGql8QGov), read 2026-12-30.
- Good headphones reach 20 to 30 dB with electronics from 50 to 500 Hz and a few dB beyond 1 kHz. Voices lie between about 300 Hz and 3 kHz. [FizziQ glossary, Active noise reduction](https://www.fizziq.org/en/glossary/active-noise-reduction/), read 2026-12-30.
- Cancelling works best on constant low sounds and is "less effective on short/sharp sounds like voices". Hybrid means microphones outside and inside. [Wikipedia, Noise-cancelling headphones](https://en.wikipedia.org/wiki/Noise-cancelling_headphones), read 2026-12-30.
- In two speech tests, the narrow bands that mattered most for understanding words were centred on 1,600 Hz and 1,370 Hz. [Speech intelligibility band-importance study, PubMed Central PMC3548885](https://pmc.ncbi.nlm.nih.gov/articles/PMC3548885), read 2026-12-30.
- 10 dB less is heard as about half as loud. It is a rule of thumb. [HyperPhysics, loudness](https://hyperphysics.gsu.edu/hbase/Sound/loud.html), read 2026-12-31.

**Worked out from those**

- The cushion's other values lie on a straight line through its two measured points, by octave: nothing at 1 kHz, 6 dB at 2 kHz, 21 at 4 kHz and 36 at 8 kHz. 1,370 Hz falls into the 1 kHz band and 1,600 Hz into the 2 kHz band, the two that stay open.

**Chosen for this example**

- A band counts as quiet when 10 dB or more is taken off. With 15 dB as the limit the answer is the same. The electronics are those of the 305 euro over-ear headphone and the cushion that of the Logitech, so this is "a headset of this kind" and no measurement of the WH527.
- The fan's sound in the three lowest bands, the voice in the four from 250 Hz to 2 kHz, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The page that the spec took its dB figures from no longer has any. They are replaced by two published measurements: a 2024 study for the electronics and a test laboratory for the cushion.
- With those figures the gap is two bands wide, 1 and 2 kHz, and not one. The ledger reads 4, 2 and 2 with cancelling on, where the spec had 5, 2 and 1.
- A band counts as quiet from 10 dB and not from 15. The ledger is the same with both, and the what-if panel has 6, 10, 15 and 20.
- The spec asked whether the headset sits on the ear or around it. Dell's Australian page says on the ear, so the cushion's figures come from another on-ear headset.
- The spec had the 2 kHz claim about words from memory. A study is cited now, and it puts the most important bands at 1,370 and 1,600 Hz.
- Still open: any measurement of the WH527 itself. Its electronics may take off less than the over-ear headphone used here, and then the gap is wider.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the eight bands are the total on every step
- the cushion passes through its two measured points
- a band belongs to whoever takes off enough
- the fan goes and the voice stays with nothing changed
- the bands that matter most for words are in the gap
- none of the measured electronics silences a voice
- without the cable the electronics have no band
- the kind of noise never changes the ledger

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
