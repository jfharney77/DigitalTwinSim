# IMP-093 Record GPU's measured peak power against the kernel that drew it

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** `GPU/backend/app/live_store.py`, `GPU/backend/tests/test_power.py`

## Problem
When a live session stops, `LiveHub` writes its highest sampled wattage into `sessions/measurements.json` as `peak_power_w`, with a kernel name. It keeps the two separately: `_peak_power_w` is the maximum over every sample after the first launch, and `_kernel_last` is whichever kernel launched most recently.

Reproduced against a temporary sessions directory: launch `heavy`, sample 110 W, launch `light`, sample 30 W, stop. The stored record was

`{"value": 110.0, "kernel": "light", ...}`

so the calibration says `light` drew 110 W. `Counters.tsx` reads this measurement and sets it against the simulator's figures, and `measurements.json` is tracked in git, so the wrong pairing is kept and shared. It also enters the metric's history.

## Proposed change
Track the peak together with its kernel: when a sample raises the peak, store the sample's wattage and the name of the kernel launched last before it. Record that pair at stop. A `kernel_progress` event should also update the current kernel, since a long kernel's samples arrive before its closing launch; today they are credited to the previous kernel or, for the first kernel of a session, ignored.

## Implementation steps
1. Replace `_kernel_last` with `_kernel_current` and `_peak_kernel` in `live_store.py`, and reset both in `stop_session`.
2. Set `_kernel_current` on `KernelProgressEvent` and `KernelLaunchEvent`.
3. Set `_peak_kernel` where `_peak_power_w` is assigned.
4. Add tests to `test_power.py`: the two-kernel case above, and samples arriving during progress events before the first launch.

## Acceptance criteria
- The two-kernel case records `value: 110.0, kernel: "heavy"`.
- Samples during the first kernel's progress events produce a calibration naming that kernel.
- A session with samples and no kernel still records nothing.
- Existing tests in `test_power.py` pass.

## Risks
The probe posts its closing launch after the kernel ends, so a sample between two kernels is still credited to the earlier one; telling an idle sample from a busy one would need timestamps from the probe. Records already in `measurements.json` cannot be checked after the fact.
