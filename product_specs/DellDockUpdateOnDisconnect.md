# Dell dock Update on Disconnect: gets its new firmware while you work, and changes over only when you pull the cable and walk away

- **Twin:** `DellDockUpdateOnDisconnect` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellProSmartDock` updates a whole building over the dock's own radio while the laptops are at home. `DellThunderboltDock` follows one plug-in and its watts. This one is about a dock without a radio and with somebody working on it, and about the only minute of the day in which it isn't needed.

## The idea

A dock carries everything on the desk: screens, keyboard, network, power. When it gets new firmware it has to start itself anew, and then for a moment everything is gone. In the evening nobody would mind, but in the evening the laptop isn't there either, and only through the laptop can this dock be reached. So the best time and the possible time never meet. Dell's way out is to split the job. The parcel is delivered in the daytime, over the cable, while you type. Then the dock waits. When you pull the cable to go to a meeting, it notices that nobody needs it, and changes over. It takes about a minute, and the light in the button blinks three times. The laptop isn't needed for that any more. But it only works for the dock's main controller. The other parts are changed at once, with you sitting there. And whoever is back after half a minute comes too soon.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The WD25 has a mode called Update on Disconnect. It is chosen with the option `/uod` in Dell's update program | read from Dell, summarised ([administrator's guide](https://www.dell.com/support/manuals/en-us/dell-pro-wd25-dock/wd25_adminguide/update-on-disconnect-uod?guid=guid-ff6b3507-d5b1-4cc3-8eaf-305fdb82b732&lang=en-us)) |
| The parts for the displays and for USB are updated while the dock is connected. Only the main controller, which Dell calls the EC, can wait for the cable | read on the same page |
| After the cable is pulled it takes about a minute, and the light in the power button flashes three times when it is done | read on the same page |
| Afterwards the dock is connected again and the program started once more to finish | read on the same page |
| Measured times, "for reference only": display 15 seconds, three USB hubs 13, 31 and 15, remote management 156, main controller 14, power delivery 28 | read from Dell, summarised ([duration](https://www.dell.com/support/manuals/en-us/dell-pro-wd25-dock/wd25_adminguide/approximate-firmware-update-duration?guid=guid-12a64f7d-bd53-4d35-8287-48e44d4814dd&lang=en-us)) |
| The laptop needs more than 10% in its battery or must be on mains | read from Dell, summarised ([updating the firmware](https://www.dell.com/support/manuals/en-us/dell-pro-wd25-dock/wd25_adminguide/updating-the-firmware?guid=guid-aabfc139-2ea7-4a41-8d74-3b550fbf2a25&lang=en-us)) |
| A release note says that network, mouse and keyboard could drop out for a moment while such an update ran, and that this was fixed | read from Dell, summarised ([update program](https://www.dell.com/support/home/en-us/drivers/driversdetails?driverid=FD5NP)) |
| On older docks the installation is only finished once the dock has been switched off and on | read from Dell, summarised ([article 000137390](https://www.dell.com/support/kbdoc/en-in/000137390/dell-wired-docks-how-long-can-you-wait-after-updating-the-firmware-to-power-cycle-the-dock)) |
| That a dock which loses its mains during the change can be damaged | from memory. No page read says so |
| 100 docks in an office, and when their people leave the desk | illustrative |

**Added up:** Display and USB take 15 + 13 + 31 + 15 = 74 seconds with somebody at the desk. The rest waits for the cable, about 60 more.

## The picture

No address of a picture was seen. Use a drawing of a stage with a curtain. Do not copy anything.

## The map

A desk is drawn from above, and in the middle lies the dock like a small stage. **Threads run from it to the screens, the keyboard, the network and the laptop.** In the daytime a messenger brings a crate along the laptop's thread. **The crate is set down behind the curtain, and on the stage the play goes on.** Two of the stage hands change their coats at once, and the screens flicker. **The third, who holds all the threads, can't let go, and waits.** When the laptop's thread is pulled, the curtain falls. **He changes his coat, and a lamp in the button blinks three times.** A small clock shows a minute. **If the thread comes back before that, it finds the curtain closed.** Beside it hangs a plan of the office with 100 such stages. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `behind-the-curtain`. **Ledger:** 100 docks in an office: still old, delivered and waiting, done. The total is 100 on every step.

| Step | What happens | Old / waiting / done | People interrupted in their work |
|---|---|---|---|
| 1 | Monday, 9 AM. The update is released | 100 / 0 / 0 | 0 |
| 2 | 10 AM. It has been brought to the 80 docks at which somebody sits | 20 / 80 / 0 | 80, for about a minute |
| 3 | Noon. 65 people have pulled the cable and gone to eat | 20 / 15 / 65 | 80 |
| 4 | 6 PM. Everybody has left | 20 / 0 / 80 | 80 |
| 5 | The same day without the waiting: the main controller changes at once as well | 20 / 0 / 80 | 80, for longer, and with no screens at the end |

Step 3 makes the claim: docks are updated at a moment when no laptop is connected to them, though they can only be reached through one. Step 4 is the limit. The 20 desks at which nobody sat today are as old as in the morning, and in an office with free seating it is always other desks. In step 5 the end is the same, and what differs is only who sat in front of it.

## Components, builds and tour

- **Categories:** stage, curtain, crate, messenger, stage hand, thread, lamp, plan of the office.
- **Builds:** An office with fixed desks. One with free seating. One person who never unplugs.
- **Signature step:** `the-coat-changes-when-you-leave`
- **Question:** The dock got its new firmware an hour ago, and it still shows the old version. What is it waiting for? A: a new laptop. B: you to pull the cable. C: midnight. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- No dock goes from "waiting" to "done" while its laptop is connected.
- No dock leaves "old" without a laptop.
- The display and USB parts never wait.

## Open questions

- What happens if the laptop comes back within the minute? The guide read doesn't say. The twin shows a closed curtain, and that is a guess.
- Does the update through Dell Command Update, which most companies use, wait in the same way? Only the option of the single program was read.
- The guide lists a part for remote management among the times. The WD25 is sold without it, so the table may have been taken over from the SD25.
