# PowerEdge Secure Boot with its own policy: stops at its own RAID card after an update, because the list of stamps wasn't updated with it

- **Twin:** `DellCardFirmwareTrust` · **Family:** server · **Status:** proposed
- **Nearest twin:** The spec for `DellSecureBootCertificate` has PCs whose stamps ran out and that went on starting. `DellRepositoryManager` packs updates that fit. The spec for `DellF1Prompt` has a server that waits for a key. Here two updates were both right and came in the right order, and the second one was still turned away at the door.

## The idea

When a server starts, it lets each of its cards say a few words, and before that it looks at their papers. Is there a stamp on it that I know? For that it has a list. The list has been short for years, and it was enough. Now there is a new stamp, from 2023, and new programs for cards carry it. That is why an update of the server first enters the new stamp in the list, and only then does one load the new program onto the card. That is how it was meant. But some servers have been set to a policy of their own, for instance a narrower one for VMware. With these the update passes over the list. It doesn't want to change what somebody has chosen. It says so nowhere that anybody would look. Weeks later the RAID card gets its new program, with the new stamp. At the next start it holds out its papers, and the server says: I don't know that one. Behind the card are all the disks. And everybody involved has kept to the rules.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The server stops at the start with "UEFI0072 Unable to load the firmware from RAID Controller in SL 3 because of the Secure Boot policy." | quoted from Dell, summarised ([article 000510643](https://www.dell.com/support/kbdoc/en-us/000510643/poweredge-uefi0072-error-after-component-firmware-update-with-secure-boot-enabled)) |
| At a BIOS update Microsoft's stamp of 2023 for cards may not be entered if the policy isn't "Standard" | read in the same article |
| An example is a program for the PERC H965i that needs this stamp | read in the same article |
| The way round it: set the policy to "Standard" for a while, start, and set it back. Or put the older program back on the card | read in the same article |
| For servers of the 16th generation BIOS 2.12.2 solves it. For the 15th there was no solution when the article was read | read in the same article |
| In a forum somebody had the same message with a network card on 12 servers. "Standard" didn't help there. They turned off the card's program for the start | read in Dell's forum, summarised ([conversation](https://www.dell.com/community/en/conversations/rack-servers/secure-boot-error-after-nic-firmware-upgrade/6a91c09194c8da5f7df1e530)) |
| 12 servers in a cluster, updated three at a time | illustrative |

**Added up:** 12 servers in groups of three are four groups. If one stops after the first group, 9 are still running with the old program and 3 stand still. If all had been restarted in one night, it would have been 12.

## The picture

No address of a picture was seen. Use a drawing of a doorkeeper with a list and a guest with new papers. Do not copy anything.

## The map

A house with twelve windows, and behind each a small workshop. At the entrance stands a doorkeeper with a list on a board. On the list three stamps are drawn, all of them old. **Before the doorkeeper stands someone who has worked in the house for years, in the same coat as always, with a new pass in their hand. On it is a star, and there is no star on the list.** **The worker carries the key to the cellar, and in the cellar are all the shelves.** Above, in three windows the light has gone out. **Farther back one sees how it came to this: a messenger with a new list stands before a door with the sign "own rules, please don't change", and puts the list down beside it on the floor.** There it is still lying, with dust on it. On a board hang two orders, one under the other, and both have a tick. **A second sign, "ordinary rules", is hung over the first for a moment, and a hand draws the star.** Then the first is there again, and beside it the star has stayed. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `new-pass-old-list`. **Ledger:** 12 servers: running with the old card program, running with the new one, standing still. The total is 12 on every step.

| Step | What happens | Old / new / standing | Star on the list? |
|---|---|---|---|
| 1 | All are running, with a policy of their own | 12 / 0 / 0 | no |
| 2 | The BIOS is updated. The list is passed over | 12 / 0 / 0 | no |
| 3 | Three cards get the new program, and the servers restart | 9 / 0 / 3 | no |
| 4 | These three: policy to "Standard", restart, and back again | 9 / 3 / 0 | on three |
| 5 | The same for the rest first, and only then their cards | 0 / 12 / 0 | on all |

Step 2 makes the claim: here it goes wrong, and here everything is green. The update reports success, the server restarts well, and there is no gap to be seen between what was done and what was left out. Only step 3 shows it, perhaps a month later, and then suspicion falls on the card, since it was the last to be touched. What saves the evening is the number three. Who goes on in small groups loses a quarter of the house and not the whole. And it is right that an update doesn't simply change a policy of one's own. But it ought to say so aloud. In step 4 the protection is a little wider for one restart than somebody wanted it. That is the price, and one should turn it back.

## Components, builds and tour

- **Categories:** doorkeeper, list, stamps, worker with a new pass, cellar key, messenger, sign, windows.
- **Builds:** Policy "Standard". A policy of its own. All twelve in one night. The older program put back. The BIOS in which it is solved.
- **Signature step:** `success-with-something-left-out`
- **Question:** After an update of its RAID card a server stops at the start and says that it may not load the card's program. What is the likely reason? A: the card is broken. B: the server's list of trusted stamps doesn't have the new one. C: the disks are full. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- With the policy "Standard" no server ever stands still.
- A server stops only if its card is new and its list is old.
- After step 4 the server's own policy is the same as in step 1, and the star is there.

## Open questions

- Does the log really say nothing in step 2? It is told here that nobody notices. The article doesn't mention a warning, and that isn't the same.
- Does the server stop altogether, or can it go on with a key? With the network card in the forum it went on after F1. With a RAID card the disks would be missing.
- Is there a solution for the 15th generation by now? It should be looked up before building.
- In the forum the article's cure didn't work. So there may be a second cause with the same message, and the page shouldn't promise too much.
