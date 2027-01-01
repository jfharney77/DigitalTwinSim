# Dell laptop Fn lock: swaps the two jobs of twelve keys with one press, and whoever types next finds out by muting the meeting

- **Twin:** `DellFnLock` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellCompactKeyboardKB740` is one keyboard for three computers. `DellProKB525C` has keys that only ask. The spec for `DellKeyboardBacklight` is about the light under the keys. This one is about a row in which every key has two jobs and can do only one of them at a time.

## The idea

The top row of a laptop has twelve keys and twenty-four jobs. On each key stand two signs. F5 loads a page again, and the same key lights the keyboard. F2 gives a file a new name, and the same key makes the sound quieter. The keys have to decide which of the two is meant, and they can't, so there is a rule. One of the two jobs comes when the key is pressed alone, and for the other a second key called Fn has to be held. Which one comes alone can be swapped with a press on Fn and Esc. That is a good thing for everybody who works in tables all day and needs F2 and F4. But the swap holds for the whole row and for everybody, and it stays. The next person at this laptop presses a key that has always made the screen brighter, and something else happens. Nothing is broken. And some of these jobs aren't seen at once. One key switches the camera off, and that is noticed in the next meeting.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On the Latitude 5420 Fn and Esc together switch a lock for the twelve keys. The keys F1 to F4 mute, make quieter, make louder and switch the microphone off | read from Dell, summarised ([article 000182182](https://dell.com/support/kbdoc/en-in/000182182/dell-latitude-5420-keyboard-guide)) |
| F5 lights the keys, F6 and F7 change the brightness of the screen, F8 switches to another display and F9 disables the camera | read in the same article |
| Which job comes first can also be set in the setup program before Windows starts | read in the same article |
| On Dell's separate keyboards Fn and Esc swap the two as well. On some of them the sound keys come first, on others the F keys | read from Dell, summarised ([article 000205137](https://www.dell.com/support/kbdoc/en-us/000205137)) |
| In the setup of an XPS 13 the names of the two settings seemed to say the opposite of what they did | read in Dell's forum, summarised ([thread](https://www.dell.com/community/Laptops-General-Read-Only/XPS-13-9360-BIOS-1-3-2-quot-Fn-Lock-Options-quot-the-2-Config/td-p/5108976)) |
| That a small lamp in the Esc key shows the lock | from memory, and not on every model |
| That F2 gives a file a new name and F5 loads a page again | from memory. Windows and most browsers do it this way |
| Two people with 40 presses a day each on this row | illustrative |

**Added up:** 12 keys with 2 jobs each are 24 jobs. One person makes 40 presses a day, 30 of them for F keys and 10 for sound and light. With the lock the wrong way round 30 go wrong, or 30 need a second key. With it the right way round 10 need a second key. No setting brings both to 0.

## The picture

No address of a picture was seen. Use a drawing of a row of twelve drawers with two labels each. Do not copy anything.

## The map

A long, low cabinet with twelve small drawers side by side. **On the front of each drawer there are two labels, one above the other, and behind them two compartments.** A hand pulls a drawer, and only one of the two compartments comes out. **At the left end there is a lever with a tiny lamp, and a thin rod runs from it behind all twelve drawers.** Whoever throws it swaps what comes out, in the whole row at once. **In front of the cabinet sit two people on one chair, one rising and the other about to sit down, and each has a note in hand with twelve habits.** On the ninth drawer there is a small drawing of an eye, and it is shut. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `twelve-keys-twenty-four-jobs`. **Ledger:** 40 presses on the top row in a day: meant and done with one key, something else done, done with Fn held as well. The total is 40 on every step.

| Step | What happens | With one key / something else / with Fn held | Who sits there |
|---|---|---|---|
| 1 | Sound and light come first, and the person presses as they are used to | 10 / 30 / 0 | works in tables |
| 2 | They have learned it and hold Fn | 10 / 0 / 30 | works in tables |
| 3 | They press Fn and Esc once, and the row is swapped | 30 / 0 / 10 | works in tables |
| 4 | Next day a colleague takes the laptop and presses as they are used to | 10 / 30 / 0 | shows films |
| 5 | They press Fn and Esc, and it is the old way again | 30 / 0 / 10 | shows films |

Step 4 makes the claim: nothing on the keys has changed, and three of four presses do the wrong thing. Step 3 is the gain, and it is real, for one person. The cost is that the swap outlives the person who made it, and that it holds for the whole row. Nobody can have F2 for names and F3 for sound, each with one key.

## Components, builds and tour

- **Categories:** drawer, two labels, lever, lamp, rod, habit, drawer with the eye.
- **Builds:** Sound and light first. F keys first. A laptop that two people share. A separate keyboard whose order is the other way round from the laptop's.
- **Signature step:** `the-lever-was-thrown-yesterday`
- **Question:** Since this morning F5 on a laptop lights the keys and no longer loads the page again. What is the likeliest reason? A: the keyboard is broken. B: somebody has pressed Fn and Esc. C: the page doesn't allow it. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- One press on Fn and Esc changes all twelve keys, and a second one changes them all back.
- In neither setting can all 24 jobs be reached with one key.
- The F keys always work with Fn held when they don't work alone.

## Open questions

- Which job comes first on a new Dell Pro laptop as delivered? Only the Latitude 5420 was read, and it is no longer new.
- Is there a lamp on today's models? If so, the lever's lamp on the map is true, and if not, the trap is deeper.
- Does the lock survive a restart? It probably does, but nothing was read about it.
- Is the camera's job on F9 also on models with a shutter? `DellSafeShutter` covers one that closes by itself.
