# iDRAC pending settings: wait for the next restart like a sealed letter, and until then no second one is accepted

- **Twin:** `DellIDRACPendingSettings` · **Family:** management · **Status:** proposed
- **Nearest twin:** `DellOpenManageEnterprise` plans updates for a whole fleet and has a window for them. `DellIDRACLockdown` refuses every change until a lock is taken off. `DellServerConfigurationProfile` applies a whole file of settings. Here one harmless change, waiting its turn, stands in the way of the next.

## The idea

Some settings of a server can only change while it starts. So when somebody changes one from afar, the server's management chip writes the wish down, closes it like a letter and keeps it for the next restart. The person reads that it has been done, and goes home. The server works on as before, because it isn't going to restart. Servers don't, for months. Three weeks later a colleague wants to change something else. The chip refuses: the values are already committed, and no other can be set. The colleague looks at the server and finds the old settings. They look for whoever is changing something, and nobody is. What stands in the way is a letter that somebody else sealed and forgot. Now there is a choice. They can restart a server that forty people are using, or they can throw the letter away, and first find out what was in it.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Pending configuration values are already committed, unable to perform another set operation." The message has the number SYS011 | read in Dell's forum, summarised ([thread](https://dell.com/community/en/conversations/poweredge-hardware-general/dell-idrac-9-is-giving-me-a-warning/662a7acd904e1b4e08bc318f)) |
| The chip's own advice is: "Wait for the scheduled job to complete or delete the configuration jobs before attempting more set attribute operations." | read in a bug report at Red Hat, summarised ([report](https://bugzilla.redhat.com/show_bug.cgi?id=1917751)) |
| Jobs wait in a queue. A command deletes one of them by its number, and another clears them all | read from Dell, summarised ([article 000134563](https://www.dell.com/support/kbdoc/en-us/000134563)) |
| After clearing by force one should wait 120 seconds, because the chip can't take on other jobs, and then restart the chip | read from Dell, summarised ([article 000206353](https://www.dell.com/support/kbdoc/en-us/000206353)) |
| In both of the two reports somebody met the message although the queue looked empty to them | read in the forum thread and in the bug report |
| Settings of the start-up program take effect at a restart. They are first collected and then sealed as a job | from memory, and it fits the messages |
| Eight settings, five in the first letter and three in the second | illustrative |

**Added up:** 5 and 3 are 8 settings. Sent one after the other they need two restarts. Put into one letter they need one.

## The picture

No address of a picture was seen. Use a drawing of a letter box at a door that is opened only at a change of shift. Do not copy anything.

## The map

A workshop behind a closed door, and everything in it is running. Beside the door is a letter box with room for a single envelope. **In the box lies a sealed envelope, and it will be opened when the workshop next stops and not before.** On the wall in the workshop hangs a board with eight switches, and all of them still stand as they did. **Before the door is a second person with another envelope, and the flap of the box is locked from the inside.** On the flap a small sign says that something has been committed. It doesn't say by whom or when. Above the door is a counter of the days since the last stop, and it shows a large number. To the side stands a bin with a lid, for the envelope that somebody decides to throw away. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-letter-at-a-time`. **Ledger:** the 8 settings that two people want to change: in effect, sealed and waiting, not accepted. The total is 8 on every step.

| Step | What happens | In effect / sealed / not accepted | Restarts so far |
|---|---|---|---|
| 1 | Two people have plans for the server, and nothing has been sent | 0 / 0 / 8 | 0 |
| 2 | The first sends five settings. They are taken and sealed, and the server runs on | 0 / 5 / 3 | 0 |
| 3 | Three weeks later the second wants to send three and is refused | 0 / 5 / 3 | 0 |
| 4 | They talk. The first letter is deleted, and one with all eight is sealed | 0 / 8 / 0 | 0 |
| 5 | On Sunday night the server restarts once | 8 / 0 / 0 | 1 |

Step 3 makes the claim: nothing has gone wrong and nothing has changed, and still nobody can change anything. A change that is accepted and not yet in effect is invisible from the one side and a wall from the other. Step 4 costs a conversation, and that is the good way. The quick way is the command that clears everything, and then an update that somebody had planned for Sunday may be gone with it. To restart at once works too, and the forty people on the server pay for that.

## Components, builds and tour

- **Categories:** workshop, door, letter box, envelope, board, counter of days, bin.
- **Builds:** One person and one restart. Two people and a forgotten letter. Everything cleared by force. A restart planned together with the change.
- **Signature step:** `the-letter-is-already-sealed`
- **Question:** A server's settings are unchanged, nobody is working on it, and a new change is refused as "already committed". What is in the way? A: a broken management chip. B: an earlier change that waits for a restart. C: a missing licence. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- Nothing comes into effect without a restart.
- While a letter is sealed, no other is accepted.
- Deleting a letter leaves every setting as it was.

## Open questions

- Does a sealed change to the start-up settings also hold up changes to the disk controller or a network card, or does each part have a letter box of its own? By memory each has its own, and the twin then needs several boxes.
- In the two reports the queue looked empty. Was a job hidden, or did the chip remember one that was gone? Dell's answer, to clear and restart the chip, fits both.
- Does the newest chip, iDRAC10, still behave this way? The articles name the seventh to the ninth.
- Does the chip show what is in a sealed letter and who sent it? That would spare most of the trouble, and it wasn't checked.
