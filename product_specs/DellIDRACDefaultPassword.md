# iDRAC secure default password: gives every server a password of its own, and hangs it on a tag at the front

- **Twin:** `DellIDRACDefaultPassword` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** The spec for `DellManagementPortal` gives each PC a password and puts all of them into one list. The spec for `DellSecuredComponentVerification` checks that the right server has arrived. The spec for `DellIDRACLockdown` refuses even the administrator. This one is about the very first sign-in, for which somebody has to know something.

## The idea

Every server has a small computer inside that can switch it on and off from afar. It has a lock, and the lock needs a first key. For many years that was the same word for every Dell server in the world, and it is in every manual. That was handy, for one script could set up a thousand. It was handy for others, too. Now each server gets a random password in the factory. But whoever unpacks the server has to learn it somehow. So it is printed on a tag that can be pulled out at the front. That sounds as if someone had hung the key beside the door, and so it is, only the door is in a locked hall. From the whole world, the circle of people who can get in has become the people who can stand in front of it. That is a very great step, and it is worth saying what it is not. As long as nobody changes it, the tag is right.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Each server gets a random password in the factory. It is on the tag that can be pulled out at the front | read from Dell, summarised ([article 000133536](https://www.dell.com/support/kbdoc/en-us/000133536)) |
| The user is always `root` | read in the same article |
| On request a server comes with the old word, which is the same for all. Dell advises against it unless old scripts need it | read from Dell, summarised ([help page](https://www.dell.com/en-us/lp/hmc-idrac-password-14g)). The word is public and stands in Dell's article |
| It can also be ordered so that the first sign-in goes no further until a new password has been set | read on the same page |
| If it has been forgotten, a new one can be set at the server itself with the F2 key | read from Dell, summarised ([article 000177787](https://www.dell.com/support/kbdoc/en-us/000177787)) |
| Resetting iDRAC brings back the factory state and loses all its settings. With a certain option added to the command it brings back the old word for all | read in the first article |
| That a reset without that option brings back the password on the tag | inferred from "factory defaults" |
| What to do if the tag is lost isn't in the article, apart from resetting | read in the same article |
| 50 servers in one hall | illustrative |

**Added up:** 50 servers with one word are one password to set up and one to guess. 50 tags are 50 passwords to type in. At a minute each that is not quite an hour, once.

## The picture

No address of a picture was seen. Use a drawing of a luggage label on a cabinet door. Do not copy anything.

## The map

A row of 50 cabinets in a hall, and round it three rings. **The outer ring is the whole world, the middle one the people in the hall, the inner one the three people from IT. Each server is a dot, and it stands in the ring of those who can get into it.** At first all the dots lie outside. **With the new passwords they jump into the middle ring at one stroke, and at the front of each server a small tag slides out with a word on it.** Someone goes along the row and types. **With each new password a dot moves to the inside, and the tag keeps showing the old word, which now opens nothing.** Then one server is reset. **Its dot goes back to the middle ring, and the word on the tag is true again.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `first-key`. **Ledger:** 50 servers: open to anyone who has read the manual, to anyone who stands in front, only to those who chose the password. The total is 50 on every step.

| Step | What happens | Anyone / in front / chosen | Does one script suit all? |
|---|---|---|---|
| 1 | Ordered with the old word | 50 / 0 / 0 | yes |
| 2 | Ordered with a password on each tag | 0 / 50 / 0 | no |
| 3 | At the first sign-in each gets a chosen one | 0 / 0 / 50 | yes |
| 4 | Eight have been forgotten and are reset | 0 / 8 / 42 | no |
| 5 | The same eight, but reset with the option for the old word | 8 / 0 / 42 | no |

Steps 1 and 2 are two ways to order, and steps 4 and 5 two ways to reset. Step 2 makes the claim: the world is shut out before anybody has done a thing. Step 5 is the trap, for one option in a command puts eight servers back to where they were years ago. If all 50 are given the same chosen password in step 3, a script suits again, and so does one theft.

## Components, builds and tour

- **Categories:** tag, first key, chosen password, ring, script, reset, hall door, three people from IT.
- **Builds:** The old word. The tag. The tag with a forced change.
- **Signature step:** `the-key-hangs-beside-the-door`
- **Question:** Somebody photographs the tag of a server that has been in use for a year. What can they do with it? A: always sign in. B: sign in only if nobody has changed the password. C: nothing at all. Answer: B.

## Tests that only this twin has

- The three figures add to 50 on every step.
- No two tags carry the same word.
- Changing the password never changes the tag.
- After a reset without that option, no dot lies in the outer ring.

## Open questions

- Is the tag's password truly valid again after a reset? It follows from the words, and one test on a real server would settle it.
- What does a reseller or a second owner do who gets a server without its tag? Dell's article leaves it at resetting.
- The old word should not be written on the twin's map, although it is public. A visitor learns nothing from it that the idea needs.
