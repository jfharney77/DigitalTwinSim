# Dell laptop screen self-test: shows five plain colours without Windows, so that one knows whether the screen is ill or what is sent to it

- **Twin:** `DellScreenSelfTest` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellSupportAssistOSRecovery` repairs what lies on the drive. The spec for `DellTechDirect` sends the part that you say is broken. The spec for `DellPremiumPanelExchange` counts bright dots. This one comes before all three, and it only says on which side of a cable the fault is.

## The idea

There are stripes on the screen. Is the screen broken? One would think that this is the question, but there are two. The screen shows what it is told. If it is told stripes, it shows stripes, and is quite well. The culprit may be a driver, or the graphics, or Windows. From outside it looks exactly alike, and so many a good screen has been thrown away. Dell has built in a small trick. If the D key is held while the laptop is switched on, no picture comes from Windows, for Windows isn't there yet. The screen gets five plain colours, one after the other. If they are clean, the screen is well, and one looks further back. If the stripes are there too, then it is the screen. It takes less than a minute and needs no tool. It cuts the laptop in two halves and says in which one to look. It doesn't repair anything, and it says so itself.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Laptop off, charger in, hold D, press the power button, and hold D until colours come | read from Dell, summarised ([article 000134936](https://www.dell.com/support/kbdoc/en-us/000134936)) |
| The colours are black, white, red, green and blue, a few seconds each | read in the same article. On newer laptops the order begins with white, and it runs twice |
| On newer ones the light at the battery or power button also blinks, four times amber and then three to six times white, if a fault is found | read in the same article |
| If everything is clean, the screen's hardware seems to be fine, and one looks at drivers and Windows | read in the same article |
| It tests only the screen and repairs nothing | read in the same article |
| Cracks and marks of pressure aren't covered by the usual warranty | read in the same article |
| If the screen stays wholly black, Dell advises trying again and then calling | read in the same article |
| A second screen on a cable helps with those that stay black | from memory |
| 100 laptops with a bad picture. In 45 it is the screen, in 55 it isn't | illustrative |

**Added up:** If each of the 100 gets a new screen, 55 are changed for nothing. The test takes a minute, so 100 minutes for all. If one needless screen costs an hour of work, the test has paid for itself with the second laptop.

## The picture

No address of a picture was seen. Use a drawing of a letterbox with two doors. Do not copy anything.

## The map

A laptop is drawn open and cut through along the hinge. **Below is the kitchen, where Windows, driver and graphics cook the picture. Above is the table, where it is served. A thin cable joins them.** On the table is a plate with stripes. **When the visitor holds the D key, a small hatch closes at the hinge, and nothing comes from the kitchen any more. Five plates appear, each in one colour.** If the plates are clean, a lamp lights in the kitchen. If they have stripes, a lamp lights above the table. **If no plate comes at all, neither lamp lights, and that is an answer too.** Beside it stands a shelf with new screens, and a counter shows how many have been taken for nothing. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `five-colours`. **Ledger:** 100 laptops with a bad picture: the right half found, the wrong half taken, not yet known. The total is 100 on every step.

| Step | What happens | Right / wrong / not known | Screens changed for nothing |
|---|---|---|---|
| 1 | They arrive at the workshop | 0 / 0 / 100 | 0 |
| 2 | Without a test, every one gets a new screen | 45 / 55 / 0 | 55 |
| 3 | With the test: 40 show stripes, 50 are clean, 10 stay black | 90 / 0 / 10 | 0 |
| 4 | The ten are tried with a second screen on a cable | 97 / 0 / 3 | 0 |
| 5 | Five of the clean ones only have stripes when the lid is moved | 92 / 5 / 3 | 0 |

Steps 2 and 3 both begin at step 1. Step 3 makes the claim: a minute each, and 90 are sorted. Step 5 is the cost of a test that is so short. A cable that is chafed at the hinge behaves well while nobody touches the lid. All the shares are assumed.

## Components, builds and tour

- **Categories:** kitchen, cable, hatch, table, plate, lamp, blink code, shelf of screens.
- **Builds:** A broken screen. A broken driver. A laptop that stays black.
- **Signature step:** `the-plates-are-clean`
- **Question:** The self-test shows five clean colours, and in Windows there are stripes. What is not broken? A: the screen. B: the driver. C: Windows. Answer: A.

## Tests that only this twin has

- The three figures add to 100 on every step.
- During the test, nothing that Windows does changes the plates.
- The test never makes a laptop well.
- A laptop whose fault lies in the kitchen always shows clean plates.

## Open questions

- Where exactly does the test cut? The twin draws it at the hinge. Whether the colours are made in the screen itself or on the board just before the cable wasn't read, and it decides on which side the cable counts.
- There is said to be a second test with the M key for the board. The article doesn't mention it.
- On desktops and monitors it is done otherwise. That is left out.
