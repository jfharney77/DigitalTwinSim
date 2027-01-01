# Dell Pro Education 11 (PE11260): changes a picked-apart keyboard with no more screws than it takes to open the case

- **Twin:** [`DellProEducation11/`](../DellProEducation11/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellChromebook14` is about charging a class's laptops on one socket. The proposed `DellPro14` counts screws too, and there the cheap part still sits behind the mainboard. Here it does not, so the two make a pair.

## The idea

On a school laptop the keyboard goes first: keys are picked off, juice goes in. In many thin laptops the keyboard is the last thing you reach, under the battery and the mainboard. In this one it is held by latches in the top. Nine screws open the case and stay in their holes. One cable is unplugged, the keyboard is prised out from above, and no other screw is touched. A mainboard takes 23. The price of the easy repair is that it is a whole keyboard every time: a single missing key is not a part you change.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy. The service manual is Dell's for the 2-in-1.

| Fact | How it is known |
|---|---|
| The keyboard: take off the base cover, unplug one cable, open the lid flat, prise it from its latches, lift it out. No screw is named | read from Dell, summarised ([removing the keyboard](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-keyboard?guid=guid-c080bbf6-f0ec-41c0-9987-fcef8b4051e6&lang=en-us)) |
| The full screw list, 43 in all. The base cover has nine and they are captive | read from Dell, summarised ([screw list](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/screw-list?guid=guid-48628ab5-5d26-4568-a4e4-f8b5a7a737ff&lang=en-us)) |
| The battery: five screws, four of them captive | read from Dell, summarised ([battery](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-battery?guid=guid-b223f805-8185-4cba-8072-bcca4fa1af38&lang=en-us)) |
| The mainboard: base cover and battery first, then nine more screws | read from Dell, summarised ([system board](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-system-board?guid=guid-fe028b4c-336c-4a0f-865a-ffc1790e8db7&lang=en-us)) |
| "Tamper and spill resistant" keyboard with captive keys, screwless and mounted from the top; drops of up to 48 inches; a battery the customer can replace | read from a sales sheet, summarised, on a shop's site ([sheet](https://media2store2.blob.core.windows.net/storage/item_spec/26/266400.pdf)) |
| $1,001 as listed; the basic warranty is by post for 12 months, and repair on site costs extra | read from Dell, summarised, stored copy of 2026-12-18 ([shop](https://www.dell.com/en-us/shop/laptop-computers/spd/dellproeducation11pe11260)) |
| Keyboards are the part pupils break most | from memory, a common claim in schools. To be sourced or left out |

## The picture

- **All parts, drawn apart:** [Dell's page](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/major-components-of-dell-pro-education-11-pe11260-2-in-1?guid=guid-27d9f07c-1aed-4e69-827f-80ba449cf856&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-edu-11-pe11260-2in1-service-manual/images/GUID-80D86750-38AC-4E98-8C6D-6D8D43546FD1-low.jpg), 15 callouts. The keyboard is 8, the mainboard 2, the battery 5, the base cover 1.
- **The keyboard coming out:** on the keyboard page above, [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-edu-11-pe11260-2in1-service-manual/images/GUID-A79AEAE1-89E6-4300-9527-D7F13CED0F29-low.jpg).

The addresses come from Dell's pages; the pictures were not looked at. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The laptop from the side, in layers, top to bottom: display, **keyboard, with its latches**, palm rest, battery and mainboard side by side, touchpad, base cover with nine screws. Beside it, **a tray that fills with the screws that have come loose**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `open`. **Ledger:** the 43 screws in the laptop: loosened, and untouched. The total is 43 on every step. Beside it: screws that have left their holes and can be lost.

| Step | What happens | Loosened / untouched | Out of their holes |
|---|---|---|---|
| 1 | The laptop is closed and a third of its keys are gone | 0 / 43 | 0 |
| 2 | The base cover comes off. Its nine screws stay in it | 9 / 34 | 0 |
| 3 | One cable is unplugged and the keyboard lifts out of the top | 9 / 34 | 0 |
| 4 | Another laptop will not start. Its battery has to come out | 14 / 29 | 1 |
| 5 | Its mainboard comes out | 23 / 20 | 10 |

Step 3 makes the claim: the keyboard is out and the count has not moved. Step 5 is the other end: the same case, and ten loose screws on the desk in a room full of children.

## Components, builds and tour

- **Categories:** keyboard, base cover, battery in two sizes, mainboard, ports and their brackets, display and hinges, cameras, warranty by post or on site, accident cover.
- **Builds:** A district with a repair club and a drawer of keyboards, which fixes them between lessons. A small school with nobody to hold a screwdriver, for which the easy repair is worth nothing and on-site cover is.
- **Signature step:** `out-through-the-top`
- **Question:** The case is open. How many more screws come out before the keyboard does? A: none. B: 5. C: 14. Answer: A.

## Tests that only this twin has

- Loosened and untouched add to 43 on every step, and 43 is the sum of Dell's list.
- The keyboard's step changes neither count.
- The mainboard cannot come out while the battery is in.
- Captive screws are never counted as out of their holes.

## Open questions

- Dell sells the laptop both as a clamshell and as a 2-in-1. The manual read here is for the 2-in-1. Check that the clamshell's list is the same.
- Whether Dell sells the keyboard alone to schools, and its price. Neither was found, and the first build rests on it.
- Which parts Dell counts as ones the customer may change. That page would not open.
- Whether the case can be opened without voiding anything. Not read.
