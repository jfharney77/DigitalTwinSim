# SmartFabric Storage Software: gives sixty servers one address to ask, and tells each only about the storage it may use

- **Twin:** [`DellSmartFabricStorageSoftware/`](../DellSmartFabricStorageSoftware/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellConnectrixDCX7` does this for Fibre Channel, where the switch itself keeps the register and guards the way. `DellSmartFabricManager` sets up the switches of an Ethernet network. Here storage runs over ordinary Ethernet, whose switches know nothing about it, and the register is a program at the side.

## The idea

Storage over Ethernet is cheap and has one gap. In a Fibre Channel network a server says who it is, and the network answers with a list of its disks. Ethernet has nobody who answers. So for each server somebody types in the address of each storage system, and sixty servers with eight systems make 480 entries. This program is the missing office. Storage and servers find it by themselves and sign in. A server asks once and gets its list. When a new system arrives, the program calls the servers, and they fetch the longer list. It can also leave things out, so that a server hears only of what is meant for it. But an office that gives out addresses is not a guard at the door. Whoever knows the address already can still go there.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Without it three steps "must be repeated on all hosts for each subsystem" | read from Dell, summarised ([blog](https://www.dell.com/en-us/blog/why-automated-discovery-changes-the-game-for-nvme-tcp/)) |
| Servers and storage find it by themselves in the same network, sign in, and are told of changes | read from Dell, summarised ([deployment guide](https://www.dell.com/en-us/infohub/articles/smartfabric-storage-software-deployment-guide), stored copy of 2026-12-19) |
| Answers "only include subsystems zoned for the querying host". Dell calls this soft zoning | read in the same guide |
| One for each of the two networks. They do not know each other and do not stand in for each other | read in the same guide |
| Up to 16 storage systems for a server, and 64 servers for one storage port | read in the same guide. A spec sheet names other limits for zones |
| A licence for 48 end points to begin with | read in a review, summarised ([StorageReview](https://www.storagereview.com/review/dell-smartfabric-storage-software-makes-powerstore-nvme-tcp-deployments-easy)) |
| Its own traffic does not pass through the way of the data | read in the same review |
| 60 servers and 8 storage systems in one network | illustrative |

**Added up:** 60 x 8 = 480 pairs. With two systems for ten servers only: 60 x 6 + 10 x 2 = 380.

## The picture

- **Two networks with their servers and storage:** [the guide](https://www.dell.com/en-us/infohub/articles/smartfabric-storage-software-deployment-guide), [figure 22](https://i.dell.com/assetlink/img/global/dedicated-dual-san-switch-topology---physical-guid-e9de063b-5aff-41d4-bcb6-c0037f8c5b44-1-en-us-low-v1-dl12u2a3-original.png).

The address comes from Dell's page; the drawing was not looked at. Pair the servers, the two switches, the storage and the two programs. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Servers on the left, storage on the right, an ordinary switch between them. **At the side an office with a counter and a card index.** Thin lines lead from everybody to the counter, thick ones from the servers to the storage. **The thick lines never touch the office.** One server holds up **the list it was given, with six names of eight**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `register`. **Ledger:** pairs of a server and a storage system: joined by hand, joined by the register, not joined. The total is 480 on every step.

| Step | What happens | By hand / register / not joined |
|---|---|---|
| 1 | Seven systems have been typed in on sixty servers. The eighth has been delivered, and nobody knows it | 420 / 0 / 60 |
| 2 | Half of the servers are done by the evening | 450 / 0 / 30 |
| 3 | The register runs. All have signed in and have fetched their list | 0 / 480 / 0 |
| 4 | Two systems are meant for the ten database servers only. The others are no longer told of them | 0 / 380 / 100 |
| 5 | The register is switched off for an hour. Five ordinary servers start anew in that hour and ask in vain. The rest work on | 0 / 350 / 130 |

Step 3 makes the claim. Step 5 is the cost: running connections do not need the register, and beginnings do.

## Components, builds and tour

- **Categories:** register, signing in, lists for groups, calls when something changes, the two networks, switches, servers and their systems, storage that can take part, licences by end points, keeping the program itself alive.
- **Builds:** A company with sixty servers that is giving up Fibre Channel. A company with four servers and one storage system, which types sixteen lines at most and needs no office.
- **Signature step:** `ask-once-get-your-list`
- **Question:** A server is not in the group for storage system 8, and its owner types in the address by hand. Does the register stop the connection? A: yes. B: no, the storage has to. C: only at night. Answer: B.

## Tests that only this twin has

- Pairs add to 480 on every step.
- No data ever passes through the register.
- With the register off, no joined pair is lost.
- No server is told of more than 16 systems.

## Open questions

- Step 5 is inferred from the fact that the data goes another way. Servers may also keep their last list. Dell's guide was not read to its end.
- Whether Dell still develops it. The pages found are about versions up to 1.4 and storage of 2022.
- Whether step 4 cuts connections that exist, or only leaves the systems out of the next list.
