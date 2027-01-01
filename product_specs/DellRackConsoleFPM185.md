# Dell FPM185 rack console: is the only screen for sixteen servers, and shows one of them

- **Twin:** [`DellRackConsoleFPM185/`](../DellRackConsoleFPM185/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIDRAC` gives every server its own way in over the network. This is the other way: a drawer in the rack that needs no network and is shared by all.

## The idea

Servers have no screens. When one hangs and says nothing over the network, somebody has to go and look, and then a screen and a keyboard are needed after all. One for each server would fill the rack. So there is a drawer, as flat as the flattest server. Pull it out, fold up the lid, and there is a screen of 18.5 inches with a keyboard and a touchpad. A switch behind it connects it with sixteen servers. One key, and the next one appears. That sounds like sixteen screens in one, but it is one screen, sixteen times in turn. Whatever the other fifteen are saying at that moment, nobody reads it. That is the price of the drawer, and usually it does not matter, because one looks only when something is already wrong.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Takes one rack unit. Screen of 18.5 inches with 1366 x 768 pixels, keyboard, touchpad, less than 20 W | read from Dell, summarised ([data sheet](https://i.dell.com/sites/content/shared-content/data-sheets/en/Documents/dell-kmm-rack-console-spec-en.pdf)), in a copy from 2026-12-26 |
| Connects to one server directly or to a Dell switch for many. With brackets, the switch sits in the same rack unit behind the drawer | read in the same data sheet |
| The rack has to be deep enough for both: 705 to 900 mm between square-hole posts with the switch, from 604 mm without | read in the same data sheet |
| Two USB sockets at the front pass through to the server on the screen | read in the same data sheet as "pass-through ports". That they follow the chosen server is inferred |
| The switch DMPU2016 has 16 ports, one user at the rack and two over the network | read from Dell, summarised ([Dell Australia](https://dell.com/en-au/shop/dell-dmpu2016-g01-16-port-remote-kvm-switch-with-2-remote-users-1-local-user-dual-power-supply/apd/450-adzt/wifi-and-networking)), in a copy from 2026-10-28 |
| Each server needs a small adapter that turns its screen and USB sockets into one network-style cable | the adapters are read from Dell, summarised ([Dell Australia](https://www.dell.com/en-au/shop/servers-storage-and-networking/digital-16-port-kvm-switch/spd/kvms-kmms/apj_digital16port_kvm)). What they do is from memory |
| $1,488.99 for the console alone and $3,372.63 with an 8-port switch. Both "limited stock" | read from Dell, summarised ([US shop](https://www.dell.com/en-us/work/shop/kvm-switches/ar/8422)) |
| Can two people watch the same server? | not known |

**Added up:** Sixteen servers, one user at the rack and two from afar: at most three servers are being watched, and thirteen are not. Whoever wants to look at all sixteen for five minutes each stands there for 80 minutes. The drawer and the switch take one rack unit together. An own console for each server would take sixteen, as much as the servers themselves if they are flat ones.

## The picture

Dell's address for the 16-port switch is `https://snpi.dell.com/snp/images/products/large/en-au~450-ADZT/450-ADZT.jpg`. The address comes from Dell's page; the picture was not looked at. Pair it with the box behind the drawer. Show it live from Dell (skill, step 8). Do not copy it. No address of a picture of the drawer was seen, so the drawer needs a drawing.

## The map

A rack is seen from the front, with sixteen servers one above the other. **In the middle a drawer is pulled out, its lid is up, and on the screen stands the number of one server.** Behind it is a box from which sixteen cables run to the servers. **One cable is lit, and fifteen are grey.** At the side sits a person far away at a desk, connected with the box by a thin line that runs over the network. On each server is a small sheet of paper with its latest message. **Only the sheet of the chosen server is readable, and the others have their backs turned.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `look`. **Ledger:** 16 servers: on the screen at the rack, watched from afar, watched by nobody. The total is 16 on every step.

| Step | What happens | Rack / afar / nobody | People waiting |
|---|---|---|---|
| 1 | All servers run, and the drawer is shut | 0 / 0 / 16 | 0 |
| 2 | Server 7 is silent. Someone pulls out the drawer and picks it | 1 / 0 / 15 | 0 |
| 3 | Two colleagues log in from their desks, to servers 3 and 12 | 1 / 2 / 13 | 0 |
| 4 | A third colleague tries. The switch has room for two | 1 / 2 / 13 | 1 |
| 5 | The network fails. The two lose their pictures, the drawer does not | 1 / 0 / 15 | 3 |

Step 2 makes the claim: sixteen servers, one screen, and the last figure says what that means. Step 4 shows the limit of the way over the network. Step 5 is the reason why the drawer still exists. It is the smallest and slowest way in, and the only one here that does not need anything to be working except the server and a cable.

## Components, builds and tour

- **Categories:** drawer, screen, keyboard, rails, switch, brackets, adapters, cables, user places, network.
- **Builds:** A small server room with eight servers and one drawer. A rack of sixteen with a switch that can also be reached from afar. A hall with hundreds of servers, all looked after over iDRAC, where one drawer on a trolley would do.
- **Signature step:** `one-at-a-time`
- **Question:** One drawer is connected with sixteen servers. How many can the person in front of it watch at once? A: sixteen, in small pictures. B: four. C: one. Answer: C.

## Tests that only this twin has

- The three figures add to 16 on every step.
- Never more than one server is on the screen at the rack, and never more than two are watched from afar.
- Without a network nobody watches from afar, and the drawer is unchanged.
- The drawer and the switch together never take more than one rack unit, and only in a rack that is deep enough.

## Open questions

- How long will it still be sold? The data sheet names racks and a switch of an older generation, and Dell's shop shows limited stock.
- Does the newest server still have a socket for it? The console wants VGA. The R770 and its siblings should be checked before a build names them.
- Is a switch with one place at the rack the usual one to pair with it? Dell's shop also lists one with 8 ports and two local users, and then step 2 could show two.
