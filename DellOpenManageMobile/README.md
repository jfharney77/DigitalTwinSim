# DellOpenManageMobile

A twin of OpenManage Mobile. Its one idea: **A phone that sets up a server with no network address yet, over a short-range radio that wakes only when somebody presses a button on the front: whoever ordered the server without the radio fetches the trolley.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOpenManageMobile.md`](../product_specs/DellOpenManageMobile.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOpenManageMobile        # backend :8269, frontend :5442
```

Trace endpoint: `GET /api/nearby` (8 steps, the last 6 of them the act, `nearby`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `within-one-metre` (`#tour/within-one-metre`); the beat before it, `the-trolley`, carries the question.

## The act

How each server can be reached, in servers. The rows add to the last column on every step.

| Step | Label | Only with a cable and a screen | By a phone in front of it | Over the network | Servers in the row |
|---|---|---|---|---|---|
| 2 | Twenty new servers, no radio | 20 | 0 | 0 | 20 |
| 3 | Twenty new servers, with the radio | 0 | 20 | 0 | 20 |
| 4 | An address for each one | 0 | 0 | 20 | 20 |
| 5 | The network box dies at night | 0 | 20 | 0 | 20 |
| 6 | The same night, half ordered without | 10 | 10 | 0 | 20 |
| 7 | The same night, radio switched off | 20 | 0 | 0 | 20 |

Under the map the reader sets "Servers with the radio" (5 choices) and "The day" (3 choices) and "The owner allows a phone to" (3 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The radio is a module called Quick Sync 2, "an optional hardware module" since the 14G servers. A button on the server wakes it, and its lamp then turns steady white. Five blinks and dark means that it has been disabled. Dell's app version 5.0 and later speaks to iDRAC9 and iDRAC10. [Dell Info Hub, Mastering OpenManage Mobile](https://www.dell.com/en-us/infohub/articles/mastering-openmanage-mobile-server-management-from-your-mobile-device), read 2026-12-30.
- The signal is weakened "to about 1m prior to authentication". After signing in, "typical range is 10m". It falls asleep after 2 to 60 minutes without use, if that is switched on. [Dell, iDRAC Quick Sync 2 paper](https://www.delltechnologies.com/asset/en-us/products/servers/industry-market/idrac_quick_sync.pdf), read 2026-12-30.
- Bluetooth for small things. Wi-Fi is started only when something large is wanted, such as the server's screen. The owner can allow reading and writing, reading only, or nothing at all. [Dell, iDRAC Quick Sync 2 paper](https://www.delltechnologies.com/asset/en-us/products/servers/industry-market/idrac_quick_sync.pdf), read 2026-12-30.
- With the app at the server one can "assign IP address and modify iDRAC password". Changes always need the server's user name and password. [OpenManage Mobile User's Guide](https://dl.dell.com/topicspdf/openmanage-mobile_Users-Guide6_en-us.pdf), read 2026-12-30.
- The R770 of today can be ordered with the left front panel that carries Quick Sync 2.0. The plain panel is what comes by default. [PowerEdge R770 Technical Guide](https://www.delltechnologies.com/asset/en-my/products/servers/technical-support/poweredge-r770-technical-guide.pdf), read 2026-12-30.
- Dell's support article lists the servers that take the module and gives no end of life for the app. [Dell KB 000176046, Support for Dell OpenManage Mobile](https://www.dell.com/support/kbdoc/en-pf/000176046/support-for-dell-emc-openmanage-mobile), read 2026-12-30.
- Without the radio there is a socket at the front of every PowerEdge server. A laptop and a USB cable there reach the small computer with no network, "as a replacement to traditional crash cart or KVM switch approaches". [Dell Info Hub, iDRAC10 Direct](https://www.dell.com/en-us/infohub/articles/idrac10-direct-usb-access-for-full-poweredge-server-control), read 2026-12-31.
- An address can be typed in at the server while it starts, or on the small display that some fronts have. In the setup program an address that the network hands out by itself is the default. Where a network does that, a new server can get one with nobody standing there. [Dell KB 000177212, How to configure iDRAC9 network settings](https://www.dell.com/support/kbdoc/en-us/000177212/idrac-user-guide), read 2026-12-31.

**Worked out from those**

- Each server is counted once, by the easiest way left to reach its small computer: over the network, else by phone, else with a cable. So the three always add to 20.

**Chosen for this example**

- The row of 20 servers, the night the network box fails, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec could not say whether the app works with the newest servers. Dell's article of July 2025 says that version 5.0 and later does, so the twin says so.
- A sixth step was added to the act: the same bad night in a hall whose owner has switched the radio off. The spec names that lock as the other cost and had no step for it.
- The setting for reading without a password is described and not drawn as open or closed. Dell's app guide says reading needs none unless the owner asks for one, and the iDRAC pages read do not name the default.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every server is counted once
- the rows are the story
- the radio carries nowhere before the button is pressed
- the phone speaks to the radio only when the lamp is on
- a phone that may only read gives no server an address
- without a network only servers with the radio are in reach of a phone

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
