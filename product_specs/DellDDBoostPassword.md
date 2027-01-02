# Data Domain DD Boost user: lets the backup program's password run out after ninety days, and gives the warning only to people

- **Twin:** `DellDDBoostPassword` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** The spec for `DellDataDomainSecurityOfficer` asks for two people before backups are destroyed. `DellOpenManageServiceNow` has an empty list that looks like a good week when its password runs out. `DellDataProtectionAdvisor` finds machines that nobody saved. Here everything was set up rightly and has worked for three months, and that is the reason why it stops.

## The idea

A backup program has an account on the vault, with a name and a password, like a person. For people there is a good old rule: after ninety days a new one. Somebody who signs in during the last week is told so. They sigh and think of a new one. The vault applies the rule to everyone who has an account, and so to the program too. In the last week it holds the warning ready. But the program doesn't come in by the front door where the sign hangs. It uses the delivery entrance each night, and there nobody says a word. On the ninety-first night the entrance is shut. The program knocks, is refused, and tries again at once, as programs do. By that it makes things worse, for an account on which there are many false tries stays locked. In the console stands "no connection to the vault". So people look for a broken cable, and the cable is fine. A rule that was meant to keep strangers out has shut out the only one who had to come every night.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A DD Boost user is locked because its password has run out. From DDOS 5.6 on the limit is 90 days by default | read from Dell, summarised ([article 000057030](https://www.dell.com/support/kbdoc/en-us/000057030/ddboost-user-shows-locked-status)) |
| Avamar, NetWorker and NetBackup then can't save to it. They report that they can't reach the vault | read in the same article |
| The only warning comes to somebody who signs in by hand as that user in the last 7 days | read in the same article |
| Programs that go on trying can keep the account locked | read in the same article |
| The cure: unlock the user and set the limit to 99999 days. Later updates may have put it back to 90 | read in the same article |
| In Avamar the vault is shown as unresponsive, and by hand one reads "Your password has expired" | read from Dell, summarised ([article 000064106](https://www.dell.com/support/kbdoc/en-uk/000064106/data-domain-shows-unresponsive-due-to-expired-ddboost-user-password)) |
| Three nights until somebody finds it, and 120 nights in all | illustrative |

**Added up:** 90 good nights, 3 without a backup and 27 good ones are 120. The warning is there on the last 7 of the first 90 nights, from the 84th on, and is read by no one.

## The picture

No address of a picture was seen. Use a drawing of a delivery entrance and a front door with a notice. Do not copy anything.

## The map

A storehouse at night with two doors. **At the front door hangs a large notice: "Your key is good for seven more days".** The lamp over it is on, and the steps are empty. **Round the corner is the delivery entrance. There a small cart without a driver comes each night, puts its key into the lock and rolls in.** There is no notice there. **In the third picture the cart stands before the closed door, and it bumps against it, back and forth, and at each bump a second bolt slides across.** In an office far away sits somebody before a map of the streets, and with a torch they look along the road for a hole. In a drawer of the storehouse lies a book of rules. It is open at the page "a new key every ninety days", and below that stands in small letters: for everyone. **In the last picture the cart has a key with a tag on which there is no date.** Beside it stands a toolbox, and out of it looks the old page. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `for-everyone`. **Ledger:** 120 nights: saved, not saved, still to come. The total is 120 on every step.

| Step | What happens | Saved / not saved / to come | Who has been warned? |
|---|---|---|---|
| 1 | The program gets its account on the vault | 0 / 0 / 120 | no one |
| 2 | Night 84. From now on a warning stands at the front door | 84 / 0 / 36 | no one |
| 3 | The ninetieth night, and all is well for the last time | 90 / 0 / 30 | no one |
| 4 | Three nights before a closed door. People are searching the network | 90 / 3 / 27 | no one |
| 5 | The user is unlocked and its limit taken away. The rest of the nights go well | 117 / 3 / 0 | no one |

Step 2 makes the claim: the warning is there, it is in good time, and it is clearly written. It hangs at a door through which its reader never goes. Step 4 shows how the second mistake comes from the first. The program can't say "my password has run out". It says "no connection", and from there one thinks of cables. The cure has a taste to it. A password without an end is just what the rule was meant to prevent, and an update can bring the rule back. So the last column stays as it is. After the next update the same ninety days may begin, and again nobody will be told.

## Components, builds and tour

- **Categories:** front door, notice, delivery entrance, cart, key, bolt, book of rules, street map.
- **Builds:** As delivered. The limit taken away. The limit taken away and an update that brings it back. A person who renews the password every 80 days.
- **Signature step:** `the-notice-hangs-at-the-other-door`
- **Question:** After three months of good nights a backup program suddenly can't reach the vault any more. The network is fine. What may be the matter? A: the vault is full of dust. B: the password of the program's account has run out. C: the program needs a rest. Answer: B.

## Tests that only this twin has

- The three figures add to 120 on every step.
- On the warning days the program is never told.
- More tries never open the door, and can keep it shut longer.
- After an update the limit counts again if the update has put it back.

## Open questions

- Is 90 days still the default on today's DDOS? The article speaks of 5.6 and of updates up to 6.1. Newer versions should be looked up before anything else.
- Does Dell's own PowerProtect Data Manager set up its user without a limit? If so, the twin is about older programs, and the page must say so.
- How many false tries lock the account, and for how long? It wasn't read.
- Is there a better cure than a password without an end, such as a certificate or a token? That would be a good fourth build.
