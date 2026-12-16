# DellProMaxPlus — on-device inference digital twin (fifteenth component)

A digital twin of the **Dell Pro Max 16 Plus** with the **Qualcomm AI 100 PC
Inference Card** — the first mobile workstation to ship an enterprise-grade
*discrete* Neural Processing Unit. Two AI-100 NPUs, 32 AI cores, roughly
450 TOPS of 8-bit compute (as reported), and 64 GB of dedicated on-card AI
memory (two 32 GB LPDDR4x banks, one per NPU). The card takes the place of a
discrete GPU. Dell demonstrated a 109-billion-parameter Llama 4 Scout model
generating text on this machine with no internet connection and no server
behind it (Dell Technologies World, May 2025); the machine shipped on
20 November 2025 with Ubuntu 24.04 LTS, Windows 11 announced to follow.

The counterpart to this repo's datacenter twins. Where the XE9712, IR7000,
Exascale, and SN6000 twins answer "how do you build a machine large enough
to train a frontier model", this one answers the question that comes after:
what happens when the model is small enough to live on the laptop.

## The one idea

**The weights never move.**

Every other accelerator twin in this repo is a story about transfer. The
XE9712 fuses 72 GPUs precisely so gradients can cross between them at
1.8 TB/s. The SN6000 exists to carry traffic between racks without dropping
it. The Exascale rack answers a read from four data servers at once. All of
them are fighting the same fight: the data is somewhere else, and getting it
here is the problem.

A discrete NPU with its own memory declines the fight. The model is compiled
offline into a container built for this specific silicon, streamed across
PCIe exactly once, and from then on it is simply *there* — 61 GB resident in
64 GB that belongs to the card and to nothing else. Generation reads it in
place. The bus goes quiet. The host CPU has nothing to do. And because
nothing is being fetched from anywhere, the network can be disconnected
without changing a single number, which is the last step of the trace and
the entire commercial argument: the data never leaves the machine because it
never had to.

`linkGbps` is nonzero during exactly one phase, and `test_engine.py` asserts
it.

## What it shows

- **Inference in motion** (`/`) — the life of a model on this machine:
  ahead-of-time compile, 61 GB crossing PCIe once, residency, prefill
  (compute-bound), decode (memory-bound), sustained generation at flat
  wattage, and finally the network disconnected with nothing changing.
- **Inside the machine** (`/#anatomy`) — the inference path drawn around one
  boundary: host CPU, system memory and the model library on the left; the
  PCIe strip in the middle; two AI-100 NPUs and 64 GB of AI memory on the
  right. The dashed weights path is derived from region kinds, so a
  different card is data, not code.
- **Components & options** (`/#components`) — platform, discrete NPU card,
  host processor, system memory, model library, other accelerators on board,
  toolchain, models that fit, thermal and power, deployment and security.
- **Use cases** (`/#usecases`) — regulated case review on material that
  cannot leave the building, an agent development loop with no metered API,
  and a field engineer where there is no connectivity at all.

## Context that fits (`GET /api/context`)

The panel beside the trace turns the 3 GB of headroom into tokens of context
(`backend/app/context.py`, pure). At 196,608 bytes a token (48 layers, 8 KV
heads of dimension 128, 16-bit keys and values) it holds 15,258 tokens, or
12,715 with 0.5 GB kept back for the runtime. If the 36 chunked layers kept
only 8,192 tokens of cache each, it would hold 36,459 (97,494 with an 8-bit
cache). Qualcomm's public export code, as read on 12 December 2026, allocates
one cache length for every layer, so the full cache is the default. Decode
slows from 22 tokens/s as the cache is read with the active weights: 21.1 at
2,048 tokens, and 17.0 at 32,768 under the chunked pattern. The trace itself
is unchanged. All of this is estimated from the model's shape; nothing was
measured on the card.

## Does the model fit? (`GET /api/fit`)

A table on the components page (`backend/app/fit.py`, pure): 4, 4.25, 4.5,
6.25 (MXFP6) and 16 bits a weight, the size of a 109B and a 120B model at
each, and the largest model that leaves 0.5 GB for the runtime and 1.61 GB of
cache for 8,192 tokens (110B at 4.5 bits, 116.5B at 4.25). The cache uses the
109B model's shape. The trace and `/api/context` are unchanged.

## Run

```
./DellProMaxPlus/scripts/start_all.sh   # backend :8013, frontend :5186
./DellProMaxPlus/scripts/stop_all.sh
```

`start_all.sh` creates the backend venv, installs dependencies, starts
uvicorn in the background (logs to `logs/backend.log`), and runs Vite in the
foreground — Ctrl-C stops both. Then open <http://localhost:5186>.

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`

Vite proxies `/api` → `http://localhost:8013`. If that port is taken by
another twin, run the backend elsewhere and point Vite at it:
`API_TARGET=http://localhost:8113 npm run dev`.

Trace endpoint is `GET /api/inference`, returning `InferenceResponse`;
`/api/anatomy`, `/api/catalog`, and `/api/usecases` follow the same shape as
the other twins.

## Key invariants (backend/tests/)

- Engine purity (AST-checked); the playback clock lives in `App.tsx`.
- Phase order `off→compile→load→resident→prefill→decode→sustained→offline`
  never regresses.
- **The weights cross the link exactly once** — `linkGbps > 0` during the
  load phase and during no other phase. The defining property.
