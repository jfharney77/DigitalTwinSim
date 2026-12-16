# TI-097 DellPowerEdgeR470: an A3 "supported" is only true with small DIMMs, no GPU and two supplies, and the validator asks about none

- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The validator says "Every rule read is met" for warm-room builds while three rules the twin has read are never evaluated.
Add those inputs and let each one refuse.

## Current state
`DellPowerEdgeR470/backend/app/engine.py`: `Config` is `(cpu, cage, fan, heatsink, ambient)`. `validate(Config("6521P", "e3s-8",
ambient="A3"))` returns `status='supported'`, `reason='Every rule read is met.'`.
`matrix.py` writes the conditions into each A3/A4 cell note ("no RDIMM of 128 GB or more, no GPU, two PSUs") and `README.md` records
them from Dell's thermal air restrictions page (read through a summary). The reason string drops the note.

## Proposed design
Engine: add `dimm_gb` (64 default), `gpu` (False), `psus` (2) to `Config`, with defaults that keep every current answer.
At A3 or A4, after the processor limit: DIMM of 128 GB or more refuses with rule `memory`; a GPU or DPU refuses with rule `gpu`; one PSU
refuses with rule `psu`. A supported A3/A4 verdict's reason lists the conditions it was checked against.
API: the same three query fields on `GET /api/validate`; `GET /api/options` if added, or an additive list.
UI: three controls beside ambient, greyed with "does not matter at 35 C" at A2 (only if A2 truly has no such rule: the twin has read none,
so say "no 35 C rule read").
Trace: the eleven steps keep their verdicts and labels. Only step 8's reason text changes to name the conditions, which changes the digest
once for a stated reason.

## Implementation steps
1. Re-read the air-restrictions page by eye; the README says the fetch tool summarised it.
2. Add the fields, the three rules, and a `conditions` list on `Verdict`.
3. Extend the 1,440-configuration sweep to the new dimensions.
4. UI controls, prose, digest accept.

## Acceptance criteria
- The same A3 build with `dimm_gb=256`, `gpu=True` or `psus=1` is `not_supported`, naming the rule and table.
- At A2 the three fields change no verdict.
- No A3/A4 `supported` reason says "every rule" without listing the conditions checked.
- Adding a GPU or removing a PSU never turns a refusal into support.
- Default verdicts for all existing query strings are unchanged in `status`, `rule` and `limit_w`.

## Sources to confirm
- R470 ISM "Thermal air restrictions", A3 and A4: the exact RDIMM size wording, GPU/DPU line and PSU line; also whether other lines there
  (PCIe cards, OCP, BOSS) should be added. The R760xs and R6725 lists have such lines; do not assume the R470's matches.

## Risks
- The summarised read may have dropped conditions, so even the new reason must say which page and how it was read.
- Keep the scope to verdicts; do not invent GPU heat effects at A2.
