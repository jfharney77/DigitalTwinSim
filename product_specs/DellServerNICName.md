# PowerEdge network port names: carry the slot in them, so a card that is moved comes up sound and nameless, and the next card in its old slot gets its settings

- **Twin:** `DellServerNICName` · **Family:** server · **Status:** proposed
- **Nearest twin:** In `DellPowerEdgeMX7000` the identity stays with the slot on purpose, and a new sled takes over. `DellLifecycleController` gives a new card the old one's settings. The spec for `DellSlotBifurcation` is about sharing one slot. This one is about a system that takes a place for a name.

## The idea

A server with Linux has several network ports, and each needs a name, so that one can say which address belongs to which. In earlier times they were simply counted, and now and then they were counted in another order after a restart. So the names were made from the place. A card in slot 2 is called ens2f0 for its first port, and that holds as long as it sits in slot 2. Now somebody opens the server, because a larger card has to go in, and moves the small one over to slot 3. Everything fits, all lights are green, and after the start the storage is gone. The port has a new name, ens3f0, and for that there are no settings. The old settings are still there, and they belong to ens2f0. And there is an ens2f0 again. It is the new card. It takes the address, the network and everything else that was written for the other one, and it uses them on another cable. So nothing reports that something is missing. Something answers to the right name and is the wrong port.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| For a card in slot 2 Linux has used p2p1, enp94s0f0 or ens2f0, depending on the release. The last is the one in Red Hat 8 | read from Dell, summarised ([article 000138256](https://www.dell.com/support/kbdoc/en-in/000138256/enhanced-systemd-naming-scheme-in-rhel-8)) |
| On most PowerEdge servers the names of cards in slots begin with "ens". On the R940 they began with "enp", because its BIOS gave no slot numbers. A newer BIOS changes that, and the names with it | read from Dell, summarised ([article 000223450](https://www.dell.com/support/kbdoc/en-us/000223450/R940-PCIe-Network-Interface-Naming-Issue-in-Ubuntu-20-04-and-RHEL-8-x)) |
| On an R740 two ports were renamed after a BIOS update, from enp59s0f0 to p1p1 and from enp59s0f1 to p1p2, while they were part of a pair | read from Red Hat, summarised ([solution 6978269](https://access.redhat.com/solutions/6978269)) |
| One can also give a port a name of one's own | read in the table of contents of Red Hat's guide for release 9. The text itself wasn't reached ([chapter 1](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/configuring_and_managing_networking/consistent-network-interface-device-naming_configuring-and-managing-networking)) |
| That such a name can hang on the number which is burnt into every port | from memory |
| That settings belong to a name and not to a card | from memory. It is the usual way, and it can be done otherwise |
| Two ports on the board, two on the old card, two on the new one | illustrative |

**Added up:** two ports on the board keep their names. Two on the moved card get new ones. Two on the new card get the old ones. So 2 of 6 are right, and 4 have none or the wrong settings, though not one of the 6 is broken.

## The picture

No address of a picture was seen. Use a drawing of a row of houses with name plates on the doors. Do not copy anything.

## The map

A row of houses with numbers. **On each door there is a plate, and on it stands only the number of the house and no name of a person.** Somebody carries their furniture from number 2 to number 3. **Somebody else moves into number 2 with a suitcase, and on the floor behind the door lies the post of the one who has just left.** They open it and do what it says. **At number 3 the letterbox is empty, and a lamp burns in the window.** At the end of the row stand two small houses that have always been there, and nothing has changed for them. Above the roofs a cable leads from each house into a different street. On the ground in front lies a small plate that hasn't been screwed on yet, and on it there is a real name. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-plate-stays-the-tenant-moves`. **Ledger:** six network ports: right settings, none or the wrong ones, not there yet. The total is 6 on every step.

| Step | What happens | Right / none or wrong / not there yet | What the server reports |
|---|---|---|---|
| 1 | Two ports on the board and two on a card in slot 2 | 4 / 0 / 2 | all well |
| 2 | The card moves to slot 3 | 2 / 2 / 2 | two ports without settings |
| 3 | A new card goes into slot 2 | 2 / 4 / 0 | ens2f0 is up and has its address |
| 4 | The settings are written anew for the new names | 6 / 0 / 0 | all well |
| 5 | Each port gets a name of its own, and the cards change places once more | 6 / 0 / 0 | all well |

Step 3 makes the claim: the report looks better than in step 2, and it is worse. What was missing before is now there and false. Names from the place have a good side that one shouldn't forget. If a card dies and the same kind goes into the same slot, it has the old name and the old settings, and nothing needs doing. The names in step 5 lose just that. They hang on one card, and when it is replaced somebody has to write the new number down.

## Components, builds and tour

- **Categories:** house, plate, tenant, post, empty letterbox, street, plate with a real name.
- **Builds:** Names from the slot. Names from the board's wiring, as on the older R940. Names tied to the port's own number. A dead card replaced in the same slot.
- **Signature step:** `the-new-tenant-opens-the-post`
- **Question:** A network card was moved to another slot, and a new one was put in its place. Now the server reaches the wrong network. Why? A: the new card took over the name and the settings of the old one. B: the slot is faulty. C: the cards disturb each other. Answer: A.

## Tests that only this twin has

- The three figures add to 6 on every step.
- No port is broken on any step.
- A port on the board never changes its name when a card is moved.
- With names from the slot, a card of the same kind in the same slot has the same name.

## Open questions

- Does the new card really get the same names? Only if its ports are counted in the same way. It should be tried with two cards of different makers.
- How does Windows do it? From memory it makes a new connection for a moved card and keeps the old one hidden. That would be a different trace.
- What do today's Linux releases do on the newest servers? Dell's articles go up to Red Hat 8.
- Does one of Dell's tools show the slot beside the name, so that the mix-up is seen? The iDRAC lists cards by slot, and nothing was read about the names in the system.
