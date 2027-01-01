# Dell Display and Peripheral Manager: passes your keyboard to the next computer over the network, and loses it when that computer has not started yet

- **Twin:** [`DellDisplayPeripheralManager/`](../DellDisplayPeripheralManager/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellUltraSharp52` switches one keyboard between four computers inside the monitor, over cables. `DellThinClient` brings a far computer's picture to the desk. Here no picture travels and no cable is switched. A program on one computer hands key presses to a program on another.

## The idea

Two computers on one desk, one keyboard. A box with a switch does it with wires, and to the second computer it looks as if the keyboard had been plugged in. This program does it without the box. You push the mouse over the edge of the screen, or press a key, and from then on what you type goes through the office network and a copy of the same program types it at the other end. Files can go the same way. It costs nothing and there is nothing to buy. The other end has to be awake enough to run a program, though. While that computer restarts and asks on a black screen for a key, there is nobody there to take the message.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Up to 4 computers form a group and share keyboard, mouse and files. The program must be on all of them, and they must be on the same network | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-au/000287285/dell-display-and-peripheral-manager-for-windows)) |
| Ports 5566 out, 5567 in, 5568 for files. Files travel encrypted. It works with supported Dell monitors | read from the same article |
| "Network KVM requires the PCs to be on the same network or connected via USB". A company can forbid it by policy | read from Dell, summarised ([product page](https://dell.com/ddm)) |
| After somebody signs out and in again, the link needed 20 to 30 seconds to come back. Dell calls it a delay in restarting the service, on the Mac, cured by an update | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-au/000223601/network-kvm-cli-command-line-cannot-auto-resume)) |
| Permission lapses after one year, and the group must then be set up again | read from an older Dell user's guide on a manuals site, summarised ([page 72](https://manualowl.com/m/Dell/P2425HE/Manual/731124?page=72)) |
| It cannot reach a computer in its firmware menu or before the system has loaded | inferred. The program is not running then |
| It does not work on the sign-in screen either | To check with Dell before building. The twin assumes that it doesn't |
| The program is a free download, and the change of computer is made with the mouse at the edge of the screen or with a key | from memory. Not found on the pages read |
| Each computer still needs its own way to a screen | inferred from the product page, which names keys, mouse and files |
| All seconds | illustrative, apart from the last 25, which are taken from the 20 to 30 above |

**Added up:** ten minutes are 600 seconds. Working before the restart 300, firmware question 120, loading and signing in 35, link coming back 25, working again 120. 300 + 120 + 35 + 25 + 120 = 600. The shared keyboard reaches the second computer for 420 of them and misses it for 180.

## The picture

- **On a screen:** [Dell's page](https://dell.com/ddm), [the picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/page/landing-page/ddpm/dell-ddpm-learn-manager-products-monitor-1600x900.png).

The address comes from Dell's page; the picture was not looked at. Pair the monitor and the window of the program. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A desk with one keyboard and two computers. **From the first computer a dotted line of single letters goes up through the office network and down into the second.** Inside each computer sits a small figure in the same uniform, one that reads and one that types. When the second computer restarts, **its figure is gone and the letters fall on the floor**. In a drawer lies an old keyboard with a cable. The switch box is drawn faintly at the side, with its solid wires. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `type`. **Ledger:** the 600 seconds of ten minutes: shared keyboard reaches the second computer, it does not, still to come. The total is 600 on every step.

| Step | What happens | Reaches / does not / to come |
|---|---|---|
| 1 | The group is set up, and the second computer is on | 0 / 0 / 600 |
| 2 | Five minutes of work on both, with a file sent across | 300 / 0 / 300 |
| 3 | An update restarts the second computer. It stops at a black screen: press a key to go on. The shared keyboard does nothing, and after two minutes the old one comes out of the drawer | 300 / 120 / 180 |
| 4 | The system loads, somebody signs in with the old keyboard, and the program comes back | 300 / 180 / 120 |
| 5 | Typing across again | 420 / 180 / 0 |

Step 3 makes the claim and shows the cost at once. A switch box would have reached the black screen, because it needs nobody at home. In exchange it needs a cable to every computer and a place on the desk.

## Components, builds and tour

- **Categories:** keyboard, sender, network, receiver, ports, permission, files, old keyboard, switch box for comparison.
- **Builds:** A desk with an office laptop and a test machine on the same network. A visitor's laptop on the guest network, which can't join the group at all.
- **Signature step:** `nobody-there-to-type`
- **Question:** You share a keyboard over the network. The second computer asks for a key before it starts. What do you do? A: press it on the shared keyboard. B: plug a keyboard into that computer. C: move the mouse over. Answer: B.

## Tests that only this twin has

- The three figures add to 600 on every step.
- A key press arrives only while the program runs at both ends and both are on the same network.
- The switch box reaches the computer on all steps on which it has power.
- No picture ever crosses the network in this twin.

## Open questions

- Does the sharing work on the Windows sign-in screen? The 35 seconds depend on it.
- One Dell article says that the Network KVM needs the internet, although the computers talk to each other in the house. For setting up only, or always?
- Which monitors are supported, and does it work with none of them attached?
