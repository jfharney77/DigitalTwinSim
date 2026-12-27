# DCI-292 Dell Pro Max 14 Premium (MA14250) in PhysicsClient: the Pro Max 14's parts in a shell 4.9 mm thinner at its peak, 7 % smaller and 180 g lighter, so the skin cap, not the adapter, sets the sustained watts, and under that cap the $980 RTX PRO 2000 is about 17 % faster than the $680 RTX PRO 1000, not the 30 % its core count suggests

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-14

## Summary

The Dell Pro Max 14 Premium (model MA14250) is the thin member of Dell's
14-inch workstation pair. dell.com sells it with the same class of 45 W
Intel Core Ultra H processor, the same 72 Wh battery and the same 100 W or
130 W USB-C adapters as the Pro Max 14 (MC14250, DCI-157), but in a smaller
and thinner shell, and with bigger GPU options: NVIDIA RTX PRO 1000 or RTX
PRO 2000 Blackwell, where the MC14250 page lists only the RTX PRO 500.

That makes it the suite's cleanest case of a lesson PhysicsClient already
has the machinery for and no preset exercises: **when the shell is the
limit, a bigger GPU buys less than its spec sheet says.** Both RTX PRO
options top out at the same 115 W (NVIDIA's range, "including the Dynamic
Boost algorithm"), and both will be held far below that by the skin cap in a
19.7 mm chassis. At a fixed power cap a wider GPU runs at a lower clock, and
by the twin's own DVFS exponent (2.5) its lead shrinks from the 30 % of its
core count to about 17 %.

## Motivation

- PhysicsClient's skin governor (`engine.py`, "Skin governor (overrides
  everything, spec 07)") is the only thing standing between a thin laptop
  and its parts, but every laptop preset today is a 16- or 18-inch chassis
  where the adapter or the power limits bind first. DCI-157 adds a 14-inch
  shell and has to re-derive the skin ceiling for it; this item reuses that
  derivation and shows the same parts in a smaller box.
- It turns a buying question into physics: is the $980 RTX PRO 2000
  upgrade worth $300 over the RTX PRO 1000 in this laptop? The answer
  depends on watts the shell allows, not on core counts.
- The MA14250 is named nowhere on either branch, in this catalog or in
  `future_enhancements/` (searched "MA14250", "14 Premium" and "Pro Max 14
  Premium"; the only "14 Premium" in the repo is DellPro14Premium, the
  PA14260 business laptop).

## Facts (read 2026-12-14)

**dell.com, US product page "Dell Pro Max 14 Premium Laptop"** (model
MA14250; the fetch tool served a stored copy dated 2026-12-09; the page
showed a "technical issue" notice on its buy button):

| Fact | Value |
|---|---|
| Processor | Intel Core Ultra 7 265H vPro Enterprise "(24MB, 16 cores, 16 threads, up to 5.30 GHz Turbo, 45W)"; Ultra 9 285H, 45 W, +$60 |
| Graphics | Intel Arc 140T integrated (base); NVIDIA RTX PRO 1000 Blackwell 8 GB GDDR7 (+$680); RTX PRO 2000 Blackwell 8 GB GDDR7 (+$980). No GPU wattage on the page |
| Battery | "4 cell, 72Whr, Express Charge Capable battery" |
| Adapters | 100 W USB-C (base), 105 W USB-C, 130 W USB-C (+$20) |
| Weight | "Starting weight: 3.55 lb (1.61 kg)" |
| Size (OLED) | 18.91 mm rear and front, 19.72 mm peak; 310.60 × 212.46 mm |
| Size (FHD) | 19.32 mm rear and front, 20.12 mm peak; same footprint |
| Display | 14" WUXGA 400 nit 60 Hz (base); 14" 2880 × 1800 OLED touch, 400 nit, DCI-P3 100 % (+$200) |
| Memory | 64 GB LPDDR5x up to 8533 MT/s onboard (base); 32 or 16 GB options |
| Ports | 2× Thunderbolt 5 (80/120 Gbps), 2× Thunderbolt 4 (40 Gbps), all with DisplayPort 2.1 and Power Delivery |
| Price | $5,032.00 for the base configuration shown |