- **Never evicted** — `weightsResidentGb` is monotonic, reaches the full
  model, and stays exactly there. No paging is what makes the thousandth
  token arrive as predictably as the first.
- **The host is idle during generation** — no host-side region (CPU, system
  DRAM, SSD) is active once tokens are flowing. The counterpart to the
  Exascale twin's "metadata leaves the data path".
- **Sustained power never throttles** — from the first generating step,
  wattage holds within 10% of peak. The discrete-NPU claim versus a laptop
  GPU that spikes and then sags.
- **Disconnecting the network changes nothing** — the final step is a
  non-event, by construction.
- **Loading the model is the longest stage** (unique max `cycleCost`), and
  its cost is paid per model rather than per prompt.
- Geometry carries the lesson: every host-side region lies strictly left of
  the PCIe strip and every card-side region strictly right of it
  (`test_anatomy.py::test_the_boundary_is_drawn_and_the_sides_are_separate`).
  The AI memory spans both NPUs and is the largest block on the card,
  because capacity — not TOPS — is what decides which models run.

## Honesty notes

- Wattages, rates, and timings are illustrative but plausible; favor a
  correct mental model over measured numbers (project scope guardrail).
- Dell's product brief states the ceiling as "up to 120B (with MXINT4)", so
  four-bit weight storage is Dell's own figure. The 61 GB resident size for a
  109B model is this twin's arithmetic from that, not a published file size.
  Dell's FP16 claim is about the *arithmetic*, not the storage —
  the twin says so explicitly rather than blurring the two, because only the
  storage decision is what makes the model fit.
- That arithmetic does not reach 120B. 61 GB for 109B is 4.48 bits a weight,
  and at 4.5 bits 120B is 67.5 GB; at 4.25 bits it is 63.75 GB, inside the
  0.5 GB runtime reserve. The twin says 120B is Dell's figure. 4.5 is an
  assumption: MXINT4 is not one of the four OCP Microscaling formats and no
  published layout for it was found (12 December 2026). See "Does the model
  fit?" below.
- Corrected in the September 2026 fact-check: the 64 GB is 2 × 32 GB (one bank
  per NPU, presented to the host as two devices), still drawn as one block
  because a large model is sharded across both; host memory is DDR5 on a
  CAMM2 module, not LPDDR5X; the card replaces the discrete GPU rather than
  sitting beside one; the host's integrated NPU is 13 TOPS (Intel), not ~50;
  Dell lists no single-NPU card, so that catalog entry is now a way of using
  one NPU's 32 GB; the 18-inch card option is labeled reported (PCMag), not
  confirmed; ~450 TOPS and 75 W are trade-press figures and labeled so;
  battery operation of the card is an assumption and labeled so.
- The only shipped visual is `frontend/public/promax-npu.svg`, a
  self-contained schematic drawn for this project with an honest credit
  line — not a Dell or Qualcomm product image.

## Sources

- [Dell — Reimagining AI: discrete NPU power with Dell Pro Max](https://www.dell.com/en-us/blog/reimagining-ai-discrete-npu-power-with-dell-pro-max/)
- [Dell Pro Max Plus 16 with Qualcomm AI 100 — product brief (PDF)](https://www.delltechnologies.com/asset/en-us/products/workstations/briefs-summaries/dell-pro-max-plus-workstation-with-qualcomm-npu-brief.pdf)
- [Dell Pro Max 16 Plus — product page](https://www.dell.com/en-us/shop/dell-laptops/dell-pro-max-16-plus-laptop/spd/dell-pro-max-mb16250-laptop)
- [StorageReview — Pro Max 16 Plus with Qualcomm AIC100 review](https://www.storagereview.com/review/dell-pro-max-16-plus-with-qualcomm-aic100-review-excellent-workstation-experimental-accelerator)
- [Laptop Mag — Dell's new laptop ditches the GPU for a discrete NPU](https://www.laptopmag.com/laptops/dells-new-laptop-ditches-gpu-for-npu)
- [Phoronix — shipping on Ubuntu 24.04 ahead of Windows 11](https://www.phoronix.com/news/Dell-Pro-Max-With-Qualcomm-NPU)
- [Intel — Core Ultra 9 285HX specifications](https://www.intel.com/content/www/us/en/products/sku/242297/intel-core-ultra-9-processor-285hx-36m-cache-up-to-5-50-ghz/specifications.html)
- [Hugging Face Transformers: Llama 4 text configuration](https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/llama4/configuration_llama4.py)
- [Qualcomm efficient-transformers: export code](https://raw.githubusercontent.com/quic/efficient-transformers/main/QEfficient/transformers/models/modeling_auto.py)
- [Qualcomm efficient-transformers: Llama 4 modeling](https://raw.githubusercontent.com/quic/efficient-transformers/main/QEfficient/transformers/models/llama4/modeling_llama4.py)
- [Microscaling Data Formats for Deep Learning (arXiv 2310.10537)](https://arxiv.org/abs/2310.10537)
- [Qualcomm: Cloud AI 100 and Microscaling formats](https://www.qualcomm.com/developer/blog/2024/01/qualcomm-cloud-ai-100-accelerates-large-language-model-inference-2x-using-microscaling-mx)
- [Qualcomm Cloud AI SDK — architecture](https://quic.github.io/cloud-ai-sdk-pages/latest/Getting-Started/Architecture/)
- [Serving LLMs on Cloud AI 100 Ultra vs NVIDIA GPUs (arXiv 2507.00418)](https://arxiv.org/abs/2507.00418)

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
