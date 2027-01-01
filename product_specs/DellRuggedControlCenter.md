# Dell Rugged Control Center: makes a laptop vanish with one key, but only as far as someone ticked the list beforehand

- **Twin:** [`DellRuggedControlCenter/`](../DellRuggedControlCenter/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProRugged14` keeps the laptop running through a whole shift by changing its batteries. Here the same laptop runs just as well, and the task is that nobody notices.

## The idea

Some people work where a lit screen gives them away: police on watch, soldiers, rangers at night. For them Dell's rugged laptops have a mode called Stealth. One key, and the screen, the lamps, the speaker, the fan and the radios are off, while the computer goes on working. It is a fine trick, and it hides a small trap. The key does not make the laptop dark. It switches off what is ticked in a list, and the list was filled in at a desk, in daylight, perhaps by someone else. Whatever is not ticked goes on as before, and that is exactly what cannot be seen on a dark laptop: a radio makes no light. So the moment of the key press looks the same whether the list was complete or not.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Stealth Mode switches off chosen functions together. The laptop stays fully usable but gives off no light and no sound. Dell names covert operations as its purpose | read from Dell, summarised ([user's guide, Stealth Mode](https://www.dell.com/support/manuals/en-us/rugged-control-center/drcc_ug/stealth-mode?guid=guid-98e501fe-6b23-422a-b853-e54c2a2f0c16&lang=en-us)) |
| The list has nine entries: speaker, fans, lamps, screen brightness, mobile network, Wi-Fi, Bluetooth, GPS and WiGig. For the screen, a dim level can be set in place of off | read from Dell, summarised ([user's guide, settings](https://www.dell.com/support/manuals/en-us/rugged-control-center/drcc_ug/modify-stealth-mode-settings?guid=guid-3b51ea4c-7fe6-4a66-a2e4-169eca23251a&lang=en-us)) |
| A programmable button has to be assigned to it first. The same button ends it | read in the same guide |
| In version 4.5 the mode is off by default. A switch keeps the chosen functions off after a restart, and Dell recommends turning it on | read from Dell, summarised ([guide for version 4.5](https://www.dell.com/support/manuals/en-us/rugged-control-center/rugged-control-center_4.5_ug/stealth-mode-setting?guid=guid-3d2054bf-2a1b-4cd0-9791-182fb0b63637&lang=en-us)) |
| Without that switch, a restart brings everything back | inferred from this |
| Dell has an article for owners who think that such a laptop is dead. Its advice is to press the key | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000216889/rugged-computers-in-rugged-stealth-mode-can-appear-to-be-a-no-post-no-power-issue)) |
| The Pro Rugged 13 Extreme and the Pro Rugged 14 of 2026 come with the program | read in the press, summarised ([StorageReview](https://www.storagereview.com/news/dell-pro-rugged-13-extreme-pro-rugged-14-intel-core-ultra-series-3)) |
| Which entries were forgotten in the example | illustrative |

**Added up:** Nine entries, of which five are radios: mobile network, Wi-Fi, Bluetooth, GPS and WiGig. Four can be seen or heard: screen, lamps, speaker and fans. If seven are ticked and two radios forgotten, every one of the four is off, and eyes and ears find nothing wrong. GPS only listens and sends nothing, so it betrays nobody, but it is on the list.

## The picture

No address of a picture of the program was seen. For the laptop, use Dell's picture of the `DellProRugged14` twin, and for the list a drawing. Do not copy anything.

## The map

On the left lies a list with nine lines and a box in front of each. In the middle stands the laptop, open, and on it nine small marks: screen, lamps, speaker, fan, and five little masts. Below it is one large button. **From the button nine wires run to the list, and only where a box is ticked does the wire go on to the laptop.** To the right is the night, with an eye, an ear and a receiver. **The eye and the ear are content when the four are off. The receiver still has two thin lines to the laptop.** Beside the button is a small switch that says what a restart does. **Everything on the laptop is black, whether the list was complete or not.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `vanish`. **Ledger:** nine functions: silent, on although nobody wants it, on because it is wanted. The total is 9 on every step.

| Step | What happens | Silent / unwanted / wanted | What the eye sees |
|---|---|---|---|
| 1 | Work at the desk, with everything on | 0 / 0 / 9 | a laptop |
| 2 | Night. The button is pressed. Seven entries were ticked, Bluetooth and mobile network were not | 7 / 2 / 0 | nothing |
| 3 | The laptop restarts for an update, and the switch for that was off | 0 / 9 / 0 | a lit screen |
| 4 | At the desk all nine are ticked and the switch is turned on. The next night the button is pressed again | 9 / 0 / 0 | nothing |
| 5 | A colleague finds the laptop in the morning and takes it for broken | 9 / 0 / 0 | a dead laptop |

Step 2 and step 4 make the claim together: the eye sees the same, and only the ledger tells them apart. Step 5 is the cost of a mode that works. A laptop that gives no sign of life looks exactly like one that has none, and Dell found it necessary to write an article about it.

## Components, builds and tour

- **Categories:** button, list, screen, lamps, speaker, fan, radios, restart switch, start with Windows.
- **Builds:** A patrol car where the list is set once by the administrator and is the same on every laptop. A ranger's laptop with the screen dimmed in place of off. A repair desk that gets a "dead" laptop and tries the button first.
- **Signature step:** `the-list-not-the-key`
- **Question:** The button was pressed and the laptop is completely dark. Is it sure that all its radios are off? A: yes, dark means off. B: no, only those that were ticked in the list. C: only if the battery is full. Answer: B.

## Tests that only this twin has

- The three figures add to 9 on every step.
- The button changes only entries that are ticked.
- What the eye sees depends on the screen and the lamps alone, never on a radio.
- After a restart the silent functions stay silent only if the switch for it is on.

## Open questions

- What does the laptop do when the fan is off and it gets hot? Does it slow down, or does the fan start again after all? Neither guide was seen to say, and it would be the best sixth step.
- Which key is it? An older article names Fn and F7, a newer one F9, and the guide speaks of a button that the owner assigns. The twin should show a button without a name until the manual of the chosen laptop has been read.
- The nine entries are from the guide of an older version. Version 4.5 may have a different list, since WiGig has nearly disappeared.
