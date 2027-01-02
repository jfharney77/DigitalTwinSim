# PowerStore and PowerVault volume reservation: lets in only the hosts on a list, and lets in nobody when the list is gone and the lock has stayed

- **Twin:** `DellVolumeReservation` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellOneFSOplocks` lends a file to one person and rings them up. `DellPowerStore1200T` settles which of two sites gives way. `DellContainerStorageModules` asks the storage whether a silent server still writes. Here the storage itself keeps the door, for a whole volume, by a list that the servers write.

## The idea

Three servers work together and share one volume. If one of them goes wrong in the head, it must not write any more, and it can't be trusted to stop by itself. So the storage helps. The three write their names on a list at the door, and one of them turns the key. From then on, only those on the list may write. If one goes wrong, the other two strike out its name, and that is that. It may shout as it likes. This is a strong thing, just because it doesn't depend on the good will of the one who is shut out. But it has two parts, the list and the lock, and they are taken away one after the other. If in some rare case the list is emptied and the lock stays, then the rule still holds: only those on the list. There is nobody on the list. All data are there and whole, every cable is good, and the volume belongs to nobody. The way out is a command that breaks the lock, and whoever gives it has to be sure that nobody is standing behind the door.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With persistent reservations several hosts control among themselves who gets at a volume. A host must register before it can hold one | read in Dell's ME5 manual, summarised ([show volume-reservations](https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_cli/show-volume-reservations?guid=guid-949c9b7d-d8f7-40a0-95dd-eec8a2314c9f&lang=en-us)) |
| One of the kinds is called "Write Exclusive - Registrants Only": "Write commands are only allowed for registered hosts" | quoted from the same page |
| On PowerStore "a SCSI registration is cleared but the corresponding SCSI-3 reservation is left over" in rare cases | quoted from Dell, summarised ([article 000246358](https://www.dell.com/support/kbdoc/en-nr/000246358/powerstore-pre-upgrade-health-check-to-detect-a-stale-scsi-3-reservation-issue)) |
| There, an upgrade to 4.0.0.x could fail over it. A check before the upgrade finds it, and versions from 4.0.1.3 and 4.1.0 on have it repaired | read in the same article |
| The ME5 has a command that clears all registrations and frees the volume. It is meant for abnormal states, and "may allow unintended access" | quoted from the same manual, summarised ([release volume](https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_cli/release-volume?guid=guid-459478d5-8959-43f4-addf-b6053ae7b70a&lang=en-us)) |
| Before that, all hosts that can see the volume must be brought to rest | read on the same page |
| That a leftover lock keeps every host from writing | inferred from the rule. The PowerStore article names only the failed upgrade |
| Four servers, three of them in a cluster | illustrative |

**Added up:** Four servers can see the volume. With three on the list, one is turned away. With two on the list, two are. With none on it and the lock still shut, all four.

## The picture

No address of a picture was seen. Use a drawing of a storeroom door with a guest list. Do not copy anything.

## The map

A storeroom with a heavy door, and a doorkeeper who can read and doesn't think. **Beside the door hangs a board with names, and under it a large padlock.** Four people stand before it. Three have their names on the board, and go in and out with boxes. The fourth may look through the window. **One of the three has started to throw boxes about, and the other two are just striking out the name.** The doorkeeper holds out an arm. In the next picture it is evening. **The board has been wiped clean, and the padlock hangs there, shut.** **All four stand before the door, and the doorkeeper runs a finger down the empty board and shakes their head at each.** Through the window one sees that the shelves are in perfect order. In a glass case on the wall is a pair of bolt cutters with a label: first see that nobody is inside. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `a-lock-without-a-list`. **Ledger:** the four servers that can see the volume: may write, turned away. The total is 4 on every step.

| Step | What happens | May write / turned away | Names on the list |
|---|---|---|---|
| 1 | The volume is new. There is no list and no lock | 4 / 0 | 0 |
| 2 | Three servers form a cluster, sign in and turn the key | 3 / 1 | 3 |
| 3 | One of the three goes wrong, and the others strike it out | 2 / 2 | 2 |
| 4 | The cluster is taken down. The names go, and by mistake the lock stays | 0 / 4 | 0 |
| 5 | Somebody brings all four to rest and breaks the lock by command | 4 / 0 | 0 |

Step 4 makes the claim: nothing is broken, and nobody gets in. Steps 1 and 4 have the same empty list, and the opposite result. An empty list without a lock means everybody, and an empty list with one means nobody. Step 5 costs more than it seems to. The command doesn't ask who is right, and for a moment the thing that protected the data from a server gone wrong is gone. If the struck-out server from step 3 is still running somewhere, it is let in with the others.

## Components, builds and tour

- **Categories:** door, doorkeeper, board, name, padlock, window, shelf, bolt cutters.
- **Builds:** A cluster that is taken down in order. A server that is struck out. A lock left over. The command given with a server still running.
- **Signature step:** `nobody-on-the-list-and-locked`
- **Question:** A volume is reserved for the hosts on its list, and the list is empty. Who may write? A: everybody. B: nobody. C: the host that came first. Answer: B.

## Tests that only this twin has

- The two figures add to 4 on every step.
- A server that is struck out can't put itself back while the others hold the key.
- An empty list gives opposite results with a lock and without one.
- The data on the volume don't change on any step.

## Open questions

- Does a leftover lock on PowerStore really keep hosts from writing, or is it only a stumbling block for the upgrade? That decides step 4, and Dell's article tells only of the upgrade. If it is the second, the twin should be told for the ME5 or dropped.
- Can a struck-out server sign in again by itself? By the standard it may register anew unless the cluster's software prevents it, from memory. The second test needs an answer.
- On PowerStore the way out is a call to support. Is there a command as on the ME5? None was read.
- The names of the kinds are hard for a beginner. The page should use one of them and leave the other five in the glossary.
