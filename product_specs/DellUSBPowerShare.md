# Dell USB PowerShare: feeds your phone from a sleeping laptop, and stops at a line so that something is left for itself

- **Twin:** [`DellUSBPowerShare/`](../DellUSBPowerShare/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** The spec for `DellMonitorOffCharging` has a dark screen that goes on feeding a laptop, from the wall. The spec for `DellPortableMonitorP1425` lives on the laptop's battery. `PhysicsClient` counts where a battery's hours go. Here one battery gives itself to another, and has to know when to stop.

## The idea

On the train the phone is empty, and in the bag there is a laptop with a battery more than three times as large. One of its sockets has a small lightning bolt beside it. A cable in there, the lid shut, and the phone fills while the laptop sleeps. It is a kind thing to do, and it has a limit, because otherwise in the evening one has a full phone and a dead laptop. So there is a line in the settings, at a quarter or at half. When the battery has come down to it, the laptop gives nothing more. That is easily understood. What isn't is the other limit. Someone who means well doesn't shut the lid but shuts the laptop down, to save power, and puts the cable in. Then the phone stays empty the whole way. The laptop shares when it sleeps. When it is off, it shares only if it hangs on the mains itself, which is just when nobody needs it.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Only sockets with a lightning bolt or a battery beside them can do it | read from Dell, summarised ([article 000156341](https://www.dell.com/support/kbdoc/en-us/000156341/what-is-powershare)) |
| In the BIOS one sets the share of the battery at which it stops. At 25% it stops when a quarter is left | read in the same article |
| On some models and BIOS versions it may stop at 50% | read in the same article. Whether the line can be moved there too isn't clear from it |
| Asleep, it works on battery and on mains. In hibernation or shut down, only on mains | read in the same article |
| On many newer laptops it is off if nobody sets it | read in the same article |
| On a Precision 7560 a device was charged although it was set to off, but only with the charger plugged in. The accepted answer calls that intended | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/precision-mobile-workstations/precision-7560-usb-charging-devices-if-powered-off/647fa41ff4ccf8a8dea3851c)) |
| How many watts the socket gives | not known, the article doesn't say |
| A laptop with 54 Wh, a phone that holds 15 Wh, and one sixth of what leaves the laptop lost on the way | illustrative |

**Added up:** To put 15 Wh into a phone, 18 must leave the laptop. That is a third of 54. With the line at half, 27 Wh may go, which is one phone and a half. With the line at a quarter, 40.5 may go, two and a quarter phones.

## The picture

No address of a picture was seen. Use a drawing of a jug that fills a glass and has a mark on its side. Do not copy anything.

## The map

A bag in cross-section, and in it a laptop with its lid shut and a phone on a cable. **In the laptop stands a large jug, in the phone a small glass, and between them a thin pipe with a drip.** **On the jug is a line. When the water has come down to it, a small tap closes with a click, however thirsty the glass is.** Beside the jug are three positions for the laptop: a half-shut eye, a shut eye and a cross. **At the half-shut eye the tap may open. At the other two it is locked, and a chain leads from the lock to a mains plug that dangles in the bag.** The visitor can move the line up and down and see what is left for the evening in hours. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `jug`. **Ledger:** the 54 Wh that the laptop had in the morning: left for itself, in the phones, lost on the way. The total is 54 on every step.

| Step | What happens | Left / in the phones / lost (Wh) | State |
|---|---|---|---|
| 1 | Out of the door | 54 / 0 / 0 | asleep |
| 2 | The first phone is full | 36 / 15 / 3 | asleep |
| 3 | A second one, and the line is at half | 27 / 22.5 / 4.5 | asleep, stopped |
| 4 | The same morning with the line at a quarter | 13.5 / 33.75 / 6.75 | asleep, stopped |
| 5 | The same morning, but the laptop has been shut down | 54 / 0 / 0 | off, on battery |

Step 3 makes the claim: the second phone is half full, and the laptop says that this is enough. Step 4 is the cost of a generous line. Step 5 is what happens to someone who wanted to do it especially well. What sleep itself uses is left out.

## Components, builds and tour

- **Categories:** jug, line, tap, pipe, glass, eye, mains plug, lightning bolt.
- **Builds:** Line at half. Line at a quarter. Switched off, as it comes.
- **Signature step:** `enough-is-left-for-me`
- **Question:** The laptop is in the bag, and the phone must be charged on the way. What do you do with the laptop? A: shut it down. B: let it sleep. C: let it hibernate. Answer: B.

## Tests that only this twin has

- The three figures add to 54 on every step.
- What is left never falls below the line because of a phone.
- Off and on battery, nothing leaves the laptop.
- A socket without the sign gives nothing in any state in which the laptop isn't awake.

## Open questions

- How does it stand with USB-C sockets on the Dell Pro of today? The article speaks of the sign beside the socket and not of the kind.
- The watts. Without them the twin can say how much but not how long, and it must not invent a time.
- What happens at the line if the laptop itself uses up the rest while asleep? Then it sinks below, though not because of the phone.
