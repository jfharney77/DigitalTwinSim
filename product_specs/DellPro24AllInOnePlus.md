# Dell Pro 24 All-in-One Plus (QB24250): lends its screen to another computer at the press of a button, so the screen need not retire with the computer behind it

- **Twin:** [`DellPro24AllInOnePlus/`](../DellPro24AllInOnePlus/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the Dell Pro 24 All-in-One (QC24250, DCI-162), which lives inside `PhysicsClient`, is about squeezing a burst of power into a thin shell. This one is about who may use the screen.

## The idea

The usual complaint about an all-in-one is that the screen is tied to the computer: a laptop cannot borrow it, and when the computer is too old the screen goes with it. The QB24250 has a picture input on its back and a button under the screen that switches between the two. During the day a laptop can take the screen over. Years later the machine can go on as a plain monitor. What it lends is the picture and no more: the input stops at 1,920 by 1,080, and the keyboard and mouse stay with the computer inside.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "HDMI-in 1.4 FHD/HDCP 1.4 port" on the back, for a device with an HDMI output | read from Dell, summarised ([back panel](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/back-panel?guid=guid-74b249f9-16e7-40fb-a4cf-330db006722e&lang=en-us)) |
| A button on the bottom edge: "Press to switch display input to and from the device connected to the HDMI-in port" | read from Dell, summarised ([bottom view](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/bottom?guid=guid-d377e1f1-1d6e-45b5-a40c-ef9521a9e303&lang=en-us)) |
| The panel is 1,920 x 1,080 and draws at most 15.18 W, or 17.26 W with touch | read from Dell, summarised ([display](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/display?guid=guid-73e1ca36-2dcd-41d4-b0bd-abbae75a1deb&lang=en-us)) |
| Built-in supply of 160 W or 240 W | read from Dell, summarised ([power ratings](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/power-ratings?guid=guid-2c403374-a387-4716-b099-c1ac5b566c0e&lang=en-us)) |
| On sale in the US from $2,247 | read from Dell, summarised ([shop page](https://www.dell.com/en-us/shop/desktop-computers/dell-pro-24-all-in-one-plus-desktop/spd/dell-pro-qb24250-aio), stored copy of 2026-12-21) |
| The keyboard, mouse, camera and touch do not follow the picture | inferred: HDMI-in is the only input, and no page read mentions a USB one. To check with Dell before building |
| The screen can show the input while the computer inside is off | to check with Dell before building. The second half of the idea rests on it |
| A ten-hour day and how it is shared | illustrative |

## The picture

- **Back panel:** the page above, [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-24-aio-plus-qb24250-owners-manual/images/GUID-92AA5C45-01AD-437B-BFDC-04ECCE2E638A-low.jpg), nine callouts, number 1 the input.
- **Major components:** [Dell's page](https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/major-components-of-your-dell-pro-24-all-in-one-plus-qb24250?guid=guid-bf162fae-73a3-4fd3-8e95-429e62fa143b&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-24-aio-plus-qb24250-owners-manual/images/GUID-F4A703AC-23CA-45BC-9749-55EAF01F6F69-low.jpg), an exploded view with 24 parts.
- **Bottom edge:** the bottom view page, [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-24-aio-plus-qb24250-owners-manual/images/GUID-A263706D-A75F-40A6-B4E2-6DBB1C577AFD-low.jpg), number 7 the button.

The addresses come from Dell's pages; the pictures were not looked at. Show them live from Dell (skill, step 8). Do not copy them.

## The map

From the glass inward: **display**, camera, speakers, **input button**, **input switch**, system board, processor and heat sink, fan, memory, SSD, power supply, back panel with **HDMI-in**, stand. Beside it, a laptop with one cable. The parts in bold carry the idea. Two lines reach the input switch, and only one is lit at a time.

## The trace

After its own start-up, a phase named `lend`. **Ledger:** hours the screen is used in a ten-hour day: by its own computer, by a guest, dark. The total is 10.

| Step | What happens | Own / guest / dark |
|---|---|---|
| 1 | A reception desk. The computer inside has the screen all morning | 5 / 0 / 5 |
| 2 | The same desk in the afternoon with no input: the visitor works on a small laptop screen beside a dark one | 5 / 0 / 5 |
| 3 | One cable and one press. The laptop has the screen | 5 / 4 / 1 |
| 4 | The visitor types on the all-in-one's keyboard and nothing happens on the laptop | 5 / 4 / 1 |
| 5 | Year eight. The computer inside is no longer supported, and the screen works on | 0 / 9 / 1 |

Step 3 makes the claim, against step 2, which is the same afternoon without the port. Step 4 is the price. Step 5 depends on the open question below. The page must also say what lending wastes: if the computer inside has to stay on to show another's picture, a panel of about 15 W is being served by a machine with a 160 W supply.

## Components, builds and tour

- **Categories:** processors, memory, storage, display, inputs and outputs, camera, graphics card, power supply, stand, service parts.
- **Builds:** A clinic desk where a visiting nurse plugs in a laptop every afternoon. A designer who wants a sharp second screen for a laptop, who should buy a monitor with USB-C, since this input stops at 1,920 x 1,080.
- **Signature step:** `one-press-and-it-is-yours`
- **Question:** A laptop is showing its picture on this all-in-one. Someone types on the all-in-one's own keyboard. Where do the letters go? A: to the laptop. B: to the computer inside. C: to both. Answer: B.

## Tests that only this twin has

- Own, guest and dark add to 10 on every step.
- Exactly one source has the screen at any moment. Own and guest never overlap.
- The guest's picture is never larger than 1,920 x 1,080.
- The keyboard's line never reaches the laptop, on any step.

## Open questions

- Does HDMI-in work with the computer inside switched off, asleep or without a working SSD? If not, step 5 goes, and the title becomes only its first half.
- What the machine draws while it shows another's picture.
- The QC24250 below it has the same port in its manual. The idea is told here because no twin tells it, and `PhysicsClient` models that machine's watts and not its inputs.
- Whether sound follows the picture through the input.
