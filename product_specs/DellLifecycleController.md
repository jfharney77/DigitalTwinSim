# Dell Lifecycle Controller: makes a new part behave like the dead one, and to do so makes it older

- **Twin:** [`DellLifecycleController/`](../DellLifecycleController/README.md) · **Family:** management · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeMX7000` keeps the addresses with the slot, so that a new sled is taken for the old one. Here it is a single card, and what it inherits is its settings and the version of its software. `DellIDRAC` shows the same chip starting up and does not get to repairs.

## The idea

A network card in a server dies. The repairer puts in a new one, and the lamp turns green. Usually the real work begins now, because the old card had two dozen settings that someone chose three years ago, and nobody remembers them. The Lifecycle Controller remembers. It is a small program on the server's mainboard, and it keeps a list of what is in the server and how it was set. At the next start it sees that the card is another one, and gives it the old one's settings. It also gives it the old one's software. That is how it is set when it comes from Dell, and there is a good reason for it: the server ran with this version yesterday. But the new card came with a newer one, perhaps with a repaired fault, and the repair is thrown away without a word. There is a switch for that. Someone has to know about it before the card breaks.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The feature is called Part Replacement. At the restart after a swap it gives the new part the firmware of the old one, or its settings, or both | read from Dell, summarised ([user's guide, part replacement](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/part-replacement-configuration?guid=guid-ee3f9926-4a02-4bc3-8f88-8942462ad2ee&lang=en-us)) |
| Three choices for the firmware: off, only upwards, or the same as the old part. The last is the default | read from Dell, summarised ([user's guide, the options](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/applying-firmware-and-configuration-updates-to-replaced-parts?guid=guid-05311261-e7fd-4792-870d-a7591cfda549&lang=en-us)) |
| Three choices for the settings: off, always, or only if the firmware matches. Always is the default | read on the same page |
| It works by itself only if the server takes stock at every start. If that is off, someone has to press F10 | read on the same page |
| Old and new part have to be recognised as the same part | read on the same page |
| It covers network cards, Fibre Channel cards, RAID controllers of the series 9 and 10, SAS controllers and the mainboard. For power supplies, only the firmware | read from Dell, summarised ([list of parts](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/supported-devices?guid=guid-f3515181-6a02-424e-bba5-0ea946495a32&lang=en-us)). Newer controllers are not on this list, and the guide is for iDRAC9 |
| On a RAID controller four things are left out: resetting its configuration, making its virtual disks again, its key, and its mode | read from Dell, summarised (first page) |
| It needs a licence | read on the first page, which does not say which one |
| 24 settings on the network card and 16 on the controller, four of them the ones that are left out | illustrative |

**Added up:** 24 and 16 are 40 settings. Of the controller's 16, twelve are carried over and four are not. So the machine does 36 of 40, and all of the four that remain are about the disks.

## The picture

No address of a picture was seen. The Lifecycle Controller has a screen of its own with a list on the left, and the choice stands under "Platform Restore". Draw it in simple lines, in the twin's own words, and say that it is a drawing. Do not copy anything.

## The map

An open server from above. **On the mainboard stands a small card index with one card for each part, and on every card are the settings and a version number.** To the right are the slots with the network card and the RAID controller, and behind it eight disks. **From the index a thin line runs to each part, and along it run small notes: twenty-four to one, twelve to the other.** **Four notes stay lying beside the controller, with a hand drawn next to them.** On each part is a label with its version. In front lies the box in which the new card came, and on it a higher number. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `swap`. **Ledger:** the 40 settings of two parts: as they were, as they come from the factory, waiting for a person. The total is 40 on every step.

| Step | What happens | As before / factory / by hand | Version on the network card |
|---|---|---|---|
| 1 | The server runs. The index has a note of everything | 40 / 0 / 0 | old |
| 2 | The network card is dead, and a new one is in the slot | 16 / 24 / 0 | newer |
| 3 | The server starts, compares and copies | 40 / 0 / 0 | old again |
| 4 | Months later the RAID controller is replaced and the server started | 36 / 0 / 4 | old |
| 5 | Someone who knows the disks puts the last four right | 40 / 0 / 0 | old |

Step 3 makes the claim: nobody has typed anything, and the card behaves like its predecessor. The last column of the same step is the cost. The version that was in the box is gone, and no lamp says so. Step 4 shows the second limit: where the data is, the machine leaves it to a person.

## Components, builds and tour

- **Categories:** mainboard, Lifecycle Controller, iDRAC, network card, RAID controller, disks, power supply, licence, settings, firmware.
- **Builds:** As it comes from Dell. Set to "only upwards", so that a newer version may stay. Without stock-taking at the start, where nothing happens until someone presses a key.
- **Signature step:** `the-new-one-turns-old`
- **Question:** A new network card came with newer firmware than the broken one had. Nobody changed any option. Which version runs after the restart? A: the newer. B: the old one. C: the newest from Dell's website. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- With "only upwards", the version on the card never goes down.
- With "settings only if the firmware matches" and the firmware option off, a card with another version keeps its factory settings.
- The four things about the disks are never done by the machine, under any option.

## Open questions

- Does it work the same way in servers with iDRAC10, and with RAID controllers of the series 11 to 13? The list that was read ends at 10.
- Which licence is it that is needed?
- Is the change of version written down anywhere that people look? The twin assumes that it is only in the server's own log.
