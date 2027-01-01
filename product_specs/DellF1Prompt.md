# PowerEdge F1/F2 prompt: holds a server at the door over a small fault until somebody presses a key, even at 2 AM with nobody there

- **Twin:** `DellF1Prompt` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR770` checks its firmware and then starts. The spec for `DellCoinCell` is about a clock that has lost the time, where newer servers write a line in the log instead of asking. The spec for `DellAutoOnTime` starts PCs with nobody there. This one is about a server that could start and doesn't, because it wants to be asked.

## The idea

A server is restarted at night because of an update. While it starts it looks itself over, and finds something. Perhaps it is only a port that is switched on in the settings and has nothing on it. It writes on the screen: F1 to go on, F2 for the settings. That is polite, and from the days when somebody sat before it. Now it stands in a dark room with no screen and no keyboard, and it waits. It isn't broken. It would run at once if anyone pressed a key. In the morning people call it an outage. One can switch the question off, and then it never waits again. It writes the fault in its log and starts. But then it also starts when the fault was a real one, and it says so only to those who read the log. The question costs a night, and the silence costs that nobody asks.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With the setting on, the server stops at the start if it finds an error, and waits for F1 to go on or F2 for the settings | read from Dell, summarised ([article 000153098](https://www.dell.com/support/kbdoc/en-in/000153098/poweredge-servers-disable-the-f1-f2-prompt-error-function)) |
| It is found under System BIOS, Miscellaneous Settings. Faults of the keyboard belong to it too | read in the same article |
| With it off, the server "will not stop if an error occurs during POST". Critical errors are in the system event log | read in the same article |
| It is on by default | read in a copy of a Dell manual, summarised ([SD7000-S manual](https://manualslib.com/manual/1259733/Dell-Sd7000-S.html?page=45)). The article doesn't name the default |
| A usual reason is a port that is switched on with nothing on it, or the other way round | read in Dell's forum, summarised ([thread of 2016](https://www.dell.com/community/PowerEdge-Hardware-General/F1-Errors/td-p/4784022)) |
| No list of all the reasons was found in that thread. Someone had asked for one | read in the same thread |
| The key can also be pressed from afar, through the iDRAC's console | from memory |
| That a server with a bad memory module goes on with less memory | from memory |
| The night of ten hours, the restart of eight minutes and all the times | illustrative |

**Added up:** From 10 PM to 8 AM are 600 minutes. A restart takes 8. If the server waits from 2:08 to 7:38, that is 330 minutes, and it has worked for 262.

## The picture

No address of a picture was seen. Use a drawing of a night porter at a closed door. Do not copy anything.

## The map

A corridor at night leads to a door, and behind the door is a workshop. **Before it stands a porter with a lantern who looks at everybody who wants to go in. He has found a loose button on the coat, and holds up a sign with two arrows.** The machine stands before him, whole and warm. **Nobody else is in the corridor. On the wall is a bell push, and no hand comes near it.** A thin wire runs from it to a house far away, where someone sleeps beside a telephone. **If the porter is sent home, the door stands open, and a pencil on a string writes the button down in a book.** The book lies there closed. **Then a machine comes that lacks a wheel. It goes in just as easily, and the pencil writes that down too.** Over the door a clock runs. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `press-any-key`. **Ledger:** 600 minutes from 10 PM to 8 AM: at work, restarting, waiting for a key. The total is 600 on every step.

| Step | What happens | At work / restarting / waiting | What somebody knows |
|---|---|---|---|
| 1 | Restart at 2 AM, nothing found | 592 / 8 / 0 | all is well |
| 2 | A port is switched on and has nothing on it. It waits until someone comes | 262 / 8 / 330 | in the morning, everything |
| 3 | The same, but a monitor wakes someone, who presses F1 from home | 572 / 8 / 20 | at night, everything |
| 4 | The question is switched off, with the same port | 592 / 8 / 0 | nothing, and it doesn't matter |
| 5 | The question is switched off, and a memory module has failed | 592 / 8 / 0 | nothing, and it does |

Each step is a night of its own. Step 2 makes the claim: a server that could have worked stood still for five and a half hours for want of a finger. Step 5 is the cost of the cure. Its figures are those of step 4, minute for minute, and the difference is only in the log.

## Components, builds and tour

- **Categories:** porter, sign, bell push, wire, sleeper, book, coat button, wheel.
- **Builds:** Question on. Question on, with a monitor that wakes someone. Question off, with the log sent to somebody.
- **Signature step:** `whole-and-warm-and-waiting`
- **Question:** A server doesn't come back after a restart at night. On its console it says "F1 to continue". What is wrong with it? A: it is dead. B: it found something and wants to be asked. C: Windows is missing. Answer: B.

## Tests that only this twin has

- The three figures add to 600 on every step.
- With the question off, "waiting" is always 0.
- Steps 4 and 5 have the same ledger and different logs.
- The key does the same from home as at the door.

## Open questions

- Which faults make a server of today stop here, and which stop it whatever the setting says? Dell's manuals list messages, but no page read sorts them this way.
- Is it still on by default in the newest servers? The manual read is for an older one.
- What a server really does after a memory module fails should be read before step 5 is built.
