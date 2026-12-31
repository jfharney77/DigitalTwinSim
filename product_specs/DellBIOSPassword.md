# Dell BIOS password: can be undone by Dell if you prove that the PC is yours, unless you have forbidden even that

- **Twin:** `DellBIOSPassword` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellSafeBIOS` asks whether the BIOS is still the real one. The spec for `DellManagementPortal` gives every PC its own password and keeps the list. The spec for `DellIDRACDefaultPassword` is about a server's first password. This one is about a password that nobody knows any more, and about who may still open the door then.

## The idea

A password in the BIOS is asked for before Windows is there. Reinstalling Windows doesn't help against it, and that is its use. But people forget, and people leave the company. Then the laptop is locked, and it is still yours. For this Dell has a way back. After a few wrong tries the laptop shows a code. You call Dell, show that the machine belongs to you, and get a word that opens it. That is reassuring, and it has a flaw. If there is a word that opens every such laptop, somebody will find out how it is made. Dell itself writes of a tool that does it, without Dell's leave. So there is a switch in the BIOS that shuts this back door. From then on no word from outside helps, neither a thief's nor Dell's. It is the same door for both. Whoever throws the switch and then forgets the password needs a new main board.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| There are three: one stops the start, one protects the BIOS settings, one locks the drive, even in another computer | read from Dell, summarised ([article 000132226](https://www.dell.com/support/kbdoc/en-us/000132226/dell-system-prompts-for-a-hard-drive-hdd-or-bios-password)) |
| After three to five wrong tries an error code appears. With it one calls Dell, proves ownership and gets a release code | read from Dell, summarised ([article 000131024](https://www.dell.com/support/kbdoc/en-ie/000131024/how-to-clear-the-bios-password?lang=en)) |
| Most desktops have a jumper inside for it. Laptops don't, so the code is their only way | read in the same article |
| Clearing a password deletes no files | read in the same article |
| Dell wants the model, the service tag and proof of purchase or other evidence. If it doesn't work, the main board may have to be changed | read from Dell, summarised ([article 000140298](https://www.dell.com/support/kbdoc/en-us/000140298)) |
| A tool that Dell hasn't authorised can make such codes. Someone who stands in front of the machine can use it | read from Dell, summarised ([article 000180749](https://www.dell.com/support/kbdoc/en-uk/000180749/dell-client-products-unauthorized-bios-password-reset-tools)) |
| The switch is called Master Password Lockout. It is on business models, on most of them since 2011 | read in the same article |
| With the switch on, Dell can't help either. A new main board or a new drive may be needed | read in the same article |
| A drive password can be set so that using the code wipes the drive | read in the same article |
| A company with 100 laptops, and six whose password left with an employee | illustrative |

**Added up:** Of 100 laptops six are locked. If Dell opens five, 99 work. With the switch on it opens none, and six need a main board.

## The picture

No address of a picture was seen. Use a drawing of a house with a front door and a small back door. Do not copy anything.

## The map

A house has two doors. **At the front is a lock whose key the owner carries. At the back is a small door with a slot that shows a number.** From there a telephone wire goes to an office, where someone looks at papers before saying a word into the receiver. **In the bushes sits a figure with a little box that says the same word.** Beside the back door is a bolt on the inside. **When it is pushed home, neither the office nor the figure gets in, and the slot stays dark for both.** Inside, a second small safe stands in the hall for the drive, with a paper shredder that can be connected to it. On the wall is a hook for a copy of the key. **It is empty at first.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `back-door`. **Ledger:** 100 laptops: in use, locked for now, waiting for a new main board. The total is 100 on every step.

| Step | What happens | In use / locked / new board | A thief with the tool gets in |
|---|---|---|---|
| 1 | All have a password, and the switch is off | 100 / 0 / 0 | yes |
| 2 | Somebody leaves, and nobody knows the password of six | 94 / 6 / 0 | yes |
| 3 | Dell sees proof for five and opens them. For the sixth the invoice can't be found | 99 / 1 / 0 | yes |
| 4 | The same six, but the switch had been on | 94 / 0 / 6 | no |
| 5 | The switch on, and the passwords written down beforehand in a safe place | 100 / 0 / 0 | no |

Step 4 makes the claim and begins at step 1. The thief stays outside, and so do you. Step 5 is what it costs to have both. Someone has to keep a list, look after it when people come and go, and guard it better than the laptops, since whoever has the list has them all.

## Components, builds and tour

- **Categories:** front door, back door, number, office, papers, bolt, small safe, hook.
- **Builds:** A private laptop. A company with the switch on. A company with the switch on and a list.
- **Signature step:** `the-bolt-shuts-dell-out-too`
- **Question:** The Master Password Lockout is on, and the BIOS password is lost. You have the invoice. What can Dell do? A: give you a code. B: send a longer code. C: offer a new main board. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- With the bolt shut, no code from anybody opens a laptop.
- Without proof of ownership, the office says no word.
- The password of Windows never changes in this twin.

## Open questions

- What does a new main board cost, and does the warranty pay for it? No page read says so, and the twin shouldn't guess.
- Articles from Dell say that a jumper also clears a drive password. This sounds odd for a drive that locks itself, and should be tried or asked before it is drawn.
- The twin must not show how such a code is made. It says that the tool exists, as Dell does, and no more.
