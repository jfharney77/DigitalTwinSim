# IMP-108 DellPowerEdgeR760: keep parts that have come up visibly on, so the finished server does not look half switched off

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerEdgeR760/frontend`, `DellPowerEdgeR760/backend/app`

## Problem
The twin's lesson is an order of waking: standby power, then the management computer, then the host. The map shows only the parts busy at this step and forgets the rest. In `e2e/artifacts/DellPowerEdgeR760/poweron-phase-post.png`, during memory training, the supplies, fans and iDRAC are drawn exactly as they were with the AC unplugged, although the trace gives 260 W and fans at 50%. At "Steady state" the memory, risers, drives and both supplies look off.

`ChassisView.tsx` takes one `active` set from `activeRegions`. Nothing distinguishes "off", "on" and "working now". This is different from the lit outline itself, which is right.

## Proposed change
Three states. Off: dark fill and a thin broken outline. On: the part's normal fill with a small filled dot in its corner. Working now: the present highlight. Parts fed by the standby rail before the main rails come up carry a half-filled dot, so steps 1 to 3 show iDRAC awake inside a server whose processors are dark.

By steady state every part has a dot. In the warm reboot no part ever goes off, and in the DIMM-swap story everything goes dark at "AC pulled" and wakes again in the same order. Those three pictures explain why the three boots take different times.

## Implementation steps
1. Add a `power_state` map to each step (region id to `off`, `standby` or `on`), built in the engine beside `activeRegions`.
2. Set it from the story already told: supplies, power distribution and iDRAC on standby; the rest with or after the main-rails step.
3. Draw the three states in `ChassisView.tsx`, and add two rows to the legend.
4. Accept the golden digest with the reason.

## Acceptance criteria
- In the cold boot no processor or DIMM is on before the main-rails step.
- No part returns to `off` except where the phase is `off`.
- In `warm-reboot` every part is on at every step.
- At the last step of all three scenarios every part is on.
- States can be told apart in greyscale.

## Risks
The order within the main-rails steps is a teaching simplification, so the field's docstring must call it illustrative. `battery` is a coin cell and is never off; leave it without a dot. The state cannot simply be accumulated from `activeRegions`: fans light only on the step about them, and the backplane lights during inventory, before the main rails are up.
