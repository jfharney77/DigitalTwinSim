# SmartFabric Services: does 99 of 100 network settings by itself, and in return takes away the keyboard for the last one

- **Twin:** [`DellSmartFabricServices/`](../DellSmartFabricServices/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSmartFabricManager` checks a plan and then pushes it to switches with another operating system. The spec for `DellEnterpriseSONiC` is about the choice of that system. Here the switches run Dell's own OS10, need no separate manager, and agree among themselves. The twin asks what that costs.

## The idea

Two switches and a rack of servers need some hundreds of small settings: which port belongs to whom, which networks may pass, how the two switches back each other up. A person can type them in a day, and will get one wrong. These switches can do it alone. Somebody gives one command on each, and from then on they find each other, notice which server hangs on which port and set everything as Dell intends. A new server is plugged in and works. The price shows on the day when somebody wants something that isn't provided for. The usual commands no longer do anything, because in this mode only a short list of them is allowed. One can switch the mode off. Then one has all commands again, and an empty switch.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It sets up "over 99%" of the steps for the switches of a rack by itself, and one step is left per switch | read from Dell, summarised ([solution brief](https://www.delltechnologies.com/asset/en-ye/products/converged-infrastructure/briefs-summaries/dell_emc_solution_brief_smartfabric_for_vxrail.pdf), copyright 2024). It is a claim for use with VxRail |
| New VxRail machines are recognised and put into the right networks | read from Dell, summarised ([user guide 10.5.5](https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/sfs-overview?guid=guid-8de811c6-eedb-43f6-9965-3bc365152215&lang=en-us)) |
| It starts with one rack and can grow to several | read from the same guide |
| An older form could only do one rack, and whoever began with it stays in it. It ended with version 10.5.0.5 | read from the same guide |
| In this mode only "some CLI commands are supported": names, clocks, users, logs, looking things up and a few more | read from Dell, summarised ([list of commands](https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/supported-os10-cli-commands-in-smartfabric-mode?guid=guid-ca73a685-a755-4df5-a022-1b2c7c6b4b48&lang=en-us)) |
| Going back to ordinary mode restarts the switch and deletes its settings | from memory. To check with Dell before building |
| 500 settings for one rack | illustrative |

**Added up:** 99% of 500 are 495, and 5 are left for a person. If 5 of the 495 don't suit a special device, there is no way to change them by hand: 490 + 5 + 5 = 500.

## The picture

The product is a part of a switch's software, and no picture address was seen. Show the live drawing of two switches talking to each other, and say that it is drawn. Do not copy anything.

## The map

Two switches at the top and a rack of eight servers below, with cables between them. **On each switch lies a hand that turns five hundred small screws by itself. Next to it hangs a keyboard behind glass, and only a few of its keys stick out through holes.** From switch to switch a thin line, on which they tell each other what they see. At the side stands a ninth device, an old one, and its plug has another shape. **On the glass is a red lever with a label: everything back to zero.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fabric`. **Ledger:** the 500 settings of the rack: made by the switches, typed by a person, wanted and not possible. The total is 500 on every step.

| Step | What happens | By itself / typed / not possible | Typed today |
|---|---|---|---|
| 1 | Two switches in ordinary mode, set up by hand | 0 / 500 / 0 | 500 |
| 2 | The same rack in the new mode | 495 / 5 / 0 | 5 |
| 3 | A broken server is replaced by a new one. The switches notice it and set its ports | 495 / 5 / 0 | 0 |
| 4 | An old device needs 5 settings to be different, and none is on the short list | 490 / 5 / 5 | 0 |
| 5 | Somebody pulls the lever, to have all commands again | 0 / 500 / 0 | 500 |

Step 3 makes the claim: a server changed and nothing typed. Step 5 is the cost of step 4. For five settings all five hundred are typed again. Many would rather buy a small switch for the old device.

## Components, builds and tour

- **Categories:** switches, mode, settings, networks, ports, servers that are recognised, short list of commands, old device, backup, lever.
- **Builds:** Three racks full of VxRail and nothing else. A grown network with a telephone system from 2009, which should stay in ordinary mode.
- **Signature step:** `nothing-typed-today`
- **Question:** Your switches set themselves, and one old device needs something special that isn't on the list. What is the smallest change? A: turn the mode off. B: give the device a switch of its own. C: type the command anyway. Answer: B.

## Tests that only this twin has

- The three figures add to 500 on every step.
- In the new mode no command outside the list changes a setting.
- Replacing a server by an equal one never needs typing.
- After the lever no setting made by the switches is left.

## Open questions

- What exactly is left when the mode is turned off? The page on it could not be opened.
- Is it still being developed? VxRail and Dell's newer switches with SONiC may be leaving it behind. No end date was found.
- Does the 99% hold without VxRail? The brief speaks of VxRail alone.
