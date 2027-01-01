# Dell laptop lid sensor: takes another laptop's magnet for its own lid and turns off a screen that is wide open

- **Twin:** `DellLidMagnet` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellScreenSelfTest` finds out whether a dark screen is broken. The spec for `DellLaptopBlinkCodes` has a fault report itself with a light. The spec for `DellOpenCoverLimit` has a switch that notices a real lid. This one has a switch that notices a lid that isn't there.

## The idea

A laptop has to know when it is closed, so that the screen goes dark. There is no button for it. There is a small magnet in the frame of the screen and a small sensor under the place where the hands rest. When the magnet comes close, the lid is shut. That is cheap, it never wears out, and it doesn't ask whose magnet it is. Now somebody in the IT room has a table full of new laptops and little space, and puts an open one on top of a closed one. In the closed one's lid there is a magnet, and it lies just below the other's sensor. The open laptop thinks that it has been closed. Its screen goes dark in the middle of the work, and the person in front of it sees a broken laptop. They send it back. It happens with a watch on the wrist, with a pen that holds itself on by magnets, and with a phone. The laptop does exactly what it was built to do.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dell's laptops notice a closed lid with a magnet sensor, in newer ones along the top edge of the screen and the bottom of the palm rest | read from Dell, summarised ([article 000134019](https://www.dell.com/support/kbdoc/en-us/000134019)) |
| The screen and the key lights can go off, and sometimes the laptop goes to sleep | read in the same article |
| Phones, watches, pens, magnetic jewelry and other laptops, under it or near it, can cause it | read in the same article |
| In an older article Dell names a distance of about an inch, says that only the display goes off, and that "there is no way to disable this feature" | read from Dell, summarised ([article 000138978](https://www.dell.com/support/kbdoc/en-ca/000138978/wy%C5%9Bwietlacz-lcd-wy%C5%82%C4%85cza-si%C4%99-w-pobli%C5%BCu-innych-notebook%C3%B3w?lang=en)) |
| The same article advises about an inch of something in between when laptops are stacked | read in the same article |
| The pen PN7522W holds two magnets, and laid on the keyboard or the palm rest it turns the screen off. Dell says the laptop behaves as designed | read from Dell, summarised ([article 000209518](https://www.dell.com/support/kbdoc/en-us/000209518/dell-premier-rechargeable-active-pen-pn7522w-makes-the-latitude-or-precision-laptop-screen-turn-off?lang=en)) |
| Twelve laptops of the same model, six of them open on top of six closed ones, all exactly edge to edge | illustrative. Dell says that it comes and goes, so in truth fewer than six would go dark |

**Added up:** 12 laptops. Six lids are really shut. In the stack 12 laptops believe that theirs is, and 6 of them are wrong.

## The picture

No address of a picture was seen. Use a drawing of two laptops seen from the side, one on the other. Do not copy anything.

## The map

A cut through two laptops, one on top of the other. The lower one is shut, the upper one is open and somebody has their hands on it. **In the frame around the upper screen there is a small magnet, far up in the air.** **Under the upper palm rest there is a small sensor that waits for it.** **In the lid of the lower laptop there is a magnet too, and it lies exactly under that sensor.** Curved lines go up from it through thin metal. **The upper screen is black, and behind the glass a little figure is turning off the light, because the door has closed.** At the side there is a board an inch thick, and when it is pushed in between, the lines don't reach any more. On the table lie a watch, a phone and a pen, each with a few curved lines of its own. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `somebody-elses-lid`. **Ledger:** the 12 laptops: open and lit, open and dark, closed. The total is 12 on every step.

| Step | What happens | Open and lit / open and dark / closed | What is suspected |
|---|---|---|---|
| 1 | All twelve lie side by side, six open and six closed | 6 / 0 / 6 | nothing |
| 2 | To save space each open one goes on top of a closed one | 0 / 6 / 6 | six bad screens |
| 3 | Somebody lifts one to send it back, and it lights up | 1 / 5 / 6 | a loose cable |
| 4 | A board an inch thick is put between all of them | 6 / 0 / 6 | nothing |
| 5 | Somebody lays a pen with magnets on a palm rest | 5 / 1 / 6 | a bad screen again |

Step 2 makes the claim: nothing is broken, and every second laptop is dark. Step 3 explains why such a laptop comes back from the repair shop without a finding. On the way there it was lifted off the stack. The cost of the design is small and hard to guess. A button could break, and the magnet can't, but a button can't be pressed by a neighbour.

## Components, builds and tour

- **Categories:** magnet in the lid, sensor, palm rest, screen, stack, board, pen, watch.
- **Builds:** Side by side. Stacked edge to edge. Stacked with a board. Alone with a pen.
- **Signature step:** `dark-with-the-lid-wide-open`
- **Question:** An open laptop goes dark whenever it stands on another one, and works on the table. What is broken? A: the screen cable. B: the battery. C: nothing, the magnet in the lower lid works on the upper sensor. Answer: C.

## Tests that only this twin has

- The three figures add to 12 on every step.
- A laptop goes dark when a magnet is near its sensor, and the model never asks whose magnet it is.
- With an inch between two laptops, none of them goes dark.
- A closed laptop is never counted as wrong.

## Open questions

- Where exactly are the magnet and the sensor in the laptops sold today? It decides whether two of the same model meet or miss each other.
- Dell's two articles differ: in one the laptop may go to sleep, in the other only the display goes off. The setting for closing the lid in Windows probably decides, and it wasn't read.
- An article says the sensor can't be turned off. Is that still so? The article is older.
- Does it harm anything? Nothing was read that says so.
