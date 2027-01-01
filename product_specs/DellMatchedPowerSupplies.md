# PowerEdge matched power supplies: refuses the stronger one, because it isn't the same as the one beside it

- **Twin:** [`DellMatchedPowerSupplies/`](../DellMatchedPowerSupplies/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR860` asks whether one supply can carry the whole server. `PhysicsRackPower` spreads load over phases. Here there is power enough, and even too much, and the server still says no.

## The idea

A server has two power supplies so that one may die. The two share the work, and each has to be able to do it alone. For that they must be alike, or one of them would always be pulling the other along. Then one dies on a Friday evening, and in the cupboard lies a spare, new, from Dell, for the same slot, and stronger than the old one. More power can't do any harm, one thinks. The server sees it differently. It lets the new one blink five times and turns it off. It goes on running on the one that is left, with no safety behind it. The next idea is worse. If the new one doesn't match the old one, one could take the old one out and put in a second new one. As soon as the old one is out, the server is dark. The strong one beside it was plugged in all the time and turned off.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Two supplies must be of the same type and have the same highest output | read in a copy of a Dell manual, summarised ([page 126](https://www.manualslib.com/manual/3419857/Dell-2wmyn.html?page=126)) |
| One that doesn't match blinks green five times when plugged in and goes off | read in the same manual |
| One should change the one that blinks. Changing the other to make a pair can bring the server down unexpectedly | read in the same manual |
| To go from a smaller to a larger pair, the server has to be turned off first | read in the same manual |
| Supplies from older generations don't match, even with the same number of watts | read in the same manual |
| Two like ones at different mains voltages count as unlike too, from 1,100 W on. There is then no redundancy | read from Dell, summarised ([article 000198364](https://www.dell.com/support/kbdoc/en-us/000198364/)) |
| Dell also wants the two to be identical in its general advice | read from Dell, summarised ([article 000127944](https://www.dell.com/support/kbdoc/en-bf/000127944/)) |
| A server that draws 900 W, with two supplies of 1,100. A spare of 1,400 | illustrative |

**Added up:** 900 W on two are 450 each, 41 percent of what one can do. On one alone they are 82 percent, and that is allowed. The spare could carry it with 64 percent. It never gets the chance.

## The picture

No address of a picture was seen. Use a drawing of the back of the server with its two slots. Do not copy anything.

## The map

The back of a server is seen from behind, with two slots for power supplies side by side. **In the left one sits a supply with a green light, and beside its handle is a number.** **In the right one sits another with a larger number, and its light is off, though its cord is in.** Inside the server a beam lies across both, like a balance. **It rests on the left one alone, and between it and the right one there is a gap.** Next to the server stands a cupboard with two more, one with each number. A hand reaches for the left supply, and above it hangs a warning sign. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `pair`. **Ledger:** the 900 W that the server draws: from the left, from the right, from nowhere. The total is 900 on every step.

| Step | What happens | Left / right / nowhere | If one more fails |
|---|---|---|---|
| 1 | Two of 1,100 W | 450 / 450 / 0 | the server runs on |
| 2 | The right one dies | 900 / 0 / 0 | dark |
| 3 | The spare of 1,400 W goes in, blinks five times and goes off | 900 / 0 / 0 | dark |
| 4 | Somebody takes out the left one, to put in a second of 1,400 | 0 / 0 / 900 | it is dark already |
| 5 | Instead, a spare of 1,100 W goes in on the right | 450 / 450 / 0 | the server runs on |

Step 3 makes the claim: there are now 2,500 W in the server, and it is no safer than with 1,100. Step 4 is where one pays for not having believed the blinking.

## Components, builds and tour

- **Categories:** two slots, output, type, generation, mains voltage, blinking, spare, cupboard, turning off.
- **Builds:** A rack in which all servers have the same supplies. One with three generations and one cupboard. A server with one cord on 120 V and one on 208.
- **Signature step:** `plugged-in-and-turned-off`
- **Question:** One of two 1,100 W supplies has died. You put in a new one with 1,400 W from Dell. What happens? A: it takes over most of the load. B: it blinks and goes off, and the server runs on the old one alone. C: the server turns itself off. Answer: B.

## Tests that only this twin has

- The three figures add to 900 on every step.
- Two unlike supplies never share the load.
- The size of the refused one never changes a figure.
- The way from a small pair to a large one always passes through a step with the server off.

## Open questions

- Is the refused supply really of no use when the other one dies? The manual says that it goes off, and step 4 rests on its staying off.
- What does iDRAC report in step 3? A server that runs and shows a yellow light is easily left until Monday.
- Does this hold for the newest generation as well? The copy of the manual doesn't say which server it is for.
