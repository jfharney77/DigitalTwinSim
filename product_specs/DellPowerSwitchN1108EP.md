# PowerSwitch N1108EP-ON: has no power cord if you like, lives off the switch above it, and feeds others with what is left

- **Twin:** [`DellPowerSwitchN1108EP/`](../DellPowerSwitchN1108EP/README.md) · **Family:** network · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellPowerSwitchN3208PX` gives eight devices more power with bricks beside it. `DellPowerSwitchN2248PX` lets the wall socket decide. Here there may be no wall socket at all.

## The idea

A camera or a telephone gets its power through the network cable, so nobody needs a socket where it hangs. Eight of them at the end of a corridor need a small switch, though, and a switch needs a socket. This one doesn't have to. It takes power from the cable that comes down from the big switch, like a telephone would, and then hands some of it on to its own eight sockets. An electrician isn't needed. It lives on somebody else's supply, however. It eats a good part of what arrives before anyone else gets some, and when the big switch goes dark, so does everything at the end of the corridor.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Two ports towards the network accept power. Eight ports give it, up to PoE+ | read in Dell's spec sheet at a dealer, summarised ([sheet](https://netsolutionworks.com/datasheets/dell_emc_networking_N1108EP-ON_specsheet.pdf)) |
| For its devices it has 25 W with one feed of 60 W, 75 W with two, and up to 137 W with its own adapter of 280 W | read from the same sheet |
| It needs up to 19.51 W itself | read from the same sheet |
| With adapter and feed together, one keeps it running when the other fails | read from the same sheet |
| A user found that a certain big switch kept resetting such a port, and replaced it. Then it worked, and the user called it a "great design" | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/networking-general/how-to-disable-n1108ep-on-redundancy-poe-pass-through/66e45a09631be3413cd2d68d)) |
| 1,491.76 dollars | read from Dell, summarised ([shop page](https://www.dell.com/en-us/work/shop/networking/power-switch-n1108ep/spd/networking-n1100-series/dn_n1108ep_12018), stored copy of 2026-11-09) |
| The switch above must be one of those that give 60 W on a port | inferred. An ordinary PoE+ port gives 30 |
| Why 15.5 W of the first 60 stay unused | not found. The twin calls them kept back, for losses in the cable and as a reserve |
| Radio 18 W, telephone 7, camera 12 | illustrative |

**Added up:** one feed: 60 = 19.5 for itself + 25 for devices + 15.5 kept back. Two feeds: 120 = 19.5 + 75 + 25.5. The second cable therefore brings 50 W more for devices, twice what the first did. 18 + 7 = 25, and 18 + 7 + 12 = 37.

## The picture

- **Front:** [Dell's page](https://www.dell.com/en-us/work/shop/networking/power-switch-n1108ep/spd/networking-n1100-series/dn_n1108ep_12018), [the picture](https://i.dell.com/is/image/DellContent//content/dam/images/products/networking/n-series/n1108ep-on/dellemc-powerswitch-n1108ep-on-lf-bk.psd?fmt=png-alpha&pscan=auto&scl=1&hei=402&wid=1109&qlt=100%2C1&resMode=sharp2&size=1109%2C402&chrss=full).

The address comes from Dell's page; the picture was not looked at. Pair the eight ports, the two that take power, and the socket for the adapter. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A corridor, cut open. At the left the big switch in its cabinet with a thick power cord. **One thin cable runs under the ceiling to a small box that has no cord.** Inside the cable flows a stream that **splits in the box: one part turns the box itself, one goes on to the ceiling**. There hang a radio, a telephone and a camera. A second cable is drawn beside the first, dotted. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `feed`. **Ledger:** 120 W, which is what two feeds can bring: the switch itself, devices, not used, not connected. The total is 120 on every step.

| Step | What happens | Itself / devices / not used / not connected |
|---|---|---|
| 1 | The switch hangs on the wall, without a cable | 0 / 0 / 0 / 120 |
| 2 | One cable goes in, and the switch comes to life | 19.5 / 0 / 40.5 / 60 |
| 3 | A radio and a telephone are plugged in, and with them the 25 W are gone | 19.5 / 25 / 15.5 / 60 |
| 4 | The camera stays dark until the second cable is there | 19.5 / 37 / 63.5 / 0 |
| 5 | The big switch is restarted for an update. For some minutes the whole corridor is without telephone, radio and camera | 0 / 0 / 0 / 120 |

Step 3 makes the claim: a switch, a radio and a telephone, and no socket anywhere. Step 5 is the price, and the adapter in the box is the answer to it wherever there is a socket after all.

## Components, builds and tour

- **Categories:** feeding ports, giving ports, big switch above, cable, adapter, budget, order of importance of the ports.
- **Builds:** A listed building in which no new socket may be set. A workshop with a socket under every table, where the adapter is simpler.
- **Signature step:** `fed-and-feeding`
- **Question:** One feed brings 60 W. How much of it reaches the devices? A: 60 W. B: about 40 W. C: 25 W. Answer: C.

## Tests that only this twin has

- The four figures add to 120 on every step.
- Devices never get more than 25 W with one feed and 75 with two.
- Without a feed and without an adapter, nothing is on.
- The switch serves itself before it serves a device.

## Open questions

- Some big switches keep giving power while they restart. With one of those, step 5 would need another reason, such as a power cut.
- Does it run on a feed of 30 W, just for itself, without giving any?
- Which device is switched off first when one of two feeds fails?
- The series is from about 2018. How long will it still be sold? In November 2026 it could be put into the basket.
