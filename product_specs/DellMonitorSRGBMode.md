# Dell monitor sRGB mode: gives up a quarter of its colours on purpose, so that the rest are right

- **Twin:** `DellMonitorSRGBMode` · **Family:** client · **Status:** proposed
- **Nearest twin:** `PhysicsDisplay` works out light and not colour. The spec for `DellMonitorHDRDesktop` is about a desktop that gets too dark. The spec for `DellUniformityCompensation` makes all places alike. This one is about a monitor that can do more than the picture asks for.

## The idea

A good monitor can show a red that an ordinary one can't. One would think that all pictures look better on it. They look wrong. Most pictures, pages and programs were made for the ordinary range of colours, which is called sRGB. When such a picture says "the strongest red there is", it means the strongest in that range. The monitor hears "the strongest red" and gives its own. All faces look sunburnt. Nobody lied. The same word means something else to each of them. So good monitors have a mode in which they hold back and pretend to be an ordinary one. Then everything is right, and what one has paid extra for lies idle. There is also a better way. A program can know what the monitor can do and translate each colour. But then the monitor mustn't hold back. If both are done at once, each corrects for the other, and the picture is pale. One of the two, and not both.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On the Dell S2721DGFA owners find that ordinary pictures in Windows have too much red, green and yellow. They put the panel at 130 to 135% of sRGB | written by users in Dell's forum, summarised ([thread](https://www.dell.com/community/Monitors/S2721DGFA-add-sRGB-emulation-mode/m-p/7749526)). The figures are theirs |
| Dell said that it had no plan to add an sRGB mode to that monitor by new firmware | read in the same thread, from Dell's team |
| The U2723QE has such a mode. One owner found everything too strong in the other modes, and too pale in this one in a program that translates colours | written by users, summarised ([Adobe's forum](https://community.adobe.com/questions-675/srgb-setting-on-u2723qe-gives-undersaturated-colors-while-other-settings-oversaturated-977631)) |
| The explanation given there: the monitor was set to sRGB, and the computer's profile still described the wide range. So the program took back what the monitor had already taken back | read in the same thread, from a user who knows the subject |
| That ordinary programs in Windows don't translate at all | written by users in both threads |
| A monitor with 130 parts of colour, of which sRGB is 100 | illustrative, after the owners' figure |

**Added up:** The monitor has 130 parts, and an ordinary picture wants 100. If nobody translates, it is stretched to 130, which is 30 too many. If both hold back, 100 is made smaller by the same share once more, and about 77 are left.

## The picture

No address of a picture was seen. Use a drawing of a paint box with a few extra pots. Do not copy anything.

## The map

On a table stands a paint box with 130 pots. **The first hundred have a plain frame round them, and the thirty outermost shine more strongly than anything that one is used to.** **A slip of paper arrives, and on it is written: the strongest red.** **The painter reaches for the outermost pot, and the face on the canvas is sunburnt.** At the side hangs a lid that covers the thirty. **If it is put on, the painter takes the strongest red within the frame, and the face is right.** Another slip arrives from a photographer who meant the outermost pot, and the lid lies on it. **On the other side of the table sits an interpreter with a list of the pots.** They change the slip before the painter reads it. If the lid is on and the interpreter doesn't know it, the face turns pale. Between the two hangs a sign: only one of you. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `whose-red`. **Ledger:** the 130 parts of colour that the monitor can show: used rightly, used although the picture didn't want them, unused. The total is 130 on every step.

| Step | What happens | Rightly / too much / unused | Parts missing from the picture |
|---|---|---|---|
| 1 | An ordinary picture, full range, nobody translates | 100 / 30 / 0 | 0 |
| 2 | The same in sRGB mode | 100 / 0 / 30 | 0 |
| 3 | A photograph made for the wide range, in sRGB mode | 100 / 0 / 30 | 30 |
| 4 | The same photograph, full range, in a program that translates | 130 / 0 / 0 | 0 |
| 5 | An ordinary picture in sRGB mode, and the program translates as well | 77 / 0 / 53 | 23 |

Step 2 makes the claim: thirty parts are given up, and nothing is missing from the picture. Step 3 is the cost, for the same lid also covers what somebody really meant. Step 5 is the trap for careful people. Everybody has done the right thing, and together they have done it twice.

## Components, builds and tour

- **Categories:** pot, frame, outermost pots, slip, painter, lid, interpreter, list.
- **Builds:** An ordinary office. A photographer's desk. A gaming monitor without the mode.
- **Signature step:** `the-lid-on-the-outermost-pots`
- **Question:** On a monitor with a wide range of colours, ordinary web pages look too strong in Windows. What helps? A: more brightness. B: the sRGB mode. C: a better cable. Answer: B.

## Tests that only this twin has

- The three figures add to 130 on every step.
- With the lid on, nothing is ever too much.
- An ordinary picture never needs more than the hundred.
- Lid and interpreter together always show less than either one alone.

## Open questions

- How large is the share really? The 30 parts come from owners of one gaming monitor. The build should take a model whose range Dell states in figures.
- In many monitors the brightness is fixed in this mode. For Dell's that wasn't read, and it would be a second cost.
- Windows 11 has begun to translate colours by itself on some PCs. If it does so on the chosen one, step 1 goes away and step 5 becomes the ordinary case.
