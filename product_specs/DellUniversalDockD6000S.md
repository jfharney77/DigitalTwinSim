# Dell Universal Dock D6000S: gives any laptop three screens through a plain USB socket, by having the processor paint them

- **Twin:** [`DellUniversalDockD6000S/`](../DellUniversalDockD6000S/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThunderboltDock` passes on the picture that the graphics chip has made, and the handshake decides how much power comes back. Here no picture arrives from the graphics chip at all. The dock gets parcels of data, like a disk.

## The idea

A dock for screens usually needs a laptop with the right socket, one that lets the graphics chip out. This one takes any USB socket, even the old wide one. A driver on the laptop pretends to be a graphics card. It looks at each new picture, finds what has changed since the last one, squeezes that and sends it as ordinary data. A chip in the dock keeps the whole picture and puts the pieces in. For office work this is close to a free gift, because on a page of text hardly anything changes. When everything moves, it is no longer free. All points have to be squeezed at once, and the processor does it beside its own work. And where no driver runs, there is no picture.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Up to three screens over USB-C and two over USB-A. Two with 4K at 60 Hz and a third at 30 | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-universal-dock-d6000s-spec-sheet.pdf)) |
| It uses DisplayLink compression and needs a driver. It gives the laptop up to 65 W, and only over USB-C | read in the same sheet |
| For the model before it: the squeezing uses the processor, the way to the dock is limited to 5 Gb/s, and there is no picture before the operating system runs | read from Dell, summarised ([KB 000132058](https://www.dell.com/support/kbdoc/en-bo/000132058/how-to-use-and-troubleshoot-dell-universal-dock-d6000)) |
| The dock keeps the picture, and only what has changed is sent. Newer chips let the graphics chip help with the squeezing. Protected films may stay dark | read at a maker of such docks, summarised ([Plugable](https://plugable.com/blogs/news/what-is-displaylink-technology)) |
| The UD22 came after it and can do both, with the driver and without | read from Dell, summarised ([UD22 guide](https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-universal-dock-ud22-product-guide.pdf)) |
| How much changes while typing, or in a film | illustrative |

**Added up:** 3,840 x 2,160 x 60 = 497.7 million points a second for one screen. With 24 bits each that is 11.9 Gb/s, more than twice what the USB way can carry. A film in a quarter of the screen with 24 pictures a second changes 49.8 million.

## The picture

The spec sheet describes front and back, and no address of a picture was seen. Pair the two sockets for DisplayPort, the one for HDMI, the network and the cable with its two plugs. Show it live from Dell (skill, step 8). Do not copy it.

## The map

On the left a laptop, with the processor drawn as **a painter who looks from the last picture to the new one**. Along the USB cable go **small parcels, each with a patch of the picture**. In the dock **a full copy of the picture, into which the patches are set**, and from there thick lines to the screens. The graphics chip in the laptop has no line to the outside. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `patches`. **Ledger:** the 497.7 million points of one 4K screen in one second: sent, not sent. The total is 497.7 on every step.

| Step | What happens | Sent / not sent | Before squeezing, Gb/s |
|---|---|---|---|
| 1 | A finished page. Nothing moves | 0 / 497.7 | 0 |
| 2 | Somebody types | 0.5 / 497.2 | 0.01 |
| 3 | A film runs in a quarter of the screen | 49.8 / 447.9 | 1.2 |
| 4 | A long page is scrolled, and every point is new | 497.7 / 0 | 11.9 |
| 5 | The laptop starts again and shows its settings before Windows. No driver, no parcels, and the screen is black | 0 / 497.7 | 0 |

Step 2 makes the claim. Step 4 is the cost in work, since 11.9 has to go through 5, and step 5 is the cost in trust.

## Components, builds and tour

- **Categories:** plug and adapter, driver, squeezing, the copy in the dock, sockets for screens, power for the laptop, network, sound, operating systems, protected films, starting up.
- **Builds:** Hot desks in an office where people bring laptops of six makers. A film editor or a player, who should take a dock that lets the graphics chip through.
- **Signature step:** `only-what-moved`
- **Question:** With which work does this dock use the most of your processor? A: reading a still page. B: typing. C: scrolling fast through a long page. Answer: C.

## Tests that only this twin has

- Points add to 497.7 million on every step.
- With a still picture nothing is sent, however many screens there are.
- What goes over the cable after squeezing never passes 5 Gb/s.
- Without the driver no screen shows anything.

## Open questions

- How strongly the driver squeezes. No figure was found, so the trace shows what comes before it.
- Whether the chip in this dock lets the graphics chip help. Dell's article on the older model speaks of the processor alone.
- Whether Dell still sells it beside the UD22 and the newer docks. It was found in one shop.
