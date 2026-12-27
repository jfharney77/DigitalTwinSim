# TI-065 NvidiaBlueField3: The hardware pipeline carries long connections, and short ones land every first packet on the Arm cores
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace shows one flow of a million packets: one goes to the Arm cores and the rest stay in hardware. That ratio is a property of the traffic. Add a planner that shows where the 16 cores become the limit.

## Current state
- `NvidiaBlueField3/backend/app/engine.py`: `FLOW_PACKETS = 1_000_000`; the `firstpacket` and `offload` steps send 1 packet to software and the rest to the pipeline.
- `DPU_ARM_CORES = 16`; the twin assigns illustrative cores to the software tasks (`_TASK_SPECS`), 5 in total.
- Nothing models new connections per second or a slow-path limit. DCI-201 draws the 51-of-1,007,001 count and keeps the same traffic.

## Proposed design
- Pure module `slowpath.py`:
  - `pps = line_rate / (8 × wire_bytes)`.
  - `new_flows_per_s = pps / packets_per_flow`.
  - `arm_capacity = free_cores / seconds_per_new_flow`.
  - `break_even_packets = pps / arm_capacity`.
- Worked case: 400 Gb/s of 1,538-byte frames is 32.5 M packets/s. With 11 free cores and an estimated 20 µs of core time per new flow, the cores accept 550,000 flows/s, so flows shorter than about 59 packets cannot run at line rate.
- At 1,000,000 packets per flow the same link needs 33 new flows/s.
- A slider for packets per flow and frame size; a gauge of Arm cores needed against free; delivered rate = min(line rate, capacity × packets × bits).
- Connection setup also depends on hardware rule-insertion rate; show it as a second, separately labelled ceiling only if a figure is sourced.
- The default trace stays byte-identical.

## Implementation steps
1. Add `slowpath.py` with cores taken from the existing constants (16 minus the busy 5).
2. Route `GET /api/slowpath` and a panel on the trace page beside the offload step.
3. Leveled explanation; a use-case line for short-request services against bulk storage.
4. Tests.

## Acceptance criteria
- At `packets_per_flow = 1` every packet is a slow-path packet.
- Delivered rate never exceeds line rate and is monotonic in packets per flow.
- At break-even, cores needed equals cores free.
- The free-core figure follows `_TASK_SPECS`, not a second constant.
- The module is pure.

## Sources to confirm
- Core time per new flow is an estimate; NVIDIA's DOCA flow or vSwitch offload pages may publish a connection-setup rate, which should replace it after being read.
- 400 Gb/s applies to the fastest BlueField-3 models; confirm against the card the anatomy draws.
- Line rate for small frames has its own pipeline limit, not modelled here.

## Risks
- One number for slow-path cost hides conntrack, logging and encryption setup. Present the result as a shape with a break-even, not a benchmark.
- Readers may apply it to the policy-drop case; forbidden flows take the same first-packet path, which is worth one sentence.
