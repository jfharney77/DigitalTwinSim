# Secure Boot certificates of 2011: ran out in the summer of 2026, and every PC started the next morning as if nothing had happened

- **Twin:** `DellSecureBootCertificate` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellSafeBIOS` checks the start-up program from outside. The spec for `DellOS10ClusterCertificate` has a pair of switches that falls apart when its papers expire. `DellCommandSecureBIOS` is about sealed orders. Here the papers expire and nothing breaks, and that is what makes it easy to miss.

## The idea

When a PC starts, it first asks whether the program that wants to start Windows is genuine. For that it has a list of stamps which it trusts. The stamps on nearly every PC were from 2011, and they were good for fifteen years. In June 2026 the first of them ran out. One would expect black screens. By Dell's account there are none, because an old stamp still counts for what was stamped while it was valid. So everybody goes on working. What has ended is something else. Nobody can stamp anything new with it. When the next hole is found in the part that starts Windows, the repair will carry the new stamp of 2023. A PC that doesn't know the new stamp can't take the repair. It goes on starting, quite normally, through the hole. Nothing on its screen sets it apart from the one beside it that got the new stamp last year.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Microsoft's certificates of 2011 expire on three days of 2026: June 24, June 27 and October 19 | read from Dell, summarised ([article 000390990](https://www.dell.com/support/kbdoc/en-us/000390990/secure-boot-transition-faq)) |
| PCs with an expired certificate still start with Secure Boot on. They can no longer receive new updates for Secure Boot or for the start-up program | read in the same article |
| The new ones are of 2023 and run for 15 years, until 2038. Dell has shipped new models with both since late 2024, and everything from its factories by the end of 2025 | read in the same article |
| Models whose service ended before January 1, 2026 get no update for this from Dell | read in the same article |
| Going back to default settings or switching Secure Boot off can wipe what was added, and an encrypted disk may then ask for its recovery key | read in the same article |
| On servers Dell warns that a reset of the settings may even keep them from starting. Servers of the 12th and 13th generation get no update | read from Dell, summarised ([article 000362511](https://www.dell.com/support/kbdoc/en-us/000362511/microsoft-secure-boot-2011-certificate-expiration-impact-on-dell-poweredge-servers)) |
| 300 PCs of different ages in one company | illustrative |
| A new hole that is found after the expiry | illustrative, to show what is lost |

**Added up:** 2011 and 15 are 2026, and 2023 and 15 are 2038. Of 300 PCs 60 came with both stamps, 210 can get the new one and 30 are too old. That makes 300.

## The picture

No address of a picture was seen. Use a drawing of a gatekeeper with a card of sample stamps. Do not copy anything.

## The map

A gate in a wall, and behind it a house that is a PC. **The gatekeeper holds a card with printed stamps on it, and lets in whoever's paper carries one of them.** On some cards there is one stamp, a round one. On others there is a square one beside it. **Over the gate hangs a calendar that has passed a red day, and the gate stands open as before.** In a street to the left sits an office that stamps papers. **On its desk the round stamp lies in a glass case, and only the square one is still used.** A messenger comes from there with a new lock under the arm, and the paper has a square stamp. At one gate the keeper nods, and at the next the keeper looks at the card, finds no square and shakes their head. In that wall there is a crack, just wide enough for a hand. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-red-day-passes`. **Ledger:** the 300 PCs: know the new stamp, know the old one and can learn, know the old one and get no more updates. The total is 300 on every step.

| Step | What happens | New / can learn / too old | Start in the morning / can take a new repair |
|---|---|---|---|
| 1 | Summer 2025. 60 were bought lately and have both stamps | 60 / 210 / 30 | 300 / 300 |
| 2 | 140 get the new stamp with their updates | 200 / 70 / 30 | 300 / 300 |
| 3 | The red day passes | 200 / 70 / 30 | 300 / 200 |
| 4 | A new hole is found, and the repair has a square stamp | 200 / 70 / 30 | 300 / 200 |
| 5 | The 70 are updated at last | 270 / 0 / 30 | 300 / 270 |

Step 3 makes the claim: in the ledger nothing has moved, every PC starts, and a hundred of them have just lost something. It is a loss that one can't see on the day, and at step 4 nobody gets a message either. Step 5 costs an update for each PC, and after that somebody mustn't put its settings back to default without thinking. For the thirty there is no update. They can be replaced, or kept where nobody from outside gets near them. What one can't do is wait until they complain.

## Components, builds and tour

- **Categories:** gate, gatekeeper, card of stamps, calendar, office, messenger, crack.
- **Builds:** A new PC with both stamps. An older one that was updated in time. One that was forgotten. One that gets no more updates.
- **Signature step:** `the-gate-stands-open-as-before`
- **Question:** A PC's certificate of 2011 has expired, and the PC starts as always. What has it lost? A: nothing. B: the ability to take new repairs for its start-up. C: its files. Answer: B.

## Tests that only this twin has

- The three figures add to 300 on every step.
- All 300 start on every step.
- The red day changes only what can be received and never what runs.
- A PC that is too old never moves into the first column.

## Open questions

- Could a forgotten PC still learn the new stamp after the red day? Step 5 takes the road over a new BIOS from Dell. Whether Windows alone can still do it then wasn't read.
- The last of the three days was in October 2026. Dell's page should be read again, because it was written before.
- Dell's article on servers names starting troubles in some cases, and the one on PCs doesn't. The twin should stay with PCs and say so.
- Has there been a real hole since June? If so it would be a better step 4 than the made-up one.
