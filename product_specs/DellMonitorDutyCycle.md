# Dell monitor duty cycle: counts the hours of light and not the years, so a lobby screen that is never off is used up in half the time

- **Twin:** `DellMonitorDutyCycle` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellAlienwareOLED39` wears each point by its own light. `DellComfortViewPlus` is about the colour of the light. The spec for `DellDynamicBacklightControl` turns the whole lamp down in dark scenes. This one is about a lamp that is the same for all points, and about who was there when it shone.

## The idea

An office monitor is sold with three years of warranty, and so one thinks in years. The light behind the picture doesn't know any years. It has a stock of hours, about thirty thousand as a rule, and after that it is clearly darker than it was. Dell has worked out the use that it is meant for: twelve hours a day, every day. That makes nearly seven years. At a desk nobody gets there. But then somebody takes the same monitor for the lobby, with the company's name and the weather on it, and it is never switched off. At night it shines on an empty floor. It uses twenty-four hours a day, and after three years and five months the stock is gone. More than half of it went to nobody at all. And Dell says that a screen which has become dark in this way may not be covered by the warranty. A timer that turns it off at night would have doubled its life, and the only one to miss it would have been the cleaner.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The light of an LCD monitor typically lasts "30k (30,000) hours (differs by model)" | quoted from Dell ([article 000129648](https://www.dell.com/support/kbdoc/en-us/000129648/guidelines-for-dell-monitor-usage-to-prevent-image-retention-and-preserve-panel-life)) |
| "The LCD panel duty cycle is designed for 12 hours a day, 7 days a week." | quoted from the same article |
| More than that can make the light fade too early, and this may not be covered by the warranty | read in the same article, summarised |
| A screen saver is meant to prevent pictures that stay behind, and the power-saving mode to lengthen the life of the whole monitor | read in the same article |
| The article covers the C, D, E, P, S and SE series, the UltraSharp monitors and the gaming monitors | read in the same article |
| That the end of this life means half the brightness and not darkness | from memory. It is the usual way of counting, and Dell's article doesn't say |
| That a darker setting lengthens the life, and that an office monitor usually has three years of warranty | from memory |
| A lobby with people in it for 10 hours a day | illustrative |

**Added up:** 30,000 hours at 12 a day are 2,500 days, nearly 6.9 years. At 24 a day they are 1,250 days, a little over 3.4 years. In 1,250 days the lobby has people in it for 12,500 hours. The other 17,500 shone for nobody.

## The picture

No address of a picture was seen. Use a drawing of a lobby by day and by night. Do not copy anything.

## The map

A lobby that is divided down the middle, on the left by day and on the right by night. **On the wall, across both halves, hangs the same screen with the same bright picture.** On the left people walk past, and two of them look up. On the right there is an empty floor and a plant. **Under the screen stands a tall glass with sand in it, and the sand runs at the same speed on both sides.** On the glass are marks, one for every five thousand hours. **Two small heaps lie below, one yellow and one grey, and the grey one is the larger.** Beside the door is a light switch with a clock in it, and its plug lies next to the socket. In a frame on the wall hangs a sheet with the number three and the word years, and nobody has held it up against the glass. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `sand-and-not-years`. **Ledger:** the 30,000 hours of light: shone while somebody was there, shone for nobody, left. The total is 30,000 on every step.

| Step | What happens | For somebody / for nobody / left | Hours on a day |
|---|---|---|---|
| 1 | The screen is hung up and switched on | 0 / 0 / 30,000 | 24 |
| 2 | A year later it looks as it did on the first day | 3,650 / 5,110 / 21,240 | 24 |
| 3 | On day 1,250 the stock is used up | 12,500 / 17,500 / 0 | 24 |
| 4 | The next one hangs there, with a timer, and it is its day 1,250 | 12,500 / 2,500 / 15,000 | 12 |
| 5 | On day 2,500 its stock is used up as well | 25,000 / 5,000 / 0 | 12 |

Step 3 makes the claim: both screens were seen by the same number of people in the same time, and one of them is finished. The timer costs a few dollars and one hour of somebody's time. It has a price in the evening, when a guest comes late and stands before a black screen. Whoever really needs a picture all night should buy a screen that is made for it. Those cost more, and now one can see what for.

## Components, builds and tour

- **Categories:** screen, sand glass, yellow heap, grey heap, timer, frame with the warranty, late guest.
- **Builds:** Eight hours on working days. Twelve hours a day. All day and all night. All night, but at half the brightness.
- **Signature step:** `more-than-half-for-an-empty-floor`
- **Question:** A monitor in a lobby has become dark after three and a half years. The same model at a desk is still bright. Why? A: the lobby is colder. B: it was never off, and the light has used up its hours. C: the one at the desk is a newer one. Answer: B.

## Tests that only this twin has

- The three figures add to 30,000 on every step.
- An hour is counted whether anybody looks or not.
- With the screen off no hour is counted, however many days go by.
- Twice the hours a day give half the days.

## Open questions

- How dark is the screen after 30,000 hours? Dell's article gives no figure, and the drawing of the faded screen depends on it.
- Which of Dell's large screens for meeting rooms are made for more hours? The page that would have said it could not be read.
- Does the article's figure hold for the newest panels with many small lamps? It says that it differs by model.
- Is the warranty refused in practice? The word is "may", and nothing more was found.
