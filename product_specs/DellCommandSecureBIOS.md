# Dell Command Secure BIOS Configuration: changes a thousand PCs below Windows, and none of them holds anything worth stealing

- **Twin:** [`DellCommandSecureBIOS/`](../DellCommandSecureBIOS/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeBIOS` checks whether the firmware is still the right one. `DellSafeID` keeps a person's key on a chip in the PC. Here the PC keeps no secret at all. It has a lock, and the key to it is somewhere else.

## The idea

Settings below Windows decide whether a laptop starts from a stranger's USB stick. A company wants to set them on every machine, and nobody else should be able to. The old way is a password. It is the same on a thousand laptops, and it travels inside the package that changes the setting, so it has been on a thousand disks. This product does it like a letter with a seal. Each laptop gets the pattern of the seal once. From then on it obeys an order only if the seal is right, and anyone may look at the pattern, because nobody can make a seal from it. The stamp itself lies in one safe. That is the strength of it, and if the safe burns down, a thousand laptops wait for an order that nobody can write any more.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Passwords "can be brute-forced" and are often weak, repeated or missing. The product puts signatures in their place | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/technical-support/dell-command-secure-bios-configuration-data-sheet.pdf)) |
| Orders are signed with a private key, and the firmware checks them with the public one. Nothing has to be installed on the PC | read from the same sheet |
| Every order is made for one PC and used once. Random numbers in it make an old order worthless | read from the same sheet |
| A PC holds one key for setting up and at most seven for orders | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000227845/dell-command-secure-bios-configuration-support-with-dell-command-configure)) |
| The private key can lie in a hardware safe. In the cloud version it stays in the customer's own safe at Microsoft, and Dell has no access | read from Dell, summarised ([article on the cloud version](https://www.dell.com/support/kbdoc/en-us/000502117/dell-command-secure-bios-configuration), August 2026) |
| A signed order can remove the keys again | read from the same article |
| Without the private key nobody can remove or replace the lock from a distance | inferred. What is possible at the machine itself is to be checked with Dell |
| Older PCs don't know the procedure | to check with Dell before building. No list of models was found |
| 1,000 PCs, 100 of them too old or out of reach | illustrative |

**Added up:** 900 with a lock and 100 without make 1,000. With one password for all, there were 1,000 copies of the secret, one in each package. Now there is one key in one safe, and 900 public patterns that help nobody.

## The picture

Software has no front to photograph, and no picture address was seen. Dell's data sheet is the place to look for a drawing of the way from server to PC. Use a drawn seal, and say that it is drawn. Do not copy anything.

## The map

A safe at the left with **a single stamp in it**. From it goes a row of letters, each with an address and a red seal. At the right a thousand laptops, and **on each a small plate with the pattern of the seal, in full view**. One letter lies on the ground, picked up by a stranger who tries it on the next laptop, and the flap stays shut. In a corner the old way: the same key on a thousand strings. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `order`. **Ledger:** 1,000 PCs: has carried out the newest order, has a lock and waits, has no lock. The total is 1,000 on every step.

| Step | What happens | Carried out / waits / no lock |
|---|---|---|
| 1 | Nothing is prepared | 0 / 0 / 1,000 |
| 2 | The pattern is brought to all that can be reached and know the procedure | 0 / 900 / 100 |
| 3 | The first order: no starting from USB. Every PC checks the seal and obeys | 900 / 0 / 100 |
| 4 | A stranger finds an order on a stolen disk and plays it to other PCs, with one word changed. They look at the seal and the number, and do nothing | 900 / 0 / 100 |
| 5 | The safe is lost, with the only key. A new order is written, and nobody can seal it | 0 / 900 / 100 |

Step 4 makes the claim. With the password, that same disk would have opened all thousand. Step 5 is the price, and the reason why up to seven keys for orders fit on a PC: a second one belongs in a second safe.

## Components, builds and tour

- **Categories:** settings, firmware, private key, public key, order, one-time number, server, distribution, second safe.
- **Builds:** A hospital group with nine thousand laptops and an auditor. An office with twelve PCs, where a good password in an envelope is less work.
- **Signature step:** `the-found-letter-opens-nothing`
- **Question:** A thief reads everything on a laptop's disk, a signed order included. What can be changed with it on other laptops? A: everything. B: the setting in the order. C: nothing. Answer: C.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- No step puts the private key on a PC.
- An order for one PC is refused by every other, and an old one by its own.
- Without a key, no PC ever moves from "waits" to "carried out".

## Open questions

- Which models and firmware versions know the procedure?
- If a firmware password is already set, is it needed one last time to bring in the first key?
- What can Dell or a technician at the machine do when all keys are lost? It may come down to the mainboard.
