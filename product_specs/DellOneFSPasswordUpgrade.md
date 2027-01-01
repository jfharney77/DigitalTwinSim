# OneFS password upgrade: makes stored passwords safer, and locks out just the people who chose an unusual one

- **Twin:** `DellOneFSPasswordUpgrade` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellNFSSixteenGroups` loses people who belong to too many groups. The spec for `DellOneFSChmod` leaves a door open after a command that should have closed it. The spec for `DellIDRACDefaultPassword` is about a password on a tag. This one is about a password that was right on Friday.

## The idea

A file store doesn't keep passwords. It keeps a kind of fingerprint of each one, and compares fingerprints when somebody signs in. The old sort of fingerprint has become too easy to work back from. So a new version of OneFS stores a better sort, and when the cluster is upgraded at the weekend it converts what it has. For nearly everybody that goes without a sound. But with certain special characters in a password the conversion doesn't work. Nothing stops, and the upgrade reports success. On Monday a few people get the message that their password is wrong. They know that it is right. They type it again, slowly, and it is wrong. Who are they? Not the ones with "summer2026". It is the ones who did what they had been asked to do, and put in a character that nobody would guess. The help desk hears a dozen people who have forgotten their password on the same morning.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| After an upgrade from before 9.5 to 9.5 or later, some local users get "The specified network password is not correct" | read from Dell, summarised ([article 000225723](https://www.dell.com/support/kbdoc/en-au/000225723/powerscale-local-users-fail-to-access-smb-share-due-to-password-failure-post-upgrade-to-onefs-9-5-or-higher-version-from-pre-9-5-x-code)) |
| It affects only users that are kept on the cluster itself, and only if their password has certain special characters | read in the same article. It doesn't say which characters |
| The reason is that the upgrade converts passwords to a safer hash and can't do so for these | read in the same article |
| It is mended in 9.10.1.5 and in 9.13. Upgrading to a mended version doesn't repair passwords that are already broken | read in the same article |
| The broken ones must be reset by hand. They can be found in a log and with a health check named null_mcf_hash | read in the same article |
| The hash type can be set, and Dell calls SHA512 the safer one beside the older NTHash | read from Dell, summarised ([article on password policy](https://www.dell.com/en-us/infohub/articles/onefs-password-security-policy)) |
| 200 local users, 12 of them with such a character | illustrative |

**Added up:** 200 users, 12 locked out, 6 in a hundred. The other 188 notice nothing, and that is why it looks like 12 separate mistakes.

## The picture

No address of a picture was seen. Use a drawing of a card index with fingerprints. Do not copy anything.

## The map

A long wooden drawer holds cards, one for each person, and on each there is a fingerprint. **At the weekend a machine takes out card after card, reads the old print and stamps a new, finer one in its place.** **Some cards carry a print with a shape in it that the machine has no stamp for.** **It puts them back with an empty field, and the lamp on the machine stays green.** On Monday there is a queue at the counter. Most people press a finger on the glass and go in. **Twelve of them press, and the clerk looks at the card, looks at the finger and shakes their head.** Behind the counter lies a list that nobody has asked for, with twelve names on it. Beside the drawer there is a second door for people from the company's own directory, and there is no queue there at all. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-empty-field`. **Ledger:** the 200 local users: can sign in, refused and nobody knows why, refused and on the list. The total is 200 on every step.

| Step | What happens | Can sign in / refused, no reason known / on the list | Message on the screen |
|---|---|---|---|
| 1 | The old version, on Friday | 200 / 0 / 0 | none |
| 2 | The cluster is upgraded, and reports success | 188 / 12 / 0 | the password is not correct |
| 3 | The next version, in which the fault is mended, is put on | 188 / 12 / 0 | the password is not correct |
| 4 | The health check is run, and it names the twelve | 188 / 0 / 12 | the password is not correct |
| 5 | Their passwords are set anew | 200 / 0 / 0 | none |

Step 2 makes the claim: the twelve type the right password and are told that it is wrong. Step 3 is the disappointment. The mended version treats the next cluster well and can do nothing for this one, because the print it would need is gone. The cost of the cure is twelve people who have to think of something new. Whoever upgrades straight to a mended version never sees any of it.

## Components, builds and tour

- **Categories:** card, old print, new print, machine, empty field, counter, list, second door.
- **Builds:** Upgrade to a version with the fault. Straight to a mended one. All users in the company's directory.
- **Signature step:** `right-password-refused`
- **Question:** After an upgrade twelve local users are told that their password is wrong. The cluster is then brought to the version in which the fault is mended. How many of the twelve can sign in? A: all. B: none, until their passwords are reset. C: those who try three times. Answer: B.

## Tests that only this twin has

- The three figures add to 200 on every step.
- No user without a special character is ever refused.
- Step 3 changes nothing in the ledger.
- Users from the company's directory are never part of the count.

## Open questions

- Which characters are they? Dell's article doesn't say. Without that the twin can only say "certain ones".
- Dell's page names two slightly different last versions with the fault, 9.10.1.4 and 9.10.1.5. It should be read again before a build shows a number.
- Is it only Windows shares? The article says that other ways in may be affected.
- Does the cluster tell anybody at the time of the upgrade? The line in the log suggests that it knows.
