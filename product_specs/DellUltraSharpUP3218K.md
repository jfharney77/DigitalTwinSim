# UltraSharp 32 8K Monitor UP3218K: gets its picture in two halves by two cables, and now and then wakes up with only one of them

- **Twin:** `DellUltraSharpUP3218K` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellUltraSharp49` divides one cable between picture and data, and `DellUltraSharp326K` asks how small a dot the eye can see. Here the cable isn't divided. The picture is.

## The idea

This screen shows 33 million dots, as many as sixteen office screens together. Sixty times a second that is more than one DisplayPort cable of its time could carry. So Dell put two sockets on the back. One cable brings the left half and the other the right, and the computer sees two tall screens that stand side by side without a gap. Usually nobody notices. But two halves are also two connections, and each has to wake up by itself after a break. An owner describes mornings on which only the left half came on, and the right one stayed black until the screen had been switched off and on. It can also be used with a single cable. Then the picture is whole and shows only thirty times a second, and the mouse pointer drags.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 31.5 inches, 7680 by 4320 dots, 280 to the inch | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-id/products/electronics-and-accessories/technical-support/Dell_UltraSharp_32_8K_Monitor_UP3218K_spec_sheet.pdf)) |
| Two DisplayPort 1.4 cables are needed for 60 pictures a second. With one it is 30 | read on the same sheet |
| 10 bits for each colour. 87 watts in normal use | read on the same sheet |
| Each cable carries 3840 by 4320, and the owner's computer sets the right half beside the left | read in an owner's report, summarised ([Michael Stapelberg](https://michael.stapelberg.ch/posts/2017-12-11-dell-up3218k/), 2017) |
| With one cable the pointer visibly lags | read in the same report |
| Now and then only the left half came on after standby. Switching the screen off and on helped | read in the same report. One owner with Linux and one graphics card, so it says nothing about how often it happens |
| Two DisplayPort cables come in the box. 2,069.99 dollars, "temporarily out of stock" | seen in [Dell's shop](https://www.dell.com/en-us/shop/dell-ultrasharp-32-8k-monitor-up3218k/apd/210-alez), in a copy from 2026-12-17 |
| On sale since 2017 | from headlines of that year |
| A DisplayPort 1.4 cable carries 25.92 gigabits a second of picture | from memory of the standard |

**Added up:** 7680 times 4320 are 33,177,600 dots, and half of that is 16,588,800. At 24 bits a dot and 60 pictures the whole needs 47.8 gigabits a second without the pauses between the lines, and each half 23.9, which one cable can carry. The whole at 30 pictures needs 23.9 too. At 30 bits a dot and 60 pictures, half the picture would need 29.9, and that is too much without compression.

## The picture

Dell's shop shows the screen at `https://i.dell.com/is/image/DellContent//content/dam/images/products/electronics-and-accessories/dell/monitors/ultrasharp/up3218k/up3218k-lfp-00000f90-gy1.psd?fmt=png-alpha&pscan=auto&scl=1&hei=804&wid=1045&qlt=100,1&resMode=sharp2&size=1045,804&chrss=full`. The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the back. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The screen from behind and from the front, one above the other. **At the back are two sockets, one drawn in blue and one in orange, with a cable each to the computer.** In front the picture is a mountain with a path across the whole width. **The left half has a thin blue frame and the right an orange one, and they meet in the middle of the path.** **Beside each cable is a gauge from 0 to 25.92, with the needle at 23.9.** Under the screen lies the mouse, and a second gauge shows pictures a second. A small moon stands for standby. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `picture`. **Ledger:** the screen's 33.2 million dots: from the first cable, from the second, dark. The total is 33.2 on every step.

| Step | What happens | First / second / dark | Pictures a second |
|---|---|---|---|
| 1 | Someone plugs in only one cable. The picture is whole, and the pointer drags | 33.2 / 0 / 0 | 30 |
| 2 | The second cable is plugged in, and each takes one half | 16.6 / 16.6 / 0 | 60 |
| 3 | A window is pushed over the middle. Half of it comes by each cable | 16.6 / 16.6 / 0 | 60 |
| 4 | After the lunch break only one connection wakes up | 16.6 / 0 / 16.6 | 60 |
| 5 | The screen is switched off and on, and both are there again | 16.6 / 16.6 / 0 | 60 |

Step 2 makes the claim: what no single cable can do, two do, if each keeps to its own half. Step 4 is the cost. A screen with one cable is on or off, and this one has a third state.

## Components, builds and tour

- **Categories:** panel, DisplayPort sockets, cables, graphics card, halves, mouse, standby, USB hub, stand, power supply.
- **Builds:** Two cables on a graphics card with two free sockets. One cable on a laptop, with thirty pictures a second. A photographer who looks at still pictures and would not notice the difference.
- **Signature step:** `each-cable-its-half`
- **Question:** The right half of the screen is black, and the left is fine. What is the most likely reason? A: the panel is broken. B: the second connection did not wake up. C: the picture is too large. Answer: B.

## Tests that only this twin has

- The three figures add to 33.2 on every step.
- No cable ever carries more than 25.92 gigabits a second.
- With one cable, the whole picture never shows more than 30 times a second.
- A dark half is always a whole half, never a corner.

## Open questions

- Is it still being made? The shop says that it is out of stock for a time, and the model is from 2017.
- How does the screen show 10 bits a colour at 60 pictures? By the sum above it doesn't fit without compression, and nothing was read about that.
- Would a newer cable standard do it with one? Probably, but the sockets on this screen stay what they are. So the twin shows a time that is passing.
