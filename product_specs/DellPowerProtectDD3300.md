# PowerProtect DD3300: sends a branch's nightly backup over a thin line by sending only what the other end has never seen

- **Twin:** `DellPowerProtectDD3300` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `PhysicsDataDomain` derives the ratio. `DellPowerProtect` follows a backup's life. This one follows the bytes on the line.

## The idea

The DD3300 is the small Data Domain for branch offices. Each night it takes a full copy. It cuts it into pieces and keeps only pieces it does not have. To copy to head office it first asks, by fingerprint, which pieces are missing there. Terabytes are protected and gigabytes travel. The first night is the exception, and planning for it is the job.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U appliance for small sites | from memory |
| 4 to 32 TB of usable space | from memory |
| Replication sends unique data only | from memory |
| Can also tier to a cloud | from memory |
| Real change rates | illustrative: chosen for the twin |

## The picture

Hardware guide: front view, rear view, and "Inside the system". It is built on a PowerEdge chassis, so expect a familiar layout. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, controller, memory, processors, **network ports**, supplies; beside it **the line** and **head office**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `nights`. **Ledger:** The night's backup: already at head office, new and sent. The sum is the full backup.

| Step | What happens | Ledger |
|---|---|---|
| 1 | The first night | nothing known, everything sent |
| 2 | How long that takes | days on a thin line, or a disk by courier |
| 3 | The second night | a few percent new |
| 4 | A month of nights | the line is quiet by breakfast |
| 5 | Everything is encrypted by an attacker | nothing matches; the jump is a warning |

## Components, builds and tour

- **Categories:** capacity, network, replication, cloud tier, retention, backup software, encryption, management.
- **Builds:** Forty branches with ordinary broadband. A video company, whose files are all new and already compressed.
- **Signature step:** `only-what-is-new-travels`
- **Question:** The branch holds 8 TB and takes a full backup each night. After the first, about how much crosses the line? A: 8 TB. B: 4 TB. C: well under 1 TB. Answer: C.

## Tests that only this twin has

- Known plus sent equals the full backup every night.
- Hours on the line equal bytes sent over the line's speed.
- The first night sends everything.
- The attack night's sent row is close to the first night's.

## Open questions

- Dell's current capacity steps for the model.
- A sourced daily change rate, or keep it labelled as chosen.