**NVIDIA, "NVIDIA RTX PRO Laptop GPUs" comparison page (en-gb):**

| GPU | Graphics power | Memory | CUDA cores | AI TOPS |
|---|---|---|---|---|
| RTX PRO 500 Blackwell | 35-75 W | 6 GB GDDR7, 96-bit | 1,792 | 294 |
| RTX PRO 1000 Blackwell | 35-115 W | 8 GB GDDR7, 128-bit | 2,560 | 440 |
| RTX PRO 2000 Blackwell | 45-115 W | 8 GB GDDR7, 128-bit | 3,328 | 572 |

Footnote: "Maximum possible power consumption including the Dynamic Boost
algorithm. For system specific GPU TGP, please consult your OEM/solution
provider."

**Against the Pro Max 14 (DCI-157's reading of dell.com):** 1.79 kg; 14.79
mm front, 18.90 mm rear, 24.65 mm peak; 313.0 × 227.3 mm; Thunderbolt 4
only; RTX PRO 500 listed.

| | MC14250 | MA14250 | Change |
|---|---|---|---|
| Footprint | 71,145 mm² | 65,990 mm² | −7.2 % |
| Peak height | 24.65 mm | 19.72 mm | −4.93 mm (−20 %) |
| Weight | 1.79 kg | 1.61 kg | −180 g |
| Biggest GPU option | RTX PRO 500 (75 W max) | RTX PRO 2000 (115 W max) | +40 W of ceiling |

Open, and to stay open in the twin until read: the GPU power Dell
configures in this chassis, the processor's sustained limit here, which
adapter ships with which GPU, and the operating range.

## Current state

- `PhysicsClient/backend/app/presets.py`: `PM14_100W` and `PM14_130W`
  (DCI-157, In progress after `15ddf9c5`; their source module
  `app/pm14.py` is missing from that commit): `product="promax"`,
  `cpu_pl1_w=45`, `gpu_tgp_w=50`, 72 Wh, 100 or 130 W.
- `PhysicsClient/backend/app/engine.py`: the skin governor computes
  `t_skin_ss = ambient + internal_heat × skin_r_th / lap_block` with
  `skin_r_th = 0.10 K/W` (estimate, one value for every laptop) and cuts
  CPU and GPU limits by `skin_clamp` when `governed > skin_cap_c` (46 °C).
  The GPU's speed under a power cap is not modelled; `gpu_tgp_w` is a
  power tier, and throughput follows utilization.
- `DeviceConfig` has no shell area, so every laptop shares one `skin_r_th`.

## Proposed design

### 1. Shell area sets the skin resistance

Add `shell_area_mm2: float | None` to `DeviceConfig`. When set,

```
skin_r_th(shell) = skin_r_th_ref × (area_ref / area)
```

with `area_ref` the shell DCI-157 calibrates (the MC14250's 71,145 mm²) so
DCI-157's numbers are unchanged. The MA14250 gets 0.928 of the MC14250's
sustained heat ceiling at the same skin cap and room. Peak height (airflow
through a thinner fan stack) is **not** modelled; the spec says so, and the
sensitivity sweep (DCI-050) gets a second, estimated factor for it so the
reader can see how much a guess would move the answer.

### 2. A capped GPU's speed from its width

Add `gpu_cores: int | None`. When the GPU is power-limited below its
maximum clock, the twin's DVFS rule (dynamic power ∝ N·f^α, α = 2.5, the
same `dvfs_exponent` PhysicsCompute and DCI-084 use) gives the clock a
wider part can hold at the same watts:

```
f ∝ (P / N)^(1/α)      throughput ∝ N · f ∝ N^(1 − 1/α) · P^(1/α)
```

So at equal capped power the RTX PRO 2000 against the RTX PRO 1000 runs at

```
(3328 / 2560)^(1 − 1/2.5) = 1.30^0.6 = 1.17
```

**about 17 % faster, not 30 %**, while both are capped; the gap returns
toward 30 % only where neither card is held below its clock ceiling, which
this shell never allows on a long render. The idle and memory-bound share
(PhysicsCompute's `mem_bound_fraction`) shrinks the gap a little further
and is applied the same way.

### 3. Presets and scenario

- `PMP14_1000_130W` and `PMP14_2000_130W`: 265H, 72 Wh, 130 W adapter,
  `shell_area_mm2 = 65_990`, `gpu_cores` 2,560 and 3,328, the same
  configured `gpu_tgp_w` estimate on both (the open question above).
- `PMP14_2000_100W`: the base adapter, for the existing
  `undersized-charger` lesson.
- Guided scenario **"Same watts, wider chip"**: a 20-minute `render`
  workload on the two GPU presets side by side (`compare_preset_id`), with
  the questions "Which limit binds after five minutes?" (the skin cap) and
  "Why is the 2000 not 30 % faster?" (the clock it can hold).
- A second comparison against `PM14_130W` (DCI-157) with the same GPU
  power: the thinner shell reaches the skin cap first.

## Implementation steps

1. Read Dell's MA14250 owner's manual and setup-and-specifications PDF
   (support site) for the GPU power per option, the adapter per
   configuration and the operating range; record every figure in
   `PhysicsClient/sources.json` with the date. Re-open the dell.com page
   live to confirm price and options (today's read was a stored copy).
2. Land DCI-157 first (its missing `app/pm14.py` included), because this
   item calibrates `area_ref` on its shell.
3. Add `shell_area_mm2` and `gpu_cores` with a property test: with both
   `None`, every golden trace is byte-identical.
4. Add the capped-throughput rule with a unit test pinning 1.17 ± 0.01 for
   3,328 against 2,560 cores at α = 2.5, and 1.30 when neither is capped.
5. Add the three presets, the scenario and its two questions; add the
   product to `ProductGallery` with the dell.com price, options and date.
6. In `DeviceView`, label the binding limit on the GPU ("skin cap") so the
   reader sees why both cards sit at the same watts.

## Acceptance criteria

- On the "Same watts, wider chip" scenario both GPU presets settle at the
  same GPU watts within 1 W after five minutes, with `pl_state =
  "skin-limited"`.
- The RTX PRO 2000 preset's render throughput is 1.15 to 1.19 times the
  RTX PRO 1000 preset's while both are skin-limited.
- At the same GPU power and room, the MA14250 shell reaches 46 °C sooner
  than DCI-157's MC14250 shell, and its sustained total heat is 0.928 of
  it.
- Every number in the product card cites dell.com or nvidia.com with a
  date; every estimate is flagged.

## Effort estimate

**L, about 1 to 1.5 days.** Two small model extensions with tests (shell
area, capped throughput), three presets, one guided scenario with
comparison, a gallery card and a sources pass; plus one real read of Dell's
PDFs, which DCI-157 showed can take a while when the support site returns
empty pages to a fetch.

## Risks

- **The configured GPU power is unknown.** NVIDIA's 35-115 W and 45-115 W
  ranges are not what Dell sets in this shell. The 17 % result holds at any
  equal cap; the absolute frame rates do not, and the twin must say so.
- **Area is not the only geometry.** A 20 % lower peak height likely costs
  fan airflow too; scaling by area alone probably flatters the thin shell.
  The sensitivity sweep should carry that factor as an estimate.
- **DVFS exponent.** 2.5 is the suite's estimate; at α = 2 the gap is
  14 %, at α = 3 it is 19 %. Show the band.
- **Dependency.** DCI-157 is In progress with missing files; this item
  waits for it.

## Status history

- 2026-12-14: Proposed (00:00 ET slot). Product confirmed on dell.com's US
  page (stored copy dated 2026-12-09, served 2026-12-14) and GPU ranges on
  nvidia.com's comparison page; no match for MA14250 on either branch.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
