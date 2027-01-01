# Dell Pro 24 Plus Touch Monitor (P2424HT): takes the picture in by one cable and sends your finger out by another, which may end at a different computer

- **Twin:** [`DellMonitorP2424HT/`](../DellMonitorP2424HT/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProP27Conferencing` moves camera and sound to another computer when its hub is switched. The spec for `DellMonitorP8624QT` asks how large a letter must be. Here one question is asked twenty times: which computer felt that?

## The idea

A touch monitor looks like one thing. You see a button and you press it. Behind the glass there are two things that know nothing of each other. The picture comes in from a computer. The place where your finger lies goes out to a computer, by a different road, like the clicks of a mouse. With one USB-C cable both roads run in the same cable, and nobody has to know. With HDMI they don't. That cable only brings the picture, and the finger goes nowhere until a second cable is plugged in. And the second cable has an end of its own. If it leads to the laptop that is only there to be charged, while the screen shows the desktop PC, then you press a button on one computer and the other one feels it.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "The touch input only works if a data cable is connected from the monitor's upstream USB-C port to the computer" | read in the user's guide, summarised ([copy at a distributor](https://inquirecontent2.ingrammicro.com/User-Manual/1077935271.pdf)) |
| Three ways that work: one USB-C cable, or HDMI plus a USB cable, or DisplayPort plus a USB cable | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-ie/000225948/touch-function-does-not-work-on-dell-p2424ht?lang=en)) |
| There is one port for the way out to a computer, the USB-C one. It also charges with up to 90 W | read in the same guide |
| When HDMI is showing and a laptop is plugged in by USB-C, the monitor asks. One answer is to charge only, and the picture stays | read in the same guide |
| Ten fingers with Windows and macOS, three with Linux. iPadOS, iOS and Android are not supported. macOS needs an extra driver for several fingers | read in the same guide |
| 1920 x 1080 at 60 Hz | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000217453/dell-p2424ht-monitor-usage-and-troubleshooting-guide)) |
| $449.99 and "currently unavailable" in the US. In Australia it can be put in the basket for AU$534.60 | read from Dell, summarised ([US page](https://www.dell.com/en-us/shop/p/APD/210-BHSF/), [Australian page](https://www.dell.com/en-au/shop/dell-pro-24-plus-touch-usb-c-hub-monitor-p2424ht/apd/210-bjjp/monitors-monitor-accessories)) |
| With HDMI showing and a laptop on the USB-C port, touch goes to the laptop | inferred from the one way out. To check with Dell before building |

**Added up:** three sockets for a picture in, one for a finger out. With two computers and two cables there are four pairs of picture and finger. In two of them picture and finger belong together, and in the other two they don't.

## The picture

- **Front, from Dell's US page:** [the monitor](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-client-products/peripherals/monitors/p-series/p2424ht/media-gallery/monitor-p2424ht-black-gallery-1.psd?fmt=jpg&wid=1200&hei=630).

The address comes from Dell's page; the picture was not looked at. Pair the glass with the finger in the map. The sockets are underneath and need a drawing. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The monitor in the middle with its glass peeled off in two sheets. **The rear sheet makes the picture, and a line runs into it. The front sheet feels, and a line runs out of it.** On the left a desktop PC, on the right a laptop. The two lines are drawn in different colours from start to finish. **Where they end at the same computer, a ring lights up round it.** Under the monitor the row of sockets, three with an arrow in and only one with an arrow out. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `touch`. **Ledger:** twenty taps on the glass: felt by the computer you see, felt by the other one, felt by nobody. The total is 20 on every step.

| Step | What happens | The one you see / the other / nobody |
|---|---|---|
| 1 | The desktop PC on HDMI alone. The picture is perfect | 0 / 0 / 20 |
| 2 | A USB cable from the same PC is added | 20 / 0 / 0 |
| 3 | A laptop instead, on one USB-C cable, which charges it as well | 20 / 0 / 0 |
| 4 | The PC shows by HDMI, and the laptop is on the USB-C port to charge | 0 / 20 / 0 |
| 5 | An Android tablet on the USB-C cable, if it can send a picture | 0 / 0 / 20 |

Step 2 makes the claim: the same picture as before, and now it feels. Step 4 is the cost of having one way out. The laptop is getting its power and also twenty taps that nobody meant for it.

## Components, builds and tour

- **Categories:** glass that feels, panel, three ways in, one way out, charging, network socket, hub, stand, question on the screen.
- **Builds:** A reception desk with one PC and two cables. A shared desk where people come with laptops and a PC stays behind on HDMI.
- **Signature step:** `one-way-out`
- **Question:** The monitor shows the PC and the laptop is charging from it. You tap the glass. Who feels it? A: the PC. B: the laptop. C: both. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- A tap is felt by one computer at most.
- Changing the picture's source alone never changes who feels.
- HDMI and DisplayPort never carry a tap.

## Open questions

- Step 4 is worked out and wasn't read. Somebody has to try it with two computers.
- What does the laptop do with a tap? It may put it on its own screen, at the same place in proportion.
- Is the monitor going out of the range? It is unavailable in the US and on sale in Australia, and no successor was found.
