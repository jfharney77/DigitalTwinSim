# PowerEdge boot mode: one word in the settings decides whether a server finds its own system, which lies there untouched

- **Twin:** `DellServerBootMode` · **Family:** server · **Status:** proposed
- **Nearest twin:** The spec for `DellOneTimeBoot` is about the order in which a server looks. The spec for `DellStorageControllerMode` is about a setting that hides Windows' disk from Windows. The spec for `DellF1Prompt` has a server that waits. This one looks in the right place, in the wrong way.

## The idea

When a server is switched on, somebody has to find the operating system and wake it. There are two ways to do that, an old one and a new one. The old one reads the very first line on the disk and does what it says. The new one looks for a small room on the disk with a labelled door. A system is laid out for one of the two when it is installed, and from then on it can only be woken that way. In the server's settings there is a word that says which way it is to try. It was set once, years ago, and nobody has thought of it since. Then somebody tidies up. All servers get the same settings, and the modern word, as is right and proper. The next morning eight of twenty report that there is no system. People think of dead disks, of an attack, of the backup. But every byte is in its place. The server is standing in front of it and looking for a door where there is a line.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The setting Boot Mode has the values BIOS and UEFI, and UEFI is the default | read from Dell's manual for the R760, summarised ([page 61](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=61)), in a copy |
| "Switching the boot mode may prevent the system from booting if the operating system is not installed in the same boot mode" | quoted from the same manual |
| A system must be installed from the mode in which it is to run | read in the same manual |
| Some PowerEdge servers with AMD processors don't have the old mode at all | read from Dell, summarised ([article 000069383](https://www.dell.com/support/kbdoc/en-us/000069383/dell-poweredge-install-os-in-bios-or-uefi-mode-with-amd-epyc-7000-series-r6415-r7415-r7425)) |
| For PCs Dell writes: a system installed in the new mode comes back when the mode is set back, and one installed in the old mode must be installed again where only the new mode is supported | read from Dell, summarised ([article 000128655](https://www.dell.com/support/kbdoc/en-us/000128655)) |
| VMware's vSphere 8 drops the old mode for new kinds of server, and Dell advises moving to the new one | read from Dell, summarised ([article 000317135](https://www.dell.com/support/kbdoc/en-us/000317135/powerflex-bios-firmware-type-warning-legacy-boot-detected)) |
| 20 servers, 8 of them installed in the old way | illustrative |

**Added up:** 20 servers, 1 changed word each, 8 that don't start. Lost: 0 bytes. Setting the word back takes one restart for each of them.

## The picture

No address of a picture was seen. Use a drawing of a house with a bell and a side door. Do not copy anything.

## The map

Two houses, each with somebody asleep upstairs. **At the first there is a bell-pull beside the gate, and whoever pulls it wakes the sleeper.** **The second has no bell. There is a side door with a sign, and one has to go in and call.** In front of each stands a night porter with a card. **On the card there is a single word, and it says which of the two to look for.** In the morning somebody has given out new cards, and the same word is on all of them. **The porter at the first house walks round it three times, finds no side door and writes: nobody lives here.** Upstairs somebody is asleep, with all their things about them. In a drawer lie the old cards. Further back a row of new houses is being built, and not one of them has a gate with a bell. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-word-on-the-card`. **Ledger:** 20 servers: running, standing still with everything on their disks, installed anew. The total is 20 on every step.

| Step | What happens | Running / standing still / installed anew | What is lost |
|---|---|---|---|
| 1 | Twelve were installed the new way and eight the old way | 20 / 0 / 0 | nothing |
| 2 | All get the same settings with the new word, and restart | 12 / 8 / 0 | nothing |
| 3 | For the eight the word is set back | 20 / 0 / 0 | nothing |
| 4 | A year later their disks go into new servers that know only the new way | 12 / 8 / 0 | nothing |
| 5 | The eight are installed anew | 12 / 0 / 8 | what wasn't saved first |

Step 2 makes the claim: eight servers say that they have no system, and all eight have one. Step 3 is the way out, and it is so simple that the real danger lies before it. Somebody who believes the message installs anew, and then something is lost indeed. The cost of staying with the old way comes in step 4. It works until the day the next server doesn't offer it.

## Components, builds and tour

- **Categories:** porter, card, bell, side door, sleeper, drawer with old cards, new houses.
- **Builds:** Installed the old way. Installed the new way. A server that has only the new way.
- **Signature step:** `asleep-and-not-at-home`
- **Question:** After a change of settings a server reports that it finds no operating system. What should one check first? A: the backup. B: whether the boot mode is the one the system was installed in. C: whether the disks are dead. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- Changing the mode never changes a byte on a disk.
- A system starts only in the mode in which it was installed.
- A server that has only the new way never leaves step 4 without an installation.

## Open questions

- Some systems can be converted without being installed again, Windows among them. Dell's pages that were read don't mention it for servers. If it holds, step 5 has a gentler sister.
- Which PowerEdge servers sold today still have the old mode? The article names three older ones with AMD processors.
- What exactly does the server show in step 2? The wording matters, because people react to it.
- Do Dell's settings files change this word when they are copied from one server to another? The spec for `DellServerConfigurationProfile` is the place to look.
