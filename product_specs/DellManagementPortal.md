# Dell Management Portal: gives every PC a password of its own, and puts all of them into one list

- **Twin:** [`DellManagementPortal/`](../DellManagementPortal/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellCommandSecureBIOS`](DellCommandSecureBIOS.md) does away with passwords and uses a seal in their place. `DellSafeBIOS` checks whether the firmware is genuine. Here the passwords stay, but no two PCs have the same one.

## The idea

Below Windows a PC has settings that decide what it starts from, and a password guards them. Most companies used the same one for all their PCs, because nobody can remember a thousand. So whoever learned it from one laptop had them all. Together with Microsoft's Intune, Dell turns this round: every PC gets its own password, made up by the machine, and nobody has to know it. If a technician needs it, they look it up in the portal. If it gets out, one PC is open and not a thousand. The secret has not gone away, though. It has moved from a thousand laptops into one list, and the list belongs to a subscription. As long as that runs, everything is fine. The passwords in the laptops, however, know nothing of any subscription. They stay.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The portal lists every PC with its owner, service tag and model, and shows the current and the earlier BIOS passwords. They are hidden until someone asks for them | read from Dell, summarised ([brochure](https://delltechnologies.com/asset/en-ie/solutions/business-solutions/educational-training/dell-management-portal-brochure.pdf)) |
| It also puts Dell's programs into Intune at the press of a button | read in the same brochure |
| A password is changed by itself each time it has been used | read from Dell, summarised ([white paper](https://www.delltechnologies.com/asset/da-dk/solutions/business-solutions/industry-market/dell-command-endpoint-configure-for-microsoft-intune-white-paper.pdf)) |
| Intune makes up the password. A PC that already has one from somewhere else can't be managed | read from Microsoft, summarised ([article on BIOS settings](https://learn.microsoft.com/nb-no/mem/intune/configuration/bios-configuration)), in a copy from 2026-10-28 |
| Taking a PC out of Intune does not take away its password. The administrator can still read it | read in the same article |
| If the Intune subscription ends, the passwords can no longer be read, and only the maker can help. Microsoft therefore advises keeping a copy elsewhere | read in the same article |
| A small Dell program has to be on each PC first | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000214308/dell-command-endpoint-configure-for-microsoft-intune)) |
| 1,000 PCs, of which 100 have an old common password and 50 are sold | illustrative |

**Added up:** 900 without a password and 100 with the old one are 1,000. Before, one password that got out opened 100 PCs. Afterwards it opens one, a thousandth of the fleet. In step 4 there are 950 in the list and 50 sold ones outside, which makes 1,000 again.

## The picture

A program has no front to photograph, and no address of a picture was seen. Dell's brochure shows the pages of the portal and is the place to look. Use a drawn list with invented names, and never a real password, not even in the drawing. Do not copy anything.

## The map

On the left stand a thousand laptops in rows. **On each hangs a small padlock, and no two have the same colour.** In the middle lies a big open book with one line for each laptop. **Every line ends in a covered field, and a finger lifts just one of the covers.** The book stands on a pillar with the name of the subscription on it. At the edge, a group of laptops is carried out of the door. **Their padlocks are still on.** In a corner hangs the old way for comparison: one key, and a hundred padlocks of the same colour. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `list`. **Ledger:** 1,000 PCs: own password in the list, a password outside the list, no password. The total is 1,000 on every step.

| Step | What happens | In the list / outside / none | One password that gets out opens |
|---|---|---|---|
| 1 | 100 PCs have an old common password, the others none | 0 / 100 / 900 | 100 PCs |
| 2 | The rule goes out. It reaches all but those with the old password | 900 / 100 / 0 | 100 PCs |
| 3 | The old password is taken away by hand, PC by PC | 1,000 / 0 / 0 | 1 PC |
| 4 | 50 PCs are sold and removed from the management. Nobody cleared their passwords first | 950 / 50 / 0 | 1 PC |
| 5 | The subscription is ended, and nobody has a copy of the list | 0 / 1,000 / 0 | 1 PC |

Step 3 makes the claim, and it needs step 2 to be honest: the PCs with the old password are the dangerous ones, and they are the very ones that the rule does not reach. Step 5 is the cost. No password has changed, and there is nobody left who can say what it is.

## Components, builds and tour

- **Categories:** PCs, password, list, earlier passwords, rights, Intune, Dell's small program, copy elsewhere, sale.
- **Builds:** A new company whose PCs have never had a password. An old one with three common passwords from three mergers. A company that changes from Intune to another program and clears the passwords first.
- **Signature step:** `one-leak-one-pc`
- **Question:** A company ends its Intune subscription. What becomes of the BIOS passwords in its PCs? A: they are deleted. B: they stay, and nobody can look them up any more. C: they go back to the old common one. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- The rule never changes a PC that already has a password from somewhere else.
- After step 3 no password opens more than one PC.
- Removing a PC from the management never removes its password. Only clearing it first does.

## Open questions

- Are the 50 sold PCs still readable in the portal, or only through Microsoft's interface? Microsoft says that they can be read there. For the portal it was not seen.
- What does Dell ask for when it is to unlock a PC after step 5? A proof of purchase is likely, but nothing was read about it.
- Who may open the list? One of the articles speaks of a right for single PCs and one for all of them. A build with a careless right would be instructive.
