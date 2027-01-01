# A server SSD in a cupboard: remembers only as long as somebody switches it on now and then, so the safest place is the wrong one

- **Twin:** `DellSSDShelfStorage` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellMixedUseDrive` is about writing a drive to its end. The spec for `DellSSDHourCounter` has drives that tire after a number of hours in use. `DellKeepYourHardDrive` is about keeping a broken drive. This one is about a healthy drive that nobody uses at all.

## The idea

A company switches an old server off and puts it in the cellar. It is full of data, and the data may be needed for the tax office in two years. Nothing can happen to it there. There is no thief, no virus, no wear. But a flash drive keeps its bits as tiny charges, and a charge leaks. While the drive is running it knows this and quietly writes again what has grown faint. Without electricity it can't. So the drive sits in the dark and slowly forgets, and there is no light that says so. How long it holds depends on how much was written to it in its life, and on how warm the cellar is. A new one may hold for years. For one that has been written to its limit the makers' standard promises three months. The machine that works day and night keeps its memory. The one that rests loses it.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Servers with flash drives that were off for more than three months may show errors or faulty drives. Running drives refresh their cells in the background, and drives without power can't | read from Dell, summarised ([article 000198930](https://www.dell.com/support/kbdoc/en-us/000198930)) |
| The industry's standard asks that a drive at the end of its rated writing life holds its data for at least three months without power | read in the same article |
| A drive that has been written less holds longer. Heat in use and in storage makes it shorter. Without power it should be kept at no more than 40 °C | read in the same article |
| Dell recommends power "once every 2.5 months for a minimum duration of 3 weeks", and longer for larger drives | quoted from the same article |
| Or one reads everything once, which makes the drive refresh it. And servers that go into storage for more than three months should have their data saved elsewhere first | read in the same article |
| In the best case the data holds for more than ten years | read in Dell's questions and answers, summarised ([article 000137759](https://www.dell.com/support/kbdoc/en-us/000137759/solid-state-drive-ssd-faq)) |
| Twelve drives, four of them written to their limit, and two that lose something within a year | illustrative |

**Added up:** two and a half months are about 76 days, and three weeks are 21. So a round takes 97 days, and a drive in storage would have to run for more than a fifth of the time. In a year that is nearly four rounds.

## The picture

No address of a picture was seen. Use a drawing of a row of small water jars. Do not copy anything.

## The map

A cellar with a shelf, and on the shelf twelve jars of water, filled to a line. **Each jar has a hole as fine as a hair, and below each hangs a drop.** Eight have thick walls, and in four the glass has grown thin from much washing. Over the shelf is a pipe with twelve taps. **While the lamp in the cellar burns, a hand goes along the row and fills each jar up to the line again. When the lamp is out, the hand stands still.** On the wall are a calendar and a thermometer, and when the one climbs the drops fall faster. **No jar has a bell.** One sees that the water is below the line only when one goes down and puts the light on. In the corner lies a folder in a plastic sleeve, and that is the copy on something else. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-hand-stands-still`. **Ledger:** the 12 drives of the stored server: sure to hold their data, no longer sure, known to have lost some. The total is 12 on every step.

| Step | What happens | Sure / not sure / lost some | Months in the dark |
|---|---|---|---|
| 1 | The server is switched off and carried down, full and in good order | 12 / 0 / 0 | 0 |
| 2 | Three months later. For the four worn drives the promise has run out | 8 / 4 / 0 | 3 |
| 3 | A year has gone by, with a warm summer in it. Nobody has looked | 0 / 12 / 0 | 12 |
| 4 | Somebody needs a file and switches it on | 10 / 0 / 2 | 12 |
| 5 | The same year, with three weeks of power every two and a half months | 12 / 0 / 0 | never more than 2.5 |

Step 3 makes the claim: nothing has happened to these drives, and that is the trouble. Not one has failed a test, since none was made. It isn't a loss yet. It is a year in which nobody could say. Step 5 keeps everything and costs a good fifth of the year under power, for a machine that does nothing. It is care that one would give to a plant and not to a cupboard. The plainer way is at the start: copy the data to something that is made for lying still, and then let the jars run dry.

## Components, builds and tour

- **Categories:** jar, thin jar, drop, tap, hand, lamp, calendar, thermometer, folder.
- **Builds:** A year in the dark. Switched on in turn. New drives in a cool cellar. Copied elsewhere first.
- **Signature step:** `nothing-happened-to-them`
- **Question:** A server full of flash drives is switched off and stored for a year. What is the danger? A: none, since nothing is written. B: the charges that hold the data leak away, and nobody refreshes them. C: the fans rust. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- A drive under power never becomes unsure.
- More wear or more heat never makes a drive hold longer.
- No step shows a loss before somebody has switched the drive on.

## Open questions

- How likely is a loss really? Dell speaks of errors that may occur, and the three months are a promise for the worst case and not a date of death. Step 4 must not read as a rule.
- Does a year make a hardly used drive unsure? Dell's text says that it holds longer and gives no table. Step 3 counts all twelve as unsure because nobody knows.
- The same holds for the flash drive in a laptop in a drawer. Dell's article is about servers, and the page should say so.
- Spinning disks and tapes hold longer when lying still, from memory. A figure for them should be looked up if the page names them as the better place.
