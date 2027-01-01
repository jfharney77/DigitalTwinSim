# PowerScale NFS groups: hears only sixteen of the groups you belong to, because that is all your computer may say

- **Twin:** `DellNFSSixteenGroups` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellPowerScaleAccessZones` decides which list of people a caller is looked up in. The spec for `DellOneFSClockSkew` turns people away because of the time. This one knows the person and believes them, and counts only as far as sixteen.

## The idea

At many companies a person collects groups over the years. One for the department, one for each project, one for the car park. With each group doors open. One day somebody is put into one more, so that they can get into a new folder, and they don't get in. Everything is entered correctly. What is worse, on another day another folder is shut that has been open for years. The reason is an old habit of NFS, the way in which Linux computers reach a file server. The computer doesn't say only who is asking. It also says which groups they are in, and on the form for that there are sixteen lines. If somebody is in twenty, the computer fills in sixteen and leaves out four, and doesn't mention it. The file server believes the form. It could ask the directory itself. For that there is a switch, and Dell ships it turned off. And it can go wrong the other way. If a folder is shut to one particular group and just that group was left out, the door is open.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| An NFS client sends sixteen group numbers at most, the main one included. The limit lies in the protocol and not in PowerScale | read from Dell, summarised ([article 000192278](https://www.dell.com/support/kbdoc/en-us/000192278/nfs-users-with-more-than-16-groups-can-be-denied-access)) |
| Whoever is in more may be refused, and it can be different from one try to the next | read in the same article |
| With the option Map Lookup UID the cluster looks up the full list itself. It is off by default and is set for each export | read in the same article |
| The client then has to mount the export again. People who come by SMB aren't affected | read in the same article |
| The cluster now has to ask its directory for each user, which can be felt in some places | read in the same article |
| In rare cases somebody gets in though their group is expressly shut out | read in the same article |
| A person with twenty groups, and twenty folders | illustrative |

**Added up:** Twenty groups less sixteen on the form leave four. Three of the four would have opened a folder, and the fourth should have kept one shut. So 16 of the 20 folders behave as they should, 3 are shut wrongly, and 1 is open wrongly.

## The picture

No address of a picture was seen. Use a drawing of a form with sixteen lines and a corridor with doors. Do not copy anything.

## The map

A corridor has twenty doors, and on each hangs a small coloured sign. **A person comes in with a bunch of twenty coloured keys.** **Before they reach the corridor, a clerk at their own computer copies the colours on to a form, and the form has sixteen lines.** **Four keys don't fit on it, and the clerk puts them quietly into a drawer.** **The porter in the corridor looks only at the form and not at the bunch.** Three doors stay shut to which the person has the key in their hand. **At one door hangs a red sign: not for this colour. The colour isn't on the form, and the porter opens.** Behind the porter stands a cupboard with the full list of all people and keys, and its door is closed with a small switch. If the switch is turned, the porter no longer reads the form. They go to the cupboard each time. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `sixteen-lines`. **Ledger:** twenty folders, and what the porter decides about each: right, wrongly shut, wrongly open. The total is 20 on every step.

| Step | What happens | Right / wrongly shut / wrongly open | Who names the groups |
|---|---|---|---|
| 1 | The person is in sixteen groups | 20 / 0 / 0 | their computer |
| 2 | Four more are added, and these four don't fit on the form | 16 / 3 / 1 | their computer |
| 3 | They come from another computer, which leaves out four others | 16 / 4 / 0 | the other computer |
| 4 | Map Lookup UID is turned on, and the export is mounted again | 20 / 0 / 0 | the directory |
| 5 | The switch is off again, and the person comes by SMB from Windows | 20 / 0 / 0 | the directory |

Step 2 makes the claim: more rights have been given, and there are three doors that don't open and one that shouldn't. Step 3 is why it is so hard to find, since the same person has other doors shut elsewhere. Step 4 is cured at a price. Before, the porter believed what they were told. Now they have to ask, every time and for everybody, and if the directory is slow, so is the door.

## Components, builds and tour

- **Categories:** key, form, sixteen lines, clerk, drawer, porter, red sign, cupboard.
- **Builds:** Up to sixteen groups. More, with the switch off. More, with the switch on.
- **Signature step:** `four-keys-in-the-drawer`
- **Question:** A Linux user in twenty groups can't open an NFS folder that one of the groups may open. What is the likely reason? A: the group was entered wrongly. B: the client sent only sixteen of the groups. C: the folder is full. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- With sixteen groups or fewer the switch changes no decision.
- The form never has more than sixteen lines.
- A door that is wrongly open always has a red sign.

## Open questions

- Which sixteen does the client send? The article says only that it varies. The twin should take them from a list that the user can change.
- What happens with the switch on when the directory can't be reached? It wasn't read, and it is the first thing that somebody will ask about step 4.
- Kerberos and NFSv4 have other ways to say who somebody is. The spec is about the ordinary way without them, and the build should say so.
