# OpenManage Secure Enterprise Key Manager: keeps the keys to a server's drives in another building, so a stolen server cannot be read, and neither can your own if the keys are out of reach when it starts

- **Twin:** [`DellSecureEnterpriseKeyManager/`](../DellSecureEnterpriseKeyManager/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeID` keeps a person's secret off the PC's processor and inside the same case. Here the secret is not in the case at all. The proposed `DellSecuredComponentVerification` proves nobody changed the server on the way; this is about somebody taking it.

## The idea

Drives that encrypt themselves are safe when one is pulled out and carried off. They are not safe when the whole server is carried off, if the key is inside it: the thief plugs it in and it opens its own drives. SEKM moves the keys to a separate key server. Each time the machine starts from cold, it has to ask for its keys and be answered. In a thief's garage nobody answers. The same rule holds at home. If the power fails and the key server is not there when it comes back, an honest server sits with eight healthy drives it cannot open.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The key server makes a key for each storage controller, and the iDRAC fetches the keys at every boot | read from Dell, summarised ([iDRAC10 security guide](https://www.dell.com/support/manuals/en-us/poweredge-r6715/idrac10_1.xx_scg/secure-enterprise-key-manager-sekm-security?guid=guid-5875ac0c-63ab-4ab8-b445-37abe4401bac&lang=en-us)) |
| "The keys used to lock and unlock the SEDs are not stored on the server". Keys kept locally cover the theft of a drive; this covers the theft of a server too | read from the same guide, and from Dell's deployment guide ([on Thales's site](https://cpl.thalesgroup.com/sites/default/files/content/integration_guides/field_document/2023-01/servers-solution-resources-users-guide77.pdf)) |
| "Drives will not lose power on a warm reboot and will stay Online and Unlocked. Only during a cold reboot will the drives lose power and become Foreign and Locked" | read from the deployment guide, in an answer about a failed key exchange |
| One main key server and up to eight spare addresses | read from the deployment guide |
| If the key does not come, the controller shows "SEKM Failed" and stays so until the network is back and the exchange is run again | read from the deployment guide |
| The key server is another firm's product that speaks a common language (KMIP). Needs a licence on the server | read from both guides |
| Eight drives, and the order of events | illustrative |

## The picture

This is mostly software and no figure was seen on the pages read. The map can borrow the inside of a server that has a twin, and mark three things on it: drives, RAID card, iDRAC. Without a figure from Dell, the twin ships without the comparison and says so.

## The map

Two buildings with a line between them. On the left a server: eight drives with a padlock each, RAID card, iDRAC, power button. On the right **the key server, with one hook for each controller**, and a spare beside it. Below, a garage with **the same server and no line**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ask`. **Ledger:** the server's eight drives: open, locked. The total is 8 on every step. Beside it: where the key is.

| Step | What happens | Open / locked | Where the key is |
|---|---|---|---|
| 1 | The server starts, asks for its key and gets it | 8 / 0 | key server, and in use |
| 2 | A thief takes the whole server and plugs it in at home. It asks, and nobody answers | 0 / 8 | key server only |
| 3 | Another story: the server is still in its rack and the key server is down. Someone restarts it without cutting the power | 8 / 0 | in use |
| 4 | The key server is still down and the power fails. The server starts from cold | 0 / 8 | key server, out of reach |
| 5 | The spare key server is brought in and the exchange is run again | 8 / 0 | spare, and in use |

Step 2 makes the claim. Step 4 is the cost, and it shows the same row: to the drives, an outage at home and a theft look alike.

## Components, builds and tour

- **Categories:** drives that encrypt themselves, RAID and plain cards that take part, the iDRAC's licence and certificates, key servers and spares, keys kept locally, changing the key, moving a drive or a card to another server.
- **Builds:** A chain of shops with a server behind each counter, where theft is the likely loss and the key server sits at head office with a spare. A single site with one of everything, where a key server in the same room as the server adds a way to fail and little else.
- **Signature step:** `nobody-answers-in-the-garage`
- **Question:** The key server is down. A server is restarted from its menu and its power never stops. Can it read its drives? A: yes. B: no. C: only the first one. Answer: A.

## Tests that only this twin has

- Open and locked add to 8 on every step.
- Drives go from open to locked only when their power stops.
- A cold start opens the drives if and only if some key server answers.
- With the key kept locally, step 2 gives 8 open. The page shows that as the comparison.

## Open questions

- The answer about warm and cold restarts is from a guide of about 2022, for older cards. Check it for PERC 12 and 13 and for NVMe drives without a card.
- Newer iDRACs may offer a middle way that keeps the key in the iDRAC. If so, it belongs in the comparison under step 2.
- What a thief gets who takes the server while it is running and keeps it powered. By the rule above the drives stay open. Decide whether to show it.
- Dell's name for it changes from page to page: with and without "OpenManage". Use the one on the order form.
