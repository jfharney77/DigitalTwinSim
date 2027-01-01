# Dell OpenManage Ansible Modules: ask for a state and not for a step, so that running it twice changes nothing

- **Twin:** [`DellOpenManageAnsible/`](../DellOpenManageAnsible/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellOpenManageEnterprise` compares firmware with a list and closes the gap at a chosen hour. The spec for `DellOpenServerManager` puts a common language into the server. This one is about how to ask, and what happens when you ask again.

## The idea

A list of steps is only right for a server that stands where the author thought. Run it again and it does everything again. These modules are used the other way round. The file says how the server should be: this boot mode, this power profile, that user. The module looks, and does what is missing. If nothing is missing, it does nothing. So nobody has to remember which of 200 servers were done before the network broke. You run it again. That is a great comfort and it has two edges. Setting a thing in the BIOS needs a restart, and unless the file says otherwise the restart is now. And a mistake in the file is a state too. All 200 will reach it.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Free modules under the GPL licence, for setting up and updating PowerEdge servers through iDRAC and OpenManage Enterprise, with nothing installed on the server | read from Dell, summarised ([KB 000177308](https://www.dell.com/support/kbdoc/en-au/000177308/dell-emc-openmanage-ansible-modules), changed on 6 May 2026) |
| The BIOS module can be run as a trial that changes nothing | read in the documentation, summarised ([idrac_bios](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_bios_module.html)) |
| Changes are applied at once unless told otherwise, and that restarts the server. The other choices are the next restart or a time window | read from the same page |
| It waits for the result for up to 1,200 seconds | read from the same page |
| One action, resetting the BIOS, always reports a change | read from the same page |
| Running it twice with the same file changes nothing the second time | this is Ansible's own rule, from memory. Dell has a paper on it, which did not open. Check each module before building |
| 200 servers. 35 are not as wanted, and 5 cannot be reached | illustrative |

**Added up:** 160 + 35 + 5 = 200.

## The picture

This is a program without a window. Its picture is a file and the lines it prints. No address was seen, and Dell's page speaks of two videos. The twin draws the file itself, in its own words. Show Dell's documentation as a link (skill, step 8). Do not copy it.

## The map

On the left **the file, six lines long, that says how a server should be**. In the middle one computer with two arrows for every server: **one that looks and one that changes**. On the right 200 small servers in rows, green when they are as asked. Below the counter that Ansible prints: right already, changed, not reached. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `desired`. **Ledger:** servers: as the file asks, different, not reached. The total is 200 on every step. Beside it: servers that were changed and restarted in this run.

| Step | What happens | As asked / different / not reached | Restarted |
|---|---|---|---|
| 1 | A trial run. It looks and touches nothing | 160 / 35 / 5 | 0 |
| 2 | The real run, at eleven in the morning. The file does not say when, so 35 servers restart now | 195 / 0 / 5 | 35 |
| 3 | The same again, by mistake | 195 / 0 / 5 | 0 |
| 4 | The five are back on the network. The same file once more | 200 / 0 / 0 | 5 |
| 5 | Somebody mistypes one word in the file. Every server becomes exactly what it says | 200 / 0 / 0 | 200 |

Step 3 makes the claim. It is a step in which nothing happens, and that is its worth. Steps 2 and 5 are the cost. The remedy for both is step 1, and a line in the file that says when.

## Components, builds and tour

- **Categories:** the file, the list of servers, modules for BIOS, users, network and firmware, trial runs, when a change is applied, the way through iDRAC, the way through OpenManage Enterprise, secrets.
- **Builds:** A cloud firm that sets up forty servers a week and never opens a screen. A clinic with six servers, where a person with a list is quicker, and safer than a file nobody reads.
- **Signature step:** `twice-is-the-same-as-once`
- **Question:** The run stopped half way through 200 servers. What do you do? A: find out which were done. B: run it again. C: undo it first. Answer: B.

## Tests that only this twin has

- The three figures add to 200 on every step.
- A second run with the same file restarts nobody. The test tries it from every starting state.
- A trial run changes no server.
- With "at the next restart" chosen, a run restarts nobody, and the servers are not counted as asked until they have restarted.

## Open questions

- Which modules keep the rule. One action is documented as an exception, and there may be more. The page should name them.
- Dell's article names iDRAC 7, 8 and 9. Whether the newest servers with iDRAC10 are covered has to be read in the change log.
- How many servers Ansible works on at once. If it takes five at a time, step 2 has more of an emergency brake than the table shows.
