# A Thunderbolt dock before sign-in: stays silent until you have signed in, and the keyboard you wanted to sign in with hangs on it

- **Twin:** `DellDockBeforeSignIn` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellDisplayPeripheralManager` passes a keyboard to a second computer and is gone while that one waits for a key. `DellThunderboltDock` shakes hands over power. The spec for `DellWirelessRadioControl` turns something off while a cable is in. Here the dock is allowed, and only too early.

## The idea

On a desk stands a dock, and from it one cable goes to the laptop. Screen, keyboard, mouse and network all hang on the dock, and the laptop lies closed beside it. In the morning one presses the button, the sign-in page appears, and one types. Nothing comes. In the start-up menu the same keyboard had worked a minute ago. What has happened in between is that Windows has woken up, and it is careful. A Thunderbolt cable isn't a USB cable. A device on it can reach into the computer's memory. So whoever finds a laptop locked and alone could plug something in and read what is in there. Therefore Windows lets nothing new in over this socket until somebody has signed in. That is a good rule. Only, the person who would sign in is standing outside with their hand on a keyboard that hasn't been let in yet.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Keyboard and mouse on a Thunderbolt dock may work in the start-up menu, not work at the sign-in page, and work again afterwards | read from Dell, summarised ([article 000134656](https://www.dell.com/support/kbdoc/en-uk/000134656/thunderbolt-docking-stations-not-initializing-at-login-screen-when-on-a-domain?lang=en)) |
| The reason is a protection in Windows against devices that reach into memory. Dell says: "This is working as designed." | read in the same article |
| It concerns computers that are signed in to a company's domain and get their rules from there, because the rules come only after the sign-in | read in the same article |
| The cure is a change in the company's rules, so that the dock may start at the sign-in page | read in the same article |
| The docks named are TB15, TB16, TB18DC, WD19TB and WD19TBS, with Thunderbolt up to version 3 | read in the same article |
| A Thunderbolt dock uses a connection that can reach the memory, and a plain USB-C dock doesn't and needs no permission | read in a post in Dell's forum, summarised ([post](https://www.dell.com/community/en/conversations/latitude/demystifying-thunderbolt-3-security-levels/647f8742f4ccf8a8de66b949)) |
| Four things on the dock: keyboard, mouse, screen and network | illustrative. Dell's article names keyboard and mouse |

**Added up:** of four things two are known to work in the start-up menu. At the sign-in page it is none of four, and after signing in all four.

## The picture

No address of a picture was seen. Use a drawing of a gatehouse with the bell on the inside. Do not copy anything.

## The map

A house with a gate, and before the gate a small annex in which four servants wait: one with a keyboard, one with a mouse, one with a picture frame, one with a letter. **Between the annex and the house is a second door, and it is shut.** **On the door hangs a rule: opened only when the owner is at home.** The owner stands outside in the rain. They have given the key to the servant with the keyboard, who waits behind the shut door. **The house has a small side entrance with a doorbell of its own, and that is the lid of the laptop with its own keys.** Behind the house somebody in a dark coat is trying the annex from the other side, with a fifth servant who belongs to nobody. That is the one for whom the rule was written. In the hall a second version of the rule lies on a table. It has a line more: these four may come in earlier. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `let-in-only-after-the-owner`. **Ledger:** the 4 things on the dock: answer, silent, not known. The total is 4 on every step.

| Step | What happens | Answer / silent / not known | Can one sign in with the lid closed? |
|---|---|---|---|
| 1 | The laptop starts, and somebody opens the start-up menu with the dock's keyboard | 2 / 0 / 2 | not yet the question |
| 2 | Windows is up and shows the sign-in page. Nobody is let in | 0 / 4 / 0 | no |
| 3 | The lid is opened and the password typed on the laptop's own keys | 0 / 4 / 0 | no |
| 4 | Signed in. The dock is let in | 4 / 0 / 0 | it has been done |
| 5 | The company has changed its rule. The next morning, at the sign-in page | 4 / 0 / 0 | yes |

Step 2 makes the claim: nothing is broken, all four are sound, and the two that worked a minute ago have been sent out again. To the one before the desk it looks like a loose cable. They unplug and plug in, and it doesn't help. Step 3 is the whole workaround, and it costs opening a lid each morning, and the use of a stand that was bought so that the lid could stay shut. Step 5 is more comfortable and gives up something. The dock is then let in on a laptop with nobody at it. It is a choice between a little trouble each day and a danger that will probably never come, and somebody in the company has to make it knowingly.

## Components, builds and tour

- **Categories:** house, annex, second door, rule, servant, side entrance, stranger, owner.
- **Builds:** A Thunderbolt dock with the rule as delivered. The same with the changed rule. A plain USB-C dock. A laptop that belongs to no company.
- **Signature step:** `the-key-is-behind-the-door`
- **Question:** A dock's keyboard works in the start-up menu and not at the sign-in page. After signing in on the laptop's own keys it works again. Why? A: the keyboard is broken. B: Windows lets the dock in only after somebody has signed in. C: the battery is empty. Answer: B.

## Tests that only this twin has

- The three figures add to 4 on every step.
- No step between the start of Windows and the sign-in lets the dock in, unless the rule was changed.
- A plain USB-C dock is never silent at the sign-in page.
- The state of the dock's hardware is the same on every step.

## Open questions

- Do screen and network on the dock stay silent as well? The article says that the dock isn't started, and names only keyboard and mouse as examples. A picture might still come over another path, and then step 2 would show one of four.
- Is it the same with Dell's docks of today, with Thunderbolt 4 and 5? The article is of 2024 and names versions up to 3.
- What exactly does the changed rule allow? The article shows it in a picture that wasn't read. It decides how much is given up at step 5.
- Without a network at the sign-in page a new employee may not be able to sign in at all. If that is so, it is the more serious half of the story.
