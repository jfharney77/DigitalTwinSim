# Dell ComfortView Plus: takes almost a third off one blue and leaves the page white, and is judged by the mix and not by the amount

- **Twin:** [`DellComfortViewPlus/`](../DellComfortViewPlus/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellUltraSharp52` mentions that its panel gives off less blue light. `PhysicsDisplay` deals with the light of a panel in watts. This one is about one colour in it, and about what a certificate really measures.

## The idea

Monitors are said to give off too much of a certain blue, and there are two things to do about it. The old one is a setting in the menu. It turns the blue down, all of it, and the page goes yellow like an old newspaper. People who work with colours turn it off in the first week, and many others do too. The new one is in the panel itself and can't be noticed. There, less of the light lies in the narrow band that is thought to be the trouble, and more of it beside that band, where it is still blue. The page stays white, and so nobody turns it off. That is the whole advantage, and it isn't a small one. But look at what is measured for the certificate. It is a ratio: how much of the blue lies in the band. A ratio doesn't change with brightness. A monitor that lights up the whole room passes the test as well as one that glows softly. So the oldest means of all isn't in the certificate, and it does more than the panel: turning it down.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The ratio is the light from 415 to 455 nanometres, set against all from 400 to 500 | read in Dell's P2225H guide at a manuals site, summarised ([page 10](https://www.manualslib.com/manual/3427866/Dell-P2225h.html?page=10)) |
| ComfortView Plus brings it from below 50% to below 35% | read in the same guide |
| Below 20% is category 1, from 20 to 35% category 2, and from 35 to 50% category 3 | read in the same guide |
| It is on from the start and doesn't spoil the colours | read in the same guide |
| The star ratings of TÜV Rheinland: three stars for a ratio under 50%, four for under 35%, five for a stricter limit together with a faster picture and a light sensor | read from Dell, summarised ([page on eye comfort](https://www.dell.com/en-us/lp/dell-eye-comfort-monitors)) |
| Dell says "60% more" is reduced than with other brands. The page doesn't say which, or how it was measured | read on the same page |
| That the blue is moved to longer waves, and not just weakened | from memory, and it follows from a white page with a lower ratio |
| The yellow setting takes away half of all blue | illustrative |

**Added up:** Of 100 parts of blue light, 50 lie in the band with an ordinary panel and 35 with this one. That is 15 less, or 30%. Half the brightness takes 35 down to 17.5, which is a cut of 50%.

## The picture

No address of a picture was seen. Use a drawing of a rainbow in which a narrow strip of blue is marked. Do not copy anything.

## The map

On the left stands a monitor with a white page. From it a beam goes through a prism and falls on a wall as a band of colours. **In the blue part a narrow frame marks 415 to 455 nanometres. The hill of light stands in the middle of the frame with an ordinary panel, and half beside it with the better one.** Below the wall a scale compares what is in the frame with all the blue. **A stamp sits beside the scale, and it looks only at the scale.** In the menu there are two sliders. **One is called yellow, and it lowers the hill and spoils the page. The other is called brightness. It lowers the hill, the page stays white, and the scale doesn't move.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `move-the-blue`. **Ledger:** 100 parts of blue light from an ordinary panel: in the band, beside it, not there any more. The total is 100 on every step.

| Step | What happens | In the band / beside it / gone | The page and the ratio |
|---|---|---|---|
| 1 | An ordinary panel | 50 / 50 / 0 | white, 50% |
| 2 | The same with the yellow setting | 25 / 25 / 50 | yellow, 50% |
| 3 | A panel with ComfortView Plus | 35 / 65 / 0 | white, 35% |
| 4 | A panel of category 1 | 20 / 80 / 0 | white, 20% |
| 5 | The panel of step 3 at half the brightness | 17.5 / 32.5 / 50 | white and darker, 35% |

Step 3 makes the claim: 15 parts have left the band, and nobody looking at the page can tell. Step 5 is the cost of trusting the stamp. It has less in the band than the best panel, and the ratio says that nothing has changed.

## Components, builds and tour

- **Categories:** band, ratio, category, stars, panel, yellow setting, brightness, light sensor.
- **Builds:** A monitor with three stars. One with four, like the P2225H. One with five, whose sensor turns the brightness down by itself.
- **Signature step:** `the-blue-steps-aside`
- **Question:** You turn the brightness of a certified monitor to its highest. What happens to its low blue light ratio? A: it gets worse. B: it stays the same. C: the certificate is lost. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Changing the brightness never changes the ratio.
- The yellow setting never leaves the page white.
- A panel of a better category never has more in the band at the same brightness.

## Open questions

- Does blue light from a monitor harm anybody's eyes? This is disputed, and the twin mustn't say yes. It can show what is measured and leave it at that. Look up what doctors' associations say before writing the text.
- The limits are upper limits. A real panel may lie well below 35%, and no measured curve of a Dell panel was read.
- The yellow setting in step 2 weakens the whole of the blue evenly. A real one may not, and then its ratio changes too.
