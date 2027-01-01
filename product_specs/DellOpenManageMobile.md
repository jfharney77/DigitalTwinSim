# OpenManage Mobile: talks to a server that is on no network yet, if you stand in front of it and press a button

- **Twin:** [`DellOpenManageMobile/`](../DellOpenManageMobile/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIDRAC` shows the small computer that watches over a server, and how it comes to life. `DellPowerSwitchS3248T` is about the separate network by which it is reached. This one is about the hour in which that network does not exist, or has just gone.

## The idea

Every server has a small computer of its own for being looked after from afar. It has one weakness: to reach it from afar, somebody must first have been near. A new server has no address. A server behind a dead switch has one, and it is of no use. For that, people carry a screen and a keyboard on a trolley through the hall. Dell offers a small radio in the front of the server instead. It is silent until somebody presses the button beside it. Then it whispers, about a metre far, and a phone that is held there can ask for a password and set the address. So the right to be let in begins with standing there. Whoever ordered the server without the radio fetches the trolley.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The radio is called Quick Sync 2, and it is an extra that has to be ordered with many servers | read from Dell, summarised ([KB 000176046](https://www.dell.com/support/kbdoc/en-pf/000176046/support-for-dell-emc-openmanage-mobile)) |
| Before signing in it reaches about 1 metre, afterwards about 10. A button on the front wakes it, and it goes to sleep after 2 to 60 minutes without use | read from Dell, summarised ([paper on Quick Sync](https://www.delltechnologies.com/asset/en-us/products/servers/industry-market/idrac_quick_sync.pdf)) |
| Bluetooth for small things. Wi-Fi is switched on only for large ones, with a new key each time | read in the same paper |
| The phone can set address, password and start order, read the log and show the screen. The owner can restrict it to reading, or switch it off | read in the same paper |
| The R770 of today can still be ordered with it | read from Dell, summarised ([technical guide](https://www.delltechnologies.com/asset/en-my/products/servers/technical-support/poweredge-r770-technical-guide.pdf)) |
| Whether the app works with the newest generation | not found. Dell's list of servers for it ends with older ones |
| 20 servers | illustrative |

**Added up:** 20 servers with the radio, and in the last step 10 + 10.

## The picture

- **The app:** [Dell's article](https://www.dell.com/support/kbdoc/en-pf/000176046/support-for-dell-emc-openmanage-mobile) has pictures of the app on a phone and a tablet. Their full addresses were not seen.

The pictures were not looked at. Pair the button on the front, the lamp beside it and the phone. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The front of a rack with twenty servers. On the left ear of each sits **a button with a lamp, and around the lit one a circle of one metre in which a phone is held**. At the back runs the network cable to a switch, and behind it a person at a desk far away. **The circle and the cable are two ways to the same small computer.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `nearby`. **Ledger:** servers by how they can be reached: only with a cable and a screen, by a phone in front of them, over the network. The total is 20 on every step.

| Step | What happens | Cable / phone / network |
|---|---|---|
| 1 | Twenty new servers without the radio. They have power and no address | 20 / 0 / 0 |
| 2 | The same twenty, ordered with it | 0 / 20 / 0 |
| 3 | Somebody walks along the row and gives each one an address | 0 / 0 / 20 |
| 4 | At night the switch for the network of the small computers dies. The desk far away sees nothing | 0 / 20 / 0 |
| 5 | The same night in a hall where only half of the servers have the radio | 10 / 10 / 0 |

Step 2 makes the claim, and step 4 repeats it on a bad day. Step 5 is the cost of having saved at the order. The other cost is one more door, and the paper gives the owner a way to lock it.

## Components, builds and tour

- **Categories:** radio, button and lamp, phone, app, what may be done by whom, address and password, log and lamps of the disks, screen of the server, larger chassis, the same app over the network.
- **Builds:** A shop chain with a server in every back room and a technician with a phone. A hall that lets nobody in with a phone, where the radio stays switched off.
- **Signature step:** `within-one-metre`
- **Question:** A stranger stands on the street, ten metres away, and has the app. The radio is asleep. What do they see? A: the log. B: the name. C: nothing. Answer: C.

## Tests that only this twin has

- Servers add to 20 on every step.
- No phone sees a server before the button has been pressed.
- Without a password nothing can be changed, whatever the setting for reading is.
- With the network gone, only servers with the radio are in the middle column.

## Open questions

- Whether the app and the newest small computer, iDRAC10, understand each other. Dell lists the radio for it, and the page does not name the app.
- With reading set to need no password, anyone in the hall who presses the button sees the log. The build should show which way it is delivered.
- How often a server has to be reached this way in a year. No figure was found.
