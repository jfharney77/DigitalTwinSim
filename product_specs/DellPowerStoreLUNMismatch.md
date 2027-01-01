# PowerStore volume numbers: call the same disk by another number on the third server, and all goes well until the servers talk about it by number

- **Twin:** `DellPowerStoreLUNMismatch` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellPowerStoreVolumeGroup` freezes several volumes in one instant. `DellConnectrixDCX7` decides which server may see which storage. `DellContainerStorageModules` keeps two servers from writing at once. This one lets everybody see the right thing and gives it two names.

## The idea

Several servers share the same disks, so that one can take over when another fails. The disks aren't in the servers. They are in the storage, and each server sees them as a numbered list: one, two, three. If all get the list as a group, the numbers are the same everywhere. But there is a reason for doing it one by one. Some servers have no disk of their own and start from the storage too, and for that each needs a volume which belongs to it alone. PowerStore can't give a volume to a single server that is already in a group. So somebody assigns everything by hand, server by server, and at the third one there is already one volume too many on the list. All the numbers move up by one. Nothing goes wrong. Each server finds its data. Weeks later one takes over from another, and word goes round that it is about disk three. On the one that is a customer's database. On the other it is the one beside it.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In a cluster all servers are supposed to reach a shared volume under the same number | read from Dell, summarised ([article 000191503](https://www.dell.com/support/kbdoc/en-us/000191503/powerstore-inconsistent-logical-unit-numbers-between-hosts-could-result-in-data-access-or-data-consistency-issues)) |
| "Mismatched Logical Unit Numbers can result in a Data Unavailable or Data Loss (DU/DL) scenario." | quoted from the same article |
| It happens where servers start from the storage, because the volumes are then mapped to single servers. A server that is in a group can't be given a volume of its own | read in the same article |
| Dell names two ways out: to match every number by hand from then on, or to give the servers a second identity over spare ports and put that into a group | read in the same article |
| For the repair each server is emptied in turn, its volumes are taken away and given back with the right numbers | read in the same article |
| With a group, PowerStore gives the number by itself | read in the same article |
| How exactly the harm comes about | not known. The article names the danger and not the way to it. The mix-up in step 3 is inferred |
| Three servers and five volumes | illustrative |

**Added up:** three servers times five volumes are 15 assignments. Two servers have volumes A to D under 1 to 4. The third has one of its own under 1, so for it they are 2 to 5. Number 3 is C on two of the servers and B on the third.

## The picture

No address of a picture was seen. Use a drawing of three maps of the same street. Do not copy anything.

## The map

A street with four houses, A to D, and above it three watchtowers with a map each. **On two of the maps the houses are numbered from one to four.** On the third map there is a small hut before the first house, which only this tower can see, and it has the number one. **On this map every house has the next number up.** Through a telescope all three see the same four houses, and everything is in order. **A speaking tube joins the towers, and in it hangs a slip: "please look after number 3".** A thread leads from the slip to house C and another to house B. In the cellar of the storage lies a list on which all assignments stand one below the other, 15 lines, and nobody has laid the three columns side by side. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `three-maps-of-one-street`. **Ledger:** the 15 assignments of volumes to servers: same number everywhere, another number, not made yet. The total is 15 on every step.

| Step | What happens | Same / another / not yet | Number 3 on the third server |
|---|---|---|---|
| 1 | Two servers get volumes A to D by hand | 8 / 0 / 7 | nothing |
| 2 | The third has a volume of its own under 1, and its others move up | 8 / 4 / 3 | B |
| 3 | For weeks all runs well. Then it takes over, and the talk is of number 3 | 8 / 4 / 3 | B, and C was meant |
| 4 | The third is emptied and gets its numbers anew | 12 / 0 / 3 | C |
| 5 | Volume E is given to a group of all three | 15 / 0 / 0 | C |

Step 3 makes the claim: not a single assignment is wrong when looked at by itself. Only side by side do they contradict each other. Step 4 takes an evening for each server that has to be changed, and the others must have room for its work meanwhile. The cost of the group is that it can't hold what belongs to one server alone. So whoever lets servers start from the storage has to choose between a second identity and a list that somebody keeps by hand and never gets wrong.

## Components, builds and tour

- **Categories:** house, map, tower, hut, speaking tube, slip, list in the cellar.
- **Builds:** All in one group. By hand and matched. By hand and moved by one. Two identities for each server.
- **Signature step:** `number-three-is-not-number-three`
- **Question:** Three servers share four volumes, and each works well alone. Why does Dell still insist on the same numbers? A: so that the list looks tidy. B: because the servers can mean different volumes by the same number. C: because the storage gets slower otherwise. Answer: B.

## Tests that only this twin has

- The three figures add to 15 on every step.
- Every server reaches the right data on every step as long as it works alone.
- Inside a group a volume never has two numbers.
- Changing one server's numbers changes no byte in any volume.

## Open questions

- By what road does the harm come? VMware is said, from memory, to look at a volume's own mark and not only at the number. A newer system may be safe where an older one wasn't, and this decides how step 3 is told.
- Does PowerStore Manager warn when the numbers differ? The article shows a screen on which one can see it, and mentions no warning.
- Can a server in a group still not have a volume of its own in the newest release? The rule comes from the article, and it may be old.
- The same could be told of the PowerMax and the PowerVault. The page should say for which storages it holds.
