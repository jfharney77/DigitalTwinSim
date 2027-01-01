# DellDisplayPeripheralManager

A twin of Display and Peripheral Manager. Its one idea: **A free program that passes one keyboard to a second computer over the office network: it works while a copy runs at the other end, and is gone while that computer restarts and waits for a key.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDisplayPeripheralManager.md`](../product_specs/DellDisplayPeripheralManager.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDisplayPeripheralManager        # backend :8286, frontend :5459
```

Trace endpoint: `GET /api/type` (7 steps, the last 5 of them the act, `type`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-there-to-type` (`#tour/nobody-there-to-type`); the beat before it, `five-good-minutes`, carries the question.

## The act

Ten minutes at the desk, in seconds. The rows add to the last column on every step.

| Step | Label | The keyboard reaches it | It does not | Still to come | Ten minutes |
|---|---|---|---|---|---|
| 2 | The group is ready | 0 | 0 | 600 | 600 |
| 3 | Typing across | 300 | 0 | 300 | 600 |
| 4 | Nobody there to type | 300 | 120 | 180 | 600 |
| 5 | Back, with the old keyboard | 300 | 180 | 120 | 600 |
| 6 | Typing across again | 420 | 180 | 0 | 600 |

Under the map the reader sets "Shared by" (2 choices) and "The second computer is on" (2 choices) and "After five minutes" (4 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "A free Windows application." Up to 4 computers form a group. The program has to be on every one of them, and they have to be on the same network. "Internet is required for downloads, updates, and Network KVM." Files travel encrypted. [Dell support, Display and Peripheral Manager for Windows](https://www.dell.com/support/kbdoc/en-au/000287285/dell-display-and-peripheral-manager-for-windows), read 2026-12-30.
- "Network KVM requires the PCs to be on the same network or connected via USB." A company can forbid it. [Dell Display and Peripheral Manager](https://dell.com/ddm), read 2026-12-30.
- "Works on supported monitors only." Control changes hands when the mouse pointer is moved across to the other computer's screen. The article is the one for the Mac. [Dell support, Display and Peripheral Manager for macOS](https://www.dell.com/support/kbdoc/en-us/000201067/dell-display-and-peripheral-manager), read 2026-12-30.
- On each computer a service of the program passes the keys and the mouse on, through ports 5566 and 5567, with 5568 for files. The computers are introduced to each other with a PIN. The permission runs out after a year. [Dell Display and Peripheral Manager, Security Configuration Guide](https://www.dell.com/support/manuals/en-us/dell-display-peripheral-manager/ddpmsecurityconfigurationguide/product-and-subsystem-security?guid=guid-5101b88c-d043-4456-8d74-12ff6c81f11a&lang=en-us), read 2026-12-30.
- After somebody signed out and in again, the link took 20 to 30 seconds to come back, because the service had to restart. That was on the Mac, and an update cured it. [Dell support, Network KVM cannot resume by itself](https://www.dell.com/support/kbdoc/en-au/000223601/network-kvm-cli-command-line-cannot-auto-resume), read 2026-12-30.

**Read elsewhere**

- "To enhance security, Network KVM expires the access files every year." [Dell P2425HE user's guide, page 72, on a manuals site](https://manualowl.com/m/Dell/P2425HE/Manual/731124?page=72), read 2026-12-30.

**Worked out from those**

- The service runs inside the operating system. While a computer is still asking a question on a black screen, before that system has loaded, there is no service to receive a key. No page of Dell's says this in words.
- 300 + 120 + 35 + 25 + 120 = 600 seconds. The shared keyboard reaches the second computer for 420 of them and misses it for 180.

**Chosen for this example**

- Dell's pages don't say whether the shared keyboard works on the sign-in screen. The twin assumes that it doesn't, which is worth 35 seconds here.
- All times. The 25 seconds until the link is back are the middle of Dell's 20 to 30, from an older version. Also the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A strip at the top shows the ten minutes twice, once for the program and once for a switch box, so the difference can be seen at a glance.
- The spec said without a source that the program is free and that the mouse changes computers at the edge of the screen. Dell's articles say both, the second one for the Mac.
- The spec asked whether the internet is always needed. Dell's article names Network KVM among the things that need it, without saying when.
- Still open: whether it works on the Windows sign-in screen, and which monitors are supported. The twin says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the three figures add to 600 at every second
- a key arrives only with both programs and one network
- the switch box reaches the computer on every step
- while the question stands the key gets lost
- no picture crosses the network

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
