# IMP-159 NvidiaBlueField3: five gates on the host's side, open as shipped and shut only after the power cycle

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaBlueField3/frontend`

## Problem
The host's policy holds in Zero Trust mode and not in the mode the card ships in. That mode, `dpuMode`, is a line in `TenantCounters.tsx` and is not on the map. At step 3 the operator sets the restriction, and it takes effect only when the card is power cycled at step 4. The map does not distinguish the two.

The attempt arrows from DCI-201 show refusals afterwards, and they are crowded. In `e2e/artifacts/NvidiaBlueField3/phase-compromise.png` six dark labels ("RShim · refused" and so on) lie across the host memory block and the dashed host outline, and red lines run through them to the link.

## Proposed change
Add a band under the map with five gates in a row: RShim, firmware flash, port ownership, counters, tracer. A gate is open (leaf swung aside) when `dpuMode` is "dpu", shut when it is "zero-trust", and shut with a dashed leaf and the words "set, not yet in force" when the phase is "lockdown" and the mode is still "dpu". With no power the gates are absent.

When root tries, each attempt's arrow ends at its gate: stopped at a shut leaf, or through an open one, from the attempt's `outcome`. The labels move from the host memory block to the gates. On the map a single line from the host to the link remains, with a count of attempts. Forbidden traffic is not a management channel, so its arrow stays at the packet pipeline.

In the scenario where the card is left in DPU mode the same five gates stand open and all five arrows pass.

## Implementation steps
1. Add a pure helper from `dpuMode`, `phase` and attempts so far to five gate states, keyed by `Channel`.
2. Draw the band below the map, following the way `AuthorityLedger` extends Hyperion's view box.
3. Remove the five channel labels from the map; keep `data-attempt` and `data-outcome` attributes on the new arrows.
4. Update the key and the accessible description.

## Acceptance criteria
- At step 3 the gates read as pending and at step 4 as shut.
- Arrow outcomes match the trace in both scenarios.
- No attempt label overlaps a region on the map.
- The state of a gate is clear in greyscale; smoke, flowpath and keyboard runs pass.

## Risks
The five names are those NVIDIA lists, but the gate is a metaphor and the key should say so. Tests or smoke selectors may rely on the present arrows' place. A taller view box changes the map's height on the page, so the tour should keep the present framing.
