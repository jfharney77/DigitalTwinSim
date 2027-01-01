# PowerProtect DD security officer: lets nobody destroy the backups alone, as long as the two keys aren't on one ring

- **Twin:** `DellDataDomainSecurityOfficer` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellPowerProtect` keeps a copy behind a gap that no attack crosses. The spec for `DellDataDomainRetentionLock` forbids deletion before a date, and the officer is one line in it. The spec for `DellOS10Transaction` has changes checked before they count. This one is about who gives the order.

## The idea

Whoever attacks a company today goes for the backups first. They find a password of the person who looks after them, sign in as that person, and give the order to destroy the file system. The machine obeys, for the order comes from somebody who may give it. Against that helps something very old, from banks and rocket silos. Two people, two keys. For everyday work the one is enough. For the few orders that can't be taken back, a second person must come and enter their own name and password at the same screen. It doesn't help that the first one is the boss. They can't even reset the second one's password. Only another officer can. That is the strength of it, and its cost shows on a Friday evening in August, when the order is right and urgent and the second person is on a mountain. Then it is very tempting to give both passwords to one person, for practical reasons. From then on there are two keys on one ring.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A security officer is a user of a kind of their own, who approves sensitive orders: destroying the file system or the cloud tier, encryption, retention lock, the system passphrase, and a mode for service | read from Dell, summarised ([article 000198715](https://www.dell.com/support/kbdoc/en-us/000198715)) |
| Only another officer can create one, change their password or unlock them. The ordinary administrator can't | read in the same article |
| After three wrong passwords the account is locked for 120 seconds, unless set otherwise | read in the same article |
| To change the passphrase two people are needed. The officer enters their own details in the same window | read from Dell, summarised ([article 000019730](https://www.dell.com/support/kbdoc/en-us/000019730/system-passphrase)) |
| The rule has to be switched on, and by the officer | read from Dell, summarised ([article 000013839](https://www.dell.com/support/kbdoc/ar-om/000013839/data-domain-while-changing-passphrase-getting-below-error-security-authorization-policy-must-be-enabled-to-perform-this-action)) |
| If the last officer's password is lost, the way leads to Dell's support | read in article 000198715 |
| Twelve ordinary orders and three dangerous ones in a week | illustrative |

**Added up:** Fifteen orders. Twelve need one person and three need two. If the second person isn't there, twelve are carried out and three wait. If a thief gives them, twelve are carried out and three are refused.

## The picture

No address of a picture was seen. Use a drawing of a strongbox with two keyholes, far apart. Do not copy anything.

## The map

A strongroom is seen from above, and in it stand the shelves with the backups. **On the left is a desk with one keyhole, and at it somebody works all day: they look, copy, and make reports.** **At the far end of the room hangs a red lever, and beside it are two keyholes, farther apart than two arms can reach.** **The first key alone turns and nothing happens.** A second person stands at the door with their own key on a chain round their neck. **In the evening somebody with a stolen first key comes in, sits down at the desk and can do a good deal. Then they stand before the lever.** Beside the door hangs a calendar with a mountain on it, and the second person isn't there. **On a small hook at the desk hangs a ring, and on it, for practical reasons, are both keys.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-keyholes`. **Ledger:** fifteen orders in a week: carried out, waiting for the second person, refused. The total is 15 on every step.

| Step | What happens | Carried out / waiting / refused | Dangerous orders that one person could give alone |
|---|---|---|---|
| 1 | The rule is off | 15 / 0 / 0 | 3 |
| 2 | It is on, and the officer is there | 15 / 0 / 0 | 0 |
| 3 | A thief has the administrator's password and gives the same fifteen orders | 12 / 0 / 3 | 0 |
| 4 | The orders are honest, and the officer is on holiday | 12 / 3 / 0 | 0 |
| 5 | One person has been given both passwords | 15 / 0 / 0 | 3 |

Step 3 makes the claim: the thief has the whole day's work in their hands and not the lever. Step 4 is the cost, and it falls on honest people. Step 5 comes from step 4. It looks exactly like step 2, the rule is on, every report says so, and it is worth as much as in step 1.

## Components, builds and tour

- **Categories:** desk, red lever, first key, second key, chain, calendar, key ring.
- **Builds:** No officer. One officer. Two officers who stand in for each other.
- **Signature step:** `the-first-key-turns-and-nothing-happens`
- **Question:** A thief has the administrator's password of a PowerProtect DD on which the security officer's rule is on. Can they destroy the file system? A: yes, the administrator may do everything. B: no, a second person has to approve. C: only at night. Answer: B.

## Tests that only this twin has

- The three figures add to 15 on every step.
- The twelve ordinary orders never wait for anybody.
- The administrator can never change the officer's password.
- The last column depends only on who holds the keys and not on whether the rule is on.

## Open questions

- Step 3 lets the thief give the twelve ordinary orders. Some of those do harm as well, such as ending a backup job. The build should list what an administrator can spoil alone.
- Is the rule on by default on a new system? The articles describe how to turn it on, and don't say how it is delivered.
- What can a thief do who stands at the machine itself? It is a matter of its own and wasn't read.
