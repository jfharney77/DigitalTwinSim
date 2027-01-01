# DellRackConsoleFPM185

A twin of Dell FPM185 rack console. Its one idea: **A screen and keyboard in a drawer one unit high for sixteen servers that have none: it needs no network, and it shows one of them at a time.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellRackConsoleFPM185.md`](../product_specs/DellRackConsoleFPM185.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellRackConsoleFPM185        # backend :8326, frontend :5499
```

Trace endpoint: `GET /api/look` (7 steps, the last 5 of them the act, `look`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-at-a-time` (`#tour/one-at-a-time`); the beat before it, `all-quiet`, carries the question.

## The act

Who is watching the servers, in servers. The rows add to the last column on every step.

| Step | Label | On the screen at the rack | Watched from afar | Watched by nobody | Servers in the rack |
|---|---|---|---|---|---|
| 2 | All is well, and the drawer is shut | 0 | 0 | 16 | 16 |
| 3 | One server on the screen, fifteen unseen | 1 | 0 | 15 | 16 |
| 4 | Two colleagues look from their desks | 1 | 2 | 13 | 16 |
| 5 | A third colleague finds no place | 1 | 2 | 13 | 16 |
| 6 | The network fails, and the drawer doesn't | 1 | 0 | 15 | 16 |

Under the map the reader sets "The switch" (3 choices) and "People who want to look from afar" (6 choices) and "The network" (2 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The console FPM185 is one rack unit high. Its screen has 1366 x 768 dots and a VGA connection, it draws less than 20 W, and two USB sockets pass through to the server. [Dell 1U rackmount LED console FPM185, data sheet](https://i.dell.com/sites/content/shared-content/data-sheets/en/Documents/dell-kmm-rack-console-spec-en.pdf), read 2026-12-30.
- It "can also share its 1U space with any of the currently shipping Dell KVMs", in a rack 705 to 900 mm deep between square-hole posts. Without a switch 604 mm is enough. The sheet is from February 2013. [Dell 1U rackmount LED console FPM185, data sheet](https://i.dell.com/sites/content/shared-content/data-sheets/en/Documents/dell-kmm-rack-console-spec-en.pdf), read 2026-12-30.
- Listed as "Dell FPM185 - KVM console - 18.5"" at $1,488.99. With an 8-port switch and a bracket it is $3,372.63. Both say "Limited Stock". [Dell US shop, KVM switches](https://www.dell.com/en-us/work/shop/kvm-switches/ar/8422), read 2026-12-30.
- The switch DMPU2016 has 16 server ports, one local user and two users over the network. It takes a VGA screen and a USB keyboard and mouse. [Dell Australia, DMPU2016 16-port remote KVM switch](https://dell.com/en-au/shop/dell-dmpu2016-g01-16-port-remote-kvm-switch-with-2-remote-users-1-local-user-dual-power-supply/apd/450-adzt/wifi-and-networking), read 2026-12-30.
- The next larger switch, the DMPU4032, has 32 server ports, one local user and four over the network. [Dell Australia, DMPU4032 32-port remote KVM switch](https://www.dell.com/en-au/shop/dell-dmpu4032-g01-32-port-remote-kvm-switch-with-4-remote-users-one-local-user-dual-power-supply/apd/450-aebo/wifi-and-networking), read 2026-12-30.
- The shop also lists an "8-port Local KVM Switch - 2 local users" at $827.07, with no way in over the network. [Dell US shop, KVM switches](https://www.dell.com/en-us/work/shop/kvm-switches/ar/8422), read 2026-12-30.
- A small adapter for each server is sold with these switches. [Dell Australia, digital 16-port KVM switch](https://www.dell.com/en-au/shop/servers-storage-and-networking/digital-16-port-kvm-switch/spd/kvms-kmms/apj_digital16port_kvm), read 2026-12-29.
- A new server still has a socket for it: the PowerEdge R770 has VGA and two USB sockets at the back. [PowerEdge R770 spec sheet](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r770-spec-sheet.pdf), read 2026-12-30.
- One such adapter for a sister switch plugs into a server's VGA and USB sockets and goes on to the switch over one ordinary CAT5 network cable. [Dell Canada, Avocent MPU IQ interface for VGA and USB](https://www.dell.com/en-ca/shop/p/apd/a7423040/), read 2026-12-31.
- Dell's servers also have iDRAC, a small computer of their own. Its virtual console shows the screen on another computer, whose keyboard and mouse then work the server. [Dell support 000179797, iDRAC virtual console](https://www.dell.com/support/kbdoc/en-us/000179797/dell-poweredge-idrac-virtual-console), read 2026-12-31.

**Read elsewhere**

- In the guide of a sister switch, two people can share one server's picture, and the switch can step from server to server by itself, one after another. Some users may push others out. [Vertiv, MergePoint Unity KVM switch user guide](https://www.vertiv.com/48dc37/globalassets/documents/support/avocent-dell/mergepoint-unity-kvm-switch-user-guide-english.pdf), read 2026-12-30.

**Worked out from those**

- One place at the rack and two over the network: at most 3 of 16 servers are watched, and 13 are not. To look at all 16 for five minutes each takes 80 minutes.
- A flat server is one unit high. Sixteen consoles for sixteen servers would take 16 units, as much as the servers. The drawer and its switch take one.

**Chosen for this example**

- The silent server 7, the colleagues, the network that fails, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Whether two people can watch the same server was open. A sister switch's guide says that they can share a picture. In the story each looks at a different one.
- Whether a new server still has a socket for the console was open. The R770's sheet lists VGA at the back.
- The sheets of paper on the servers became the count of servers that nobody watches, because a sheet that can't be read would only be noise on the map.
- The data sheet names an older switch than the DMPU2016. That the two fit in one unit rests on its words "any of the currently shipping Dell KVMs" of 2013.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- sixteen servers on every step
- never more than one at the rack and two from afar
- without a network only the drawer is left
- the yellow square is server seven and the blue ones three and twelve
- people waiting
- a round of all servers takes eighty minutes

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
