# PowerSwitch FEC setting: lets both ends of a cable mend broken bits, and turns the light off if they don't mend them in the same way

- **Twin:** `DellFECSetting` · **Family:** network · **Status:** proposed
- **Nearest twin:** `PhysicsFabric` has a link that gets worse and worse behind its error correction. `DellPowerSwitchSN6000` reckons how much it can still take. In both it is simply there. The spec for `DellSwitchMTU` loses packets because one end was forgotten. Here nothing is lost, for nothing ever starts.

## The idea

At 25 gigabits a cable makes mistakes now and then. So the sender adds something to each piece, a few extra bits, from which the receiver can work out what was broken. That is a fine thing, and there are several recipes for it. Each does the job. They only have to be the same. A receiver that expects one recipe and gets another doesn't see a slightly odd signal. It sees nonsense, and so it says that nobody is there. The cable is whole, the plug sits, both devices are well, and the light stays off. People change the cable, then the plug, then the cable again. It is a strange fault, for it isn't a fault in anything. Two people have agreed to be careful and haven't said how. And it can be set in more than one place, in the card's own menu and in Windows. The one that comes last wins, and it doesn't tell the other.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Speed, negotiation and FEC must be the same at both ends. On Dell's switches FEC is on automatic, and that usually works | read from Dell, summarised ([article 000317304](https://www.dell.com/support/kbdoc/000317304/layer-1-optical-troubelshooting)) |
| It is for 25, 50 and 100 gigabits. On OS10 one can choose between four recipes, CL74, CL91, CL108 and CL119, or none | read in the same article |
| An S5248F-ON and a Cisco switch got no link at 25 gigabits. With CL108 set by hand, negotiation off and the speed fixed, it came up | read in Dell's forum, summarised, the accepted answer ([thread](https://www.dell.com/community/en/conversations/networking-general/connection-dell-s5248f-on-to-cisco-switch/647f9feff4ccf8a8de4df966)) |
| With a Broadcom card under Windows, what was set in the BIOS had no effect, because the driver set its own afterwards. Setting it in the driver helped | read from Dell, summarised ([article 000230522](https://www.dell.com/support/kbdoc/en-gq/000230522/resolving-issue-with-broadcom-nics-bcm57414-and-cisco-switches-for-windows-server-2022)) |
| On an Intel port in the XR4000 the choice of FEC appears only when the speed has been set by hand | read from Dell, summarised ([article 000353158](https://www.dell.com/support/kbdoc/ar-eg/000353158/intel-e823-c-lom-unable-to-link-up-at-25gbps)) |
| A short copper cable can do without, a longer one can't | from memory. The lengths weren't read |
| 48 servers on one switch at 25 gigabits | illustrative |

**Added up:** 48 links have 96 ends. If the switch is changed with one command, 48 ends are done and 48 aren't. As long as one of the two is missing, a link counts as nought and not as a half.

## The picture

No address of a picture was seen. Use a drawing of two people with a parcel and two different knots. Do not copy anything.

## The map

A switch on the left, servers on the right, and cables between them. **At each end of a cable sits a clerk with a small book, and on the book stands a letter.** The left one packs each piece and adds a slip from his book. The right one unpacks it and checks the slip against his own. **If both books carry the same letter, now and then a torn piece comes, and he pastes it together, and it goes on. If the letters differ, he understands no slip, pushes everything away and puts out the lamp.** The left one sees the lamp go out and puts out his too. **Beside the right-hand clerk is a second one, who comes to work later. He lays his own book on the desk, over the first.** On the cable itself there is nothing wrong. The visitor can take it off, and it shines. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `same-book`. **Ledger:** 48 links: up and mending, up without mending, dark. The total is 48 on every step.

| Step | What happens | Mending / not mending / dark | Ends that have been set |
|---|---|---|---|
| 1 | Short cables, and nobody uses a recipe | 0 / 48 / 0 | 0 of 96 |
| 2 | Someone means well and sets the switch to CL108 | 0 / 0 / 48 | 48 of 96 |
| 3 | 36 servers have been set in the same way | 36 / 0 / 12 | 84 of 96 |
| 4 | The other 12 were set in the BIOS, and Windows has put its own over it | 36 / 0 / 12 | 84 of 96 |
| 5 | They have been set in Windows | 48 / 0 / 0 | 96 of 96 |

Step 2 makes the claim: the setting is better than the one before, and it has put out every light. Step 4 is the cost of having two places for one setting, for somebody has worked an hour, and no figure has moved. Between automatic ends it would have gone well. The twin sets everything by hand, because that is where people meet it.

## Components, builds and tour

- **Categories:** clerk, book, slip, torn piece, lamp, cable, BIOS, driver.
- **Builds:** Everything automatic. One end by hand. Two places that contradict each other.
- **Signature step:** `the-better-setting-puts-out-the-lights`
- **Question:** A new 25G cable gives no light. In another server it works. What do you check before you order a new one? A: whether both ends mend bits in the same way. B: the colour of the cable. C: the length of the rack. Answer: A.

## Tests that only this twin has

- The three figures add to 48 on every step.
- A link with two different books is always dark, never slow.
- Changing the cable changes no figure.
- If two places are set, only the last one counts.

## Open questions

- From what length does a cable need it? The visitor will ask, and the twin mustn't invent a number of metres.
- What does mending cost in time? A fraction of a millionth of a second, from memory. It should be looked up, for it is the reason why some people switch it off.
- Would automatic at both ends have found the right recipe in the forum's case? The answer there says no, between two makers. How often that happens isn't known.
