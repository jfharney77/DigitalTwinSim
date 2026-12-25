# PowerEdge R350: carries eight extra bits with every sixty-four, and one flipped bit is put right before anyone sees it

- **Twin:** `DellPowerEdgeR350` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeT160`: another small server, about hours lost. No built twin opens a memory word.

## The idea

The R350 is one of the smallest rack servers Dell makes. Its processor is close to a desktop's. One reason to buy it and not a desktop is its memory. Every 64 bits of data travel with 8 check bits. If one bit flips, the check bits say which, and it is corrected on the way past. If two flip, the server knows it cannot be trusted and stops.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 1U, one Xeon E-2300 processor | from memory |
| 4 DDR4 ECC unbuffered slots, up to 128 GB | from memory |
| 64 data bits and 8 check bits a word | standard ECC DIMM design, from memory |
| One-bit errors corrected, two-bit errors detected | standard for this code, from memory |
| 4 x 3.5-inch or 8 x 2.5-inch drives | from memory |

## The picture

Service manual, "Inside the system". Then an open-licensed photograph of an ECC module with nine chips a side, if one can be found. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, backplane, fans, **four memory slots**, processor, system board, iDRAC, riser, supplies, boot card. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `flip`. **Ledger:** Bits in one word: data 64, check 8, total 72. A second row counts words read, corrected, and stopped on.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Seventy-two bits leave memory | 64 + 8 |
| 2 | One bit is wrong | the check bits name it |
| 3 | It is right again before the processor has it | corrected 1, stopped 0 |
| 4 | The log has a line | iDRAC records it; repeated errors point at a module |
| 5 | Two bits are wrong | corrected 0, stopped 1, and why stopping is the kind answer |

## Components, builds and tour

- **Categories:** processors, memory, front drives, controller, network, boot, power, management.
- **Builds:** A clinic's file server that runs for years unattended. A test bench where a desktop would do.
- **Signature step:** `the-ninth-chip`
- **Question:** One bit in 72 has flipped. What does the program see? A: a wrong number. B: the right number. C: a crash. Answer: B.

## Tests that only this twin has

- A real (72,64) code in the engine corrects every single flip and detects every double, checked exhaustively.
- 64 + 8 = 72 on every step.
- The log step follows the correction.

## Open questions

- The exact code Intel uses. The twin should name its own as a textbook one.
- Error rates in the field. Leave them out unless a study is read.
