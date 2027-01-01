# Dell Wake-on-LAN: calls a sleeping computer over the network, and the setting that lets it sleep best also puts its ear to sleep

- **Twin:** [`DellWakeOnLAN/`](../DellWakeOnLAN/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** The spec for `DellAutoOnTime` has a clock inside the computer that wakes it. `DellPro14Premium` reaches a laptop by its management chip. This one has neither a clock nor a chip of that kind, only an ear, and somebody outside who calls.

## The idea

At two in the morning 500 computers are to get an update, and they are off. A computer that is off isn't quite off. If it has power, its network card listens, and it listens for one thing only, a message in which its own number stands. When that comes, it presses the power button from within. It is an old and very simple trick. For it to work, a small part has to stay awake all night, and that costs a little power. So the makers gave the computer a second setting, a deep sleep, in which this part sleeps too. It is reasonable, it saves something, and on paper the two settings have nothing to do with each other. One is called "wake by network" and the other "deep sleep", and they stand in the same menu a few lines apart. Both can be switched on. Then the computer has been told to listen and has had its ears stopped, and it doesn't say so to anybody.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It works from sleep, from hibernation and when the computer has been shut down, depending on the model. It needs mains power and doesn't work on battery | read from Dell, summarised ([article 000129137](https://www.dell.com/support/kbdoc/en-us/000129137/wake-on-lan-wol-troubleshooting-best-practices)) |
| Deep sleep must be switched off in the BIOS where there is such a setting, since it can turn off the network card | read in the same article |
| Windows's fast start must be switched off too | read in the same article |
| A way to check: the light at the network socket stays on when the computer is off | read in the same article |
| A call to one address may not be passed on by the switch. Dell advises calling the whole subnet | read in the same article |
| The number in the call must be that of the wired card | read in the same article |
| The old WD15 dock woke a computer only from sleep until a firmware update, and the DA200 adapter never could do more | read from Dell, summarised ([article 000144618](https://www.dell.com/support/kbdoc/en-us/000144618/no-wake-on-lan-with-usb-type-c-dock?lang=en)) |
| The opposite happens too. Some docks woke a laptop from hibernation although it was switched off in the BIOS and in Windows. A third setting was to blame | read from Dell, summarised ([article 000210472](https://www.dell.com/support/kbdoc/en-us/000210472/dock-wakes-up-laptop-from-hibernate-even-with-bios-wake-on-lan-and-operating-system-wake-up-on-magic-packet-disabled)) |
| What deep sleep saves, in watts | not known |
| 500 desktops, 300 in one subnet and 200 in another | illustrative |

**Added up:** For one computer to wake, five things must be right at once: power, the setting for waking, no deep sleep, no fast start, and a call that gets there. If each is right on 95% of the computers and they don't depend on each other, 77% wake, and 113 of the 500 stay dark.

## The picture

No address of a picture was seen. Use a drawing of a row of dark houses with one lit window each. Do not copy anything.

## The map

A street at night with 500 small houses, all of them dark, in two quarters with a gate between them. **In each house a single small window is lit. Behind it sits somebody with an ear to the wall.** On a hill stands a person with a megaphone and calls numbers. **When a house hears its own number, all its windows light up.** **In some houses the small window is dark as well. There the call goes past, and nothing in the street shows that it wasn't heard.** The gate between the quarters is shut to a call with one name on it and open to a call to all. **On the wall of each house are two switches, "listen" and "sleep deeply", side by side, and both can be up.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-in-the-morning`. **Ledger:** 500 computers: awake, called and deaf, never called. The total is 500 on every step.

| Step | What happens | Awake / deaf / never called | Lights at the network socket |
|---|---|---|---|
| 1 | "Listen" is on everywhere, and so is deep sleep | 0 / 300 / 200 | 0 |
| 2 | Deep sleep is switched off | 300 / 0 / 200 | 500 |
| 3 | The call goes to both subnets | 500 / 0 / 0 | 500 |
| 4 | 100 are replaced by new ones that sleep deeply | 400 / 100 / 0 | 400 |
| 5 | Someone unplugs 40 of the old ones at the weekend | 360 / 140 / 0 | 360 |

Step 1 makes the claim: every computer has been told to listen, and not one hears. Step 4 is the cost, for the setting is in each machine and leaves with it. The last column is the only thing that a person could have seen the evening before.

## Components, builds and tour

- **Categories:** computer, small window, "listen", "sleep deeply", caller, gate, socket light, dock.
- **Builds:** Everything right. Both switches up. A laptop that hangs on a dock.
- **Signature step:** `told-to-listen-and-deaf`
- **Question:** A computer won't wake. You stand beside it, it is off, and you may look at one thing. Which? A: the light at the network socket. B: the screen. C: the fan. Answer: A.

## Tests that only this twin has

- The three figures add to 500 on every step.
- With deep sleep on, no call wakes anything, however "listen" stands.
- A dark socket light always means a deaf computer.
- Without mains power nobody wakes.

## Open questions

- How does deep sleep stand on a new Dell desktop? Step 4 assumes that it is on. It has to be looked up for a model of today.
- What does it save? If it is a fraction of a watt, the visitor should see how little is at stake on the one side and how much on the other.
- Does a current BIOS warn if both are on? Dell's article tells people to switch one off, which suggests that it doesn't.
