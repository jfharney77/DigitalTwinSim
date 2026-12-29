# Dell Pro P 55 4K Monitor (P5525QC): carries the meeting room's computer in its own back and gives it power, so one mains lead feeds the room

- **Twin:** [`DellConferenceMonitorP5525QC/`](../DellConferenceMonitorP5525QC/README.md) · **Family:** client · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellUltraSharp52` is a hub for computers that stand around it on a desk. Here the computer is inside the screen, and the count is of leads and not of pixels.

## The idea

A meeting room needs a big screen, a computer and a way for a visitor to plug in. Usually the computer sits on the floor or behind the screen on tape, with its own mains lead and its own way to come unplugged. The P5525QC has a slide-out holder in its back for one of Dell's small desktops and a mains outlet inside for the desktop's adapter. Three leads that used to be in the open stay behind the screen, and the room has one mains lead where it had two. It costs a dependency: that one lead now stops everything, and mending the computer means reaching behind a 22 kg screen.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A holder for an OptiPlex Micro comes in the box; the computer and its adapter go in it and it slides into the back of the monitor | read from Dell's [user's guide](https://objects.icecat.biz/objects/mmo_122712307_1727960080_3584_4176901.pdf), summarised (a copy on a product-data site) |
| Callout 10 on the back: "AC power for Micro Optiplex PC power adapter (power rating: 100-240V~50/60HZ 2.4A)" | read from Dell's user's guide, summarised |
| The box also holds a power lead for joining the computer to the display | read from Dell's [data sheet](https://dt-shop.sk/media/attachments/dell-55-4k-conference-room-monitor-p5525qc-datasheet.pdf), summarised (a copy on a reseller's site) |
| "Lockable, powered compartment" for a Dell Pro Micro; the lock is a security cable, sold separately | read from Dell, summarised ([UK shop page](https://www.dell.com/en-uk/shop/dell-55-4k-conference-room-monitor-p5525qc/apd/210-bntn/monitors-monitor-accessories), user's guide) |
| USB-C from a visitor's laptop: picture, and up to 90 W back | read from Dell, summarised ([US shop page](https://www.dell.com/en-us/shop/monitors/apd/dell-pro-p-55-4k-monitor-p5525qc/p5525qc/-)) |
| 77.1 W in normal use, 300 W at most; 22.4 kg without its stand; network and serial ports for remote control of the screen | read from Dell, summarised (shop pages, user's guide) |
| The screen's USB ports work only while it is on or in standby | read from Dell's user's guide, summarised |
| $1,349.99 in the US | read from Dell, summarised (US shop page, stored copy of 2026-12-22) |
| The seven leads of the example room | counted for this spec, from the ports above; illustrative as a room |

## The picture

User's guide, "Back view", with numbered callouts; number 2 is the lock slot and number 10 the outlet for the computer. The copy read is a PDF, so there is no picture address to give. Look for the same figure in Dell's online manual; if there is only the PDF, the twin ships without the comparison. The drawing shows the screen from behind, so its front is the far side: say so on the page.

## The map

The back of the screen: mains socket, **outlet for the computer**, **holder with the computer and its adapter**, **cable hooks**, lock slot, picture inputs, USB-C for the visitor, USB hub, network port, serial port, speakers, wall mount. Beside it, small, **the room from above** with every lead drawn. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `leads`. **Ledger:** leads that reach the wall, leads that stay behind the screen, leads that cross the room. The total is seven: mains for the screen, mains for the computer, network for each, picture, USB, and the visitor's cable. Beside it, mains leads at the wall.

| Step | What happens | Wall / behind / across the room | Mains leads |
|---|---|---|---|
| 1 | The usual room: the computer is on a shelf under the table | 4 / 0 / 3 | 2 |
| 2 | The computer and its adapter go into the holder, and the holder slides in | 3 / 3 / 1 | 1 |
| 3 | A visitor plugs in one cable: picture out, up to 90 W back | 3 / 3 / 1 | 1 |
| 4 | The computer fails. Someone unlocks and slides out the holder, behind the screen | 3 / 3 / 1 | 1 |
| 5 | A cleaner pulls the one mains lead. Screen and computer both stop | 3 / 3 / 1 | 1 |

Step 2 makes the claim. Steps 4 and 5 are the price. The two network leads remain, because the screen has its own for remote control.

## Components, builds and tour

- **Categories:** the computer in the back, inputs, USB-C power, remote control, sound, mounting, locks, cameras and conference bars, the larger screens in the range.
- **Builds:** A company fitting forty identical rooms, where the same three leads are joined once on a bench. A room whose computer is a full-size tower or another maker's, which gets nothing from the holder.
- **Signature step:** `one-lead-to-the-wall`
- **Question:** The computer in this room is plugged in where? A: a second wall socket. B: an outlet inside the back of the screen. C: the USB-C port. Answer: B.

## Tests that only this twin has

- The three rows add to seven on every step. Leads move; none vanishes.
- Mains leads at the wall go from two to one and never to zero while the screen is lit.
- When the mains lead is out, both the screen and the computer are off. In the usual room only one of them is.
- The visitor's cable is never counted behind the screen.

## Open questions

- Whether the 300 W maximum includes what the computer draws through the outlet. The guide's footnote speaks of the screen and its USB ports. Until this is settled the twin must not add the computer's watts to the screen's.
- Whether the outlet stays live when the screen is switched off or asleep. It decides whether the computer can be updated at night.
- Which computers fit. The guide names the OptiPlex Micro and the shop page the Dell Pro Micro.
- Whether one network lead could serve both. No page read says that the screen passes its network on.
