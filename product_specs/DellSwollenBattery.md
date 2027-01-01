# Dell swollen laptop battery: first shows itself as a touchpad that sticks up, and has to be run empty before anybody takes it out

- **Twin:** `DellSwollenBattery` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellXPS14` follows a pack through a day. The spec for `DellPowerManager` decides how full a pack is kept. `DellProRugged14` changes packs while it runs. None of them has a pack that grows thicker, and none asks in what order one does things when it has.

## The idea

The touchpad doesn't click properly any more, and the laptop rocks on the table. One thinks of a loose screw. But the touchpad is well. Under it lies the battery, flat pouches with thin walls, and with age and heat they can swell. There is no room for that in a laptop, so it lifts whatever lies above. Nothing on the screen need say so, and the laptop still runs, perhaps for hours. That makes it tempting to go on with it on the charger, or to open it and take the thing out at once. Both are the wrong way round. What makes such a pack dangerous is what is still in it. So Dell says: charger off, let it run until it no longer starts, and only then have it changed. One has to use a laptop that one shouldn't use any more, for one last time, to make it safe. The price is an afternoon, and a machine that is out of work until the new pack comes.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Packs of this kind can swell through age, charge cycles or high heat. Dell calls it inherent to the technology | read from Dell, summarised ([handling swollen batteries](https://www.dell.com/support/manuals/en-us/dell/swollenbattery)) |
| Signs are a bulge, gaps in the case, a keyboard or touchpad that feels raised, and a laptop that wobbles on a flat table | read from Dell, summarised ([article 000175212](https://www.dell.com/support/kbdoc/en-ca/000175212/dell-laptop-battery-frequently-asked-questions?lang=en)) |
| Stop using the laptop, take the charger off and let the pack run down until the power button no longer starts it | read on the page about handling |
| Don't press, bend, pierce or lever it. If it is stuck, don't try to free it | read on the same page |
| Don't use it again. Dell sends an approved box for returning it, or it goes to an approved recycling centre | read on the same page |
| Whether Dell pays depends on the warranty or contract. A battery usually has one year, some have three | read on the same page, and in article 000175212 |
| A laptop stops charging when it is full. Dell still advises running it on the battery now and then | read in article 000175212 |
| For more than four days in a cupboard, about 50% is right | read in the same article |
| A pack sold as 54 Wh, how much of it is lost in three years, and how thick it gets | illustrative |
| That a pack which seems empty still holds a little | from memory |

**Added up:** 54 Wh when new. After three years 14 are lost to age, so a full pack holds 40. If the laptop draws 8 W, it takes five hours to empty it.

## The picture

No address of a picture was seen. Use a drawing of a cushion under a floorboard. Do not copy anything.

## The map

A laptop is cut through from the side. **On top lies the touchpad like a board in a floor, and under it a flat cushion.** Below is the case, and between them is hardly the width of a hair. **When the cushion grows, it can't go down, and the board rises at one edge.** The visitor puts a marble on the table, and it shows that the laptop rocks. **In the cushion stands a level, like water in a glass, and it is still high.** A cord leads from the wall and fills it up again as long as it is plugged in. Beside it are three signs: cord, level, screwdriver. **They can only be taken in this order. Whoever reaches for the screwdriver first finds it chained to the wall until the level is down.** Next to the door stands a box with padding and an address on it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-board-lifts`. **Ledger:** the 54 Wh that the pack held when it was new: in it now, given out since the charger came off, lost to age. The total is 54 on every step.

| Step | What happens | In it / given out / lost | What one notices |
|---|---|---|---|
| 1 | New and full | 54 / 0 / 0 | nothing |
| 2 | Three years later, mostly warm and on the charger | 40 / 0 / 14 | the touchpad clicks badly |
| 3 | It goes on like that for two more months, because it still runs | 38 / 0 / 16 | the touchpad stands up, the laptop rocks |
| 4 | Charger off, and the laptop runs until it no longer starts | 1 / 37 / 16 | no light comes on |
| 5 | A technician changes the pack, and the old one goes into the box | 1 / 37 / 16 | the touchpad lies flat again |

Step 4 makes the claim. The cushion is just as thick as in step 3, and yet it is a different thing to deal with, since 37 of the 38 Wh have gone. It takes about five hours, and that is the cost, together with the days until the new pack is there. The pack doesn't get thinner by it, and the twin must not suggest that it does.

## Components, builds and tour

- **Categories:** cushion, board, level, cord, marble, screwdriver, box, technician.
- **Builds:** A laptop always on the desk and warm. One that lay full in a cupboard. One with a three-year battery.
- **Signature step:** `empty-it-before-you-open-it`
- **Question:** The touchpad stands up, and you suspect the battery. What do you do first? A: press it back down. B: take off the charger and let the battery run down. C: unscrew the case at once. Answer: B.

## Tests that only this twin has

- The three figures add to 54 on every step.
- The case can't be opened in the twin while the level is high.
- No step makes the pack thinner.
- With the charger on, "given out" is always 0.

## Open questions

- Does the laptop itself warn of it? Dell's pages speak only of what one sees and feels. If the BIOS reports the battery's health, does it notice swelling at all?
- The page tells people to stop using the laptop and also to let it run down. The twin should say it as Dell does: leave it on, but don't work on it. This wording should be checked with Dell.
- This is about safety. What the twin says must follow Dell's page step by step, and it should send people to Dell for the change instead of showing how to do it.
