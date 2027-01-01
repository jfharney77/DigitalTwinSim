# Alienware Pro Wireless Gaming Keyboard: spends nine tenths of its battery on being looked at, and one tenth on what you type

- **Twin:** [`DellAlienwareProKeyboard/`](../DellAlienwareProKeyboard/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProKM555` runs for years on two small batteries and has no lights. `DellAlienwareProMouse` shows what a faster report costs. Here both things are in one keyboard, and the lights win.

## The idea

A keyboard has little to do. Now and then it sends a letter, and between two letters it could almost sleep. That needs so little current that this one runs for 798 hours on a charge by Dell's figures, over a month without a break. That holds with the lights off. With the lights that it has when it comes out of the box, it is 72 hours. Nothing else was changed, neither the radio nor the keys. So the glow under the keys takes nine tenths of what the battery gives. The sum is easy to do, because both figures belong to the same battery. Whoever wants to charge it once a month can have that at once. They only have to give up what they bought it for.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Up to 72 hours with the lights as delivered, over 2.4 GHz | read from Dell, summarised ([UK page](https://www.dell.com/en-uk/shop/aw-pro-wl-gaming-kbd/apd/545-BBFQ/pc-accessories), December 2026) |
| Up to 798 hours over 2.4 GHz with the lights off | read from the same page |
| Up to 1,800 hours over Bluetooth with the lights off | read from the same page. A table there says "2 months", which is less than 1,800 hours, or 75 days |
| The 72 hours are at half brightness | read in a review, summarised ([Reviewed](https://reviewed.com/gaming/content/alienware-pro-wireless-gaming-keyboard-review)) |
| At full brightness about 30 hours over 2.4 GHz. At half about 65 to 70 | read in a review, summarised ([TechPowerUp](https://techpowerup.com/review/alienware-pro-wireless-gaming-keyboard/6.html)) |
| Charging takes about 2 to 3 hours | read in the same review |
| 1,000 reports a second | read in the first review |
| £188.41 with tax, and in the basket | read from Dell's UK page |
| 40 hours of play in a week | illustrative |

**Added up:** in 40 hours the radio and the keys take 40 / 798 = 5.0% of the battery. With the lights 40 / 72 = 55.6% are gone. So the lights take 50.6%, about ten times as much, and 44.4% are left. 5.0 + 50.6 + 44.4 = 100. Of what is used, 91% went into light.

## The picture

- **From Dell's UK page:** [the keyboard](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-client-products/peripherals/keyboard/aw-pro-wireless-keyboard/media-galleries/dsom/keyboard-alienware-pro-bk-gallery-2.psd?fmt=png-alpha&wid=1200&hei=630).

The address comes from Dell's page; the picture was not looked at. Pair the lit keys with the wide pipe in the map. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The keyboard cut open from the side. At the bottom lies the battery, drawn as a tank with a scale from 0 to 100. **Two pipes leave it. A thin one goes to the radio and the keys, and one ten times as wide to a row of small lamps.** On each hangs a tap. **When the wide tap is closed, the level almost stops falling.** A dial for brightness sits beside it, and a switch for the kind of radio on the thin pipe. Above, two hands type. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `play`. **Ledger:** a full battery in percent: radio and keys, light, left. The total is 100 on every step.

| Step | What happens | Radio and keys / light / left |
|---|---|---|
| 1 | A week of 40 hours with the lights as delivered | 5.0 / 50.6 / 44.4 |
| 2 | The same week with the lights off | 5.0 / 0 / 95.0 |
| 3 | The same, over Bluetooth | 2.2 / 0 / 97.8 |
| 4 | Lights at full brightness. After 30 hours it is over | 3.8 / 96.2 / 0 |
| 5 | Half brightness, and the lights go out whenever the hands are away, half of the time | 5.0 / 25.3 / 69.7 |

Step 2 makes the claim: from 55.6% down to 5.0% by one switch. Step 4 is the cost of beauty. Step 5 is what most people could live with, since nobody looks at a keyboard when they aren't there.

## Components, builds and tour

- **Categories:** battery, lights, brightness, radio, Bluetooth, keys, switches, charging, cable, sleep.
- **Builds:** A player who charges every Sunday and wants the glow. A writer who works by day and turns it off.
- **Signature step:** `the-wide-pipe-is-the-light`
- **Question:** It runs for 72 hours with lights and 798 without. Where does most of the battery go when they are on? A: into the radio. B: into the keys. C: into the light. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Turning the lights off never changes what radio and keys take.
- More brightness never makes the battery last longer.
- Every share comes from two run times of the same battery, and no capacity is needed.

## Open questions

- How large is the battery? None of the pages read says, and the twin does without.
- Do the lights go out by themselves, and after how long? One review says so, and the time wasn't found.
- Does the radio really take the same with lights on? The sum assumes it.
