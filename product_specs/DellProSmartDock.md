# Dell Pro Smart Dock (SD25): has a Wi-Fi radio of its own, so a building full of docks can be updated while the laptops are at home

- **Twin:** [`DellProSmartDock/`](../DellProSmartDock/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThunderboltDock` follows one plug-in and its watts, and mentions remote management in passing. This one follows a thousand docks through one night with nothing plugged into them.

## The idea

A dock is a small computer with firmware in seven places, and on a plain dock the way in is through a laptop on its cable. If nobody docks, nothing is updated. The SD25 has its own radio and its own line to Dell's cloud console, so it can take an update at two in the morning with an empty desk in front of it. It costs one visit first: each dock has to be connected once to a PC that is already registered. After that it is one more device on the company's Wi-Fi, to be secured like the others.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Configures, deploys, and updates smart docks over Wi-Fi"; "no software or PC connection required" | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/dell-pro-smart-dock-sd25/apd/210-brqc/docks), stored copy of 2026-12-16, $299.99) |
| Updates run by policy, at check-in or on a schedule, "without a connected PC" | read from Dell, summarised ([support video](https://www.dell.com/support/contents/en-us/videos/videoplayer/how-to-update-the-dell-pro-smart-docks/6372064757112)) |
| To enrol through a PC: a wireless policy must exist first, the PC must be registered and run two Dell programs, and the dock is cabled to it; without the policy the dock stays pending | read from Dell, summarised ([KB 000502283](https://www.dell.com/support/kbdoc/en-us/000502283/how-to-enroll-a-dell-pro-smart-dock-using-dell-device-management-console)) |
| The firewall must allow three outbound paths (one for the clock, two for Dell) | read from Dell, summarised (same) |
| An LED on top shows the state: off is waiting for Wi-Fi, fast blinking is joining, slow blinking is reaching the cloud, solid is connected | read from Dell's [user's guide](https://objects.icecat.biz/objects/mmo_131008039_1746693524_3056_4038518.pdf), summarised |
| Seven firmware parts take 15, 13, 31, 15, 156, 14 and 28 seconds, measured from a PC, "for reference only" | read from Dell, summarised ([administrator's guide](https://www.dell.com/support/manuals/en-us/dell-pro-sd25-dock/sd25_adminguide/approximate-firmware-update-duration?guid=guid-12a64f7d-bd53-4d35-8287-48e44d4814dd&lang=en-us)) |
| 180 W adapter; 130 W to Dell laptops, 96 W to others; up to four displays; 2.5 Gb/s Ethernet | read from Dell, summarised ([specifications](https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/product-specifications?guid=guid-a939eb05-2705-41e6-8720-d9fba1cab5ba&lang=en-us)) |
| The plain WD25 dock has no radio and is updated only through a laptop | inferred from its not being sold as a smart dock; to check with Dell before building |
| 1,000 docks, 900 enrolled in the first week, 20 out of reach on the night | illustrative |

**Added up:** 15 + 13 + 31 + 15 + 156 + 14 + 28 = 272 seconds, or 4 minutes 32 seconds a dock. Done one after another from one laptop, 1,000 docks take 75.6 hours before anyone walks between desks.

## The picture

- **Back:** [Dell's page](https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/back?guid=guid-1ef7c4ef-4586-4d1a-9582-581adacb55ed&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/sd25_usersguide/images/GUID-B4684D4A-F834-476A-B651-C693ADE6E5B3-low.jpg), six callouts.
- **Top:** [Dell's page](https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/top?guid=guid-7d5a4244-ec51-4e3f-8f04-0da5dbe47831&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/sd25_usersguide/images/GUID-1F8086CC-3560-4EEB-8C9B-6740ABCA55EB-low.jpg), two callouts: the remote management LED and the power button.

The addresses come from Dell's pages; the pictures were not looked at. Pair the ports, the LED and the button. No figure shows the radio or the controllers, so those are listed as not visible. Show the pictures live from Dell (skill, step 8). Do not copy them.

## The map

The dock seen from above, back edge at the top: ports, power socket, **radio**, **management controller**, embedded controller, USB hubs, display hub, power delivery controller, **LED**, power button, cable to the laptop. Beside it, small: **the floor plan of 1,000 desks**, each dock a dot. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `night`. **Ledger:** docks that are up to date, docks that can be reached over the air and are not done yet, and docks that can be reached only through a laptop. The total is 1,000.

| Step | What happens | Done / over the air / laptop only |
|---|---|---|
| 1 | Docks delivered, plugged in, LED off | 0 / 0 / 1,000 |
| 2 | The first week. Each dock that meets a registered PC is enrolled | 0 / 900 / 100 |
| 3 | Sunday, 2 AM. The policy runs in an empty building | 880 / 20 / 100 |
| 4 | The same night with docks that have no radio | 0 / 0 / 1,000 |
| 5 | Monday. What is left, and what was taken on | 880 / 20 / 100 |

Step 3 makes the claim. Step 5 is the price: 100 docks nobody ever enrolled, 900 more devices on the Wi-Fi, three paths through the firewall, and an update that depends on a cloud service being up.

## Components, builds and tour

- **Categories:** docks with and without management, console and policies, enrolment, Wi-Fi security, firmware parts, power, displays, network.
- **Builds:** A company with shared desks and staff in two days a week, where most docks meet a different laptop each time and nobody owns the update. An office of twelve people who dock every day, where the plain dock is updated through the laptop and the radio is one more thing to look after.
- **Signature step:** `updated-with-nobody-there`
- **Question:** A new smart dock is plugged into the wall on an empty desk. It has never met a PC. Can the console update it tonight? A: yes, it has Wi-Fi. B: no, it has not been enrolled. C: only if a screen is connected. Answer: B.

## Tests that only this twin has

- The three rows add to 1,000 on every step.
- No dock moves from "laptop only" to "done" without passing through "over the air" on the smart fleet.
- Laptops attached is zero throughout step 3, and "done" still rises.
- The time for one dock is the sum of Dell's seven figures, computed.

## Open questions

- Whether a smart dock can join without ever being cabled to a PC. Dell's product page says no PC is required to deploy, and the enrolment article describes a PC. There may be a second way, by registering serial numbers. If there is, step 2's hundred stragglers shrink and the question above needs a new answer.
- How long an update over the air takes. Dell's seconds were measured from a PC with a firmware utility.
- What happens if someone docks in the middle of an update.
- The Thunderbolt 4 and 5 smart docks (SD25TB4, SD25TB5) have the same management. The idea belongs to Dell's smart docks as a group, and the SD25 is the plain USB-C one. If the owner prefers, this act could be a second scenario in `DellThunderboltDock` instead of a new twin.
