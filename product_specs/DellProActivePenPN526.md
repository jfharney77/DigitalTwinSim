# Dell Pro Active Pen (PN526): speaks five languages because every screen listens for only one

- **Twin:** [`DellProActivePenPN526/`](../DellProActivePenPN526/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProRugged12Tablet` has a screen that takes a pen, and is about heat. `DellAlienwareProMouse` trades battery for speed. No twin says how a pen and a screen find each other.

## The idea

A pencil writes on any paper. A pen for a laptop writes on nothing until the screen knows it. The tip sends out a weak signal, and the glass has to be made to look for exactly that one. There are several, from different companies, and a laptop is built for one. Give it a pen that sends another, and nothing happens at all. No faint line, no message. The pen looks broken. So a company that bought its laptops over some years has a drawer of pens, and each works with some of them. This pen sends five kinds of signal and empties the drawer. What it costs is in the small print. On one of the five kinds the battery lasts eight months, and not twelve.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It speaks AES 1.0, AES 2.0, WGP, USI 2.0 and MPP 2.0. $39.99 | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/p/APD/750-BBWX/), stored copy of 2026-12-15) |
| One AAAA battery, up to 12 months, and up to 8 with MPP | read from the same page |
| 4,096 steps of pressure, two buttons, Windows 10 and 11 and ChromeOS | read from the same page |
| "Using the wrong protocol means the pen will not be detected at all" | read from Dell, summarised ([pen guide](https://www.dell.com/support/kbdoc/en-in/000126601/dell-active-pen-identification-control-panel-installation-and-troubleshooting)) |
| An older Dell pen, the PN579X, comes set to AES, does not write on Inspirons, which use MPP, and is changed over by holding both buttons for two seconds | read from Dell, summarised ([KB 000134974](https://www.dell.com/support/kbdoc/en-in/000134974/dell-active-pen-pn579x-not-working-with-supported-inspiron-systems?lang=en)) |
| Pens with a battery make signals that the touch layer picks up, and send pressure and buttons along with them | read in an encyclopedia, summarised ([Wikipedia](https://en.wikipedia.org/wiki/Active_pen)) |
| How the PN526 changes from one kind to another | not found. The trace says only that it matches the screen |
| 30 laptops: 12 with AES, 12 with MPP, 6 Chromebooks with USI | illustrative |

**Added up:** 12 + 12 + 6 = 30. Eight months are two thirds of twelve, so on MPP the pen uses half as much again.

## The picture

- **The pen:** [Dell's page](https://www.dell.com/en-us/shop/p/APD/750-BBWX/), [the gallery picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-client-products/peripherals/stylus/dell-pro-pen-pn526/media-gallery/stylus-pn526-black-gallery-1.psd?fmt=png-alpha&wid=1200&hei=630), named as the first of the gallery.

The address comes from Dell's page; the picture was not looked at. Pair the tip, the two buttons, the barrel and the cap over the battery. The electrodes in the tip are not visible and are listed so. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The pen cut open along its length: the tip and the part that feels pressure, **the small board that makes the signal**, the two buttons, the battery. Below it the glass in layers. Between the two **the signal, drawn as a pattern in one of five colours**, and under the glass **a slot that has one colour**. On the right the 30 laptops as small tiles. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `match`. **Ledger:** laptops on which the pen in hand writes, and those that do not notice it. The total is 30 on every step.

| Step | What happens | Writes / not noticed |
|---|---|---|
| 1 | Everybody gets a pen that knows AES | 12 / 18 |
| 2 | An older pen that knows two kinds, taken out of its box. It is set to AES, and nobody has read about the buttons | 12 / 18 |
| 3 | Both buttons are held for two seconds on each of the MPP machines | 24 / 6 |
| 4 | The PN526 for all | 30 / 0 |
| 5 | Nine months later. The pens on the MPP machines are empty, and again there is no message | 18 / 12 |

Step 4 makes the claim. Step 2 shows why it is worth money: the pen was right, the laptop was right, and the help desk was called eighteen times. Step 5 is the cost, and a drawer of small batteries is the answer.

## Components, builds and tour

- **Categories:** the five kinds of signal, tip and pressure, tilt, buttons, battery, the glass and its layers, the hand that rests on it, which laptops take a pen at all.
- **Builds:** A school with Chromebooks and Windows machines in one room, where pens go from hand to hand. A design office where all laptops are the same model, and a pen for that one kind does as well.
- **Signature step:** `one-pen-every-screen`
- **Question:** A new pen does nothing on a new laptop with a pen screen. What is the likeliest reason? A: the glass is broken. B: they speak different kinds. C: the pressure is too low. Answer: B.

## Tests that only this twin has

- Laptops add to 30 on every step.
- A pen writes when its list holds the screen's kind and it is set to it, and in no other case.
- A laptop has one kind and never changes it.
- Battery life depends on the kind that is used, from Dell's two figures.

## Open questions

- How the pen finds the right kind: by itself or with a button. If with a button, step 4 is less smooth than drawn, and the user's guide decides that.
- Which of Dell's laptops use which kind today. A table is needed, and the split into 12, 12 and 6 is invented.
- Whether WGP and AES 2.0 are two names in practice. The page read lists both.
- Screens without pen support notice no pen at all, and the page should say so early.
