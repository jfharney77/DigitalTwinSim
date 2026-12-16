# NvidiaNIM — source verification, 2026-11-25

A pass over the sources the build agent could not open or held second-hand.
Every page was read through a page-summarising fetch that returns short exact
quotes; nothing here was read as a whole page verbatim. Quotes below are the
fetch's exact quotes. The docs' `latest/` alias and the `2.1.6/` paths serve
the same pages.

| Source (as listed at build time) | Outcome | Date | URL actually read | Claims settled or changed |
|---|---|---|---|---|
| `latest/profiles.html` (returned empty) | corrected | 2026-11-25 | https://docs.nvidia.com/nim/large-language-models/latest/profiles.html (serves 2.1.6 Model Profiles and Selection); compared with https://docs.nvidia.com/nim/large-language-models/2.0.13/deployment/model-profiles-and-selection.html and https://docs.nvidia.com/nim/large-language-models/2.1.4/deployment/model-profiles-and-selection.md | Changed: "profiles that do not fit are excluded" is 2.0.13/2.1.4 wording; 2.1.6 says estimates "guide preference but do not exclude an otherwise compatible fallback". Changed: fit-class definitions. Added: optimized ahead of generic; warned fallback. Confirmed: selection chain, 64-character ID, four precisions, naming form, list-model-profiles groups, removed 1.x selectors. |
| `latest/getting-started.html` (returned empty) | confirmed | 2026-11-25 | https://docs.nvidia.com/nim/large-language-models/latest/getting-started.html (an overview page with no commands) and https://docs.nvidia.com/nim/large-language-models/latest/get-started/quickstart.html | Confirmed: the cache mount at `/opt/nim/.cache` and its stated reason; ports; health checks; the chat-completions request with `model`, `messages`, `max_tokens`; an NGC API key "only required to download Production Branch (PB) models" or for NIMs before 2.0.10. Noted: the 2.1.6 example command shows `-e NGC_API_KEY` and `-e NIM_SERVED_MODEL_NAME` and says the key line can be omitted. Image tag `:2.1.6`. |
| `latest/deploy-air-gap.html` (returned empty) | confirmed | 2026-11-25 | https://docs.nvidia.com/nim/large-language-models/latest/deploy-air-gap.html (2.1.6 Air-Gap Deployment) | Confirmed: `download-to-cache -p <PROFILE_HASH>`, optional `create-model-store -p … -m …`, transfer, start with `NIM_MODEL_PATH` + `NIM_MODEL_PROFILE` + `NIM_SERVED_MODEL_NAME` or mount the cache and set only `NIM_MODEL_PROFILE`; do not set `NGC_API_KEY` or `HF_TOKEN` in the isolated phase. No change. |
| Support matrix (not opened) | confirmed, with an addition | 2026-11-25 | https://docs.nvidia.com/nim/large-language-models/latest/reference/support-matrix.html and `2.1.6/reference/support-matrix.md` (first 100,000 of ~172,000 characters) | Settled what it holds: per model, a generic profile grid (precision by TP), an optimized-profiles table (precision, TP, GPU, LoRA, tuning objective, profile ID) and a verified-GPU list; a few models add a minimum VRAM per GPU. Changed: "which precisions a NIM ships for which GPU … not opened" is now described from the page. Added to the twin: 2.x has optimized profiles per GPU model; the twin's manifest has none. The tail of the page was not read. |
| Environment-variable reference (not opened) | confirmed | 2026-11-25 | https://docs.nvidia.com/nim/large-language-models/2.1.6/reference/environment-variables.md | Confirmed: `NIM_SERVER_PORT`, `NIM_HEALTH_PORT` (defaults to the server port), `NIM_CACHE_PATH` default `/opt/nim/.cache`, `NIM_MODEL_PROFILE` (auto-selected when unset), `NIM_MODEL_PATH`, `NIM_SERVED_MODEL_NAME`, `NIM_REPOSITORY_OVERRIDE`, `NIM_DISABLE_MODEL_DOWNLOAD`, `NGC_API_KEY`, `HF_TOKEN`. `NIM_BACKEND_PORT` is not on this page; it is on the Architecture page ("default 8001, loopback only"). No memory-estimate control variable exists; `NIM_MAX_MODEL_LEN` overrides context length. No change to the twin. |
| Four-term memory estimate (search summary of the 2.0.0 page) | confirmed | 2026-11-25 | 2.0.13 and 2.1.6 Model Profiles and Selection (URLs above) | 2.1.6: "The memory-aware selector estimates GPU memory requirements from model weights, KV cache, activations, and overhead." 2.0.13 has the same four terms. The second-hand label is removed. The gigabyte values of the four terms remain illustrative. |
| Ordering among compatible profiles (twin assumed first in manifest) | corrected (partly documented) | 2026-11-25 | 2.1.6 Model Profiles and Selection | Documented: "Prefers profiles estimated to fit available GPU memory"; "Prefers non-LoRA profiles unless LoRA is enabled"; "Within each memory category, optimized profiles rank ahead of generic ones"; the default selector weighs hardware compatibility, backend priority, LoRA configuration. Not documented: any rule between two generic profiles that both fit, and no precision preference. Manifest order stays the twin's reading and is now labelled as a tie-break among generic profiles only. |
| What happens when no profile is compatible | corrected | 2026-11-25 | 2.1.6 Model Profiles and Selection; https://docs.nvidia.com/nim/large-language-models/2.1.6/troubleshooting/memory.md | 2.1.6: "predicted memory shortfalls and unavailable or stale estimates produce warnings, not startup rejections"; "NIM attempts to download and start the selected profile without automatically reducing context length"; an "estimated shortfall does not prevent trying a hardware-compatible profile". Hardware and parallelism validation still apply. Old twin: selects nothing and "not described". New: `fallback_profile()` plus prose; the trace does not model a start on the fallback. Still not documented: which fallback is tried, and the case where nothing passes the hardware constraints. 2.0.13 gives no behaviour for this case. |
| 2.1.x container tags; is 2.0.13 the latest | corrected | 2026-11-25 | https://docs.nvidia.com/nim/large-language-models/latest/index.html (version selector); `2.1.6/about-nim-llm/release-notes.md` (first 100,000 characters); quickstart | 2.0.13 is not the latest. Versions listed: 2.1.6 (latest), 2.1.5, 2.1.4, 2.0.13 to 2.0.8, 2.0.4-pb6. Quickstart image `nvcr.io/nim/meta/llama-3.1-8b-instruct:2.1.6`. 2.1.6 updates vLLM 0.31.0 to 0.32.0 and SGLang 0.5.21 to 0.5.22. The twin's image tag, version statements and backend notes moved to 2.1.6. No release dates are printed. |
| Licensing discrepancy | still unreconciled; both quoted first-hand | 2026-11-25 | https://docs.nvidia.com/nim/large-language-models/latest/about-nim-llm/nim-offerings.html and `2.1.6/…/nim-offerings.md`; https://docs.api.nvidia.com/nim/docs/product (updatedAt 2026-08-06); `2.1.6/resources/legal.md` | See below. |
| 3.0.0 Model Profiles URL (404 at build time) | still unavailable | 2026-11-25 | not retried; no 3.x appears in the version selector | Nothing rests on it. |

## Licensing: the two statements

**NIM Offerings page (NIM for LLMs and VLMs 2.1.6).** Applies to the three
container offerings and says what each costs to obtain and who supports it.

- "NIM is available at no charge under the applicable license terms." "It is
  not covered by NVIDIA Enterprise support."
- "NIM Certified Feature Branch is available at no charge under the applicable
  license terms." "An active NVIDIA AI Enterprise subscription is required for
  enterprise support."
- "NIM Certified Production Branch requires an active NVIDIA AI Enterprise
  subscription."
- Table, Feature Branch, best for: "Production deployments that prioritize
  newer capabilities and can adopt frequent software updates"; availability:
  "Available at no charge under the applicable license terms".

**NIM General FAQ (docs.api.nvidia.com/nim/docs/product).** Applies to access
through the NVIDIA Developer Program and to what use is licensed.

- "Members of the NVIDIA Developer Program have free access to NIM API
  endpoints for prototyping, and to downloadable NIM microservices for
  research, application development, and experimentation on up to 16 GPUs on
  any infrastructure"
- "NIM access through the NVIDIA Developer Program is for prototyping,
  research, development and testing purposes only and does not include
  enterprise features or support."
- "Production use involves any use of NIM for purposes other than development,
  testing, research or evaluation such as conducting business transactions and
  any non-testing activity including activity serving real end-users." "Using
  NIM in production requires an NVIDIA AI Enterprise license."
- "To use NIM In production, your organization must have an NVIDIA AI
  Enterprise license. These licenses start at $4500 per GPU per year or ~ $1
  per GPU per hour in the cloud. Pricing is based on the number of GPUs, not
  the number of NIMs."

**Reading.** For base NIM the two can both hold: free to obtain, with the
"applicable license terms" limiting what it may be used for. For Feature
Branch they conflict on their face: the offerings page calls a no-charge
offering suitable for production deployments, and the FAQ says production use
requires an AI Enterprise licence. The 2.1.6 legal page says "By using this
NIM, you acknowledge that you have read and agreed to the NVIDIA AI Product
Agreement." That agreement was not opened, so the discrepancy is not settled.
The twin reports both pages, attributes each, and does not reconcile them.

## What changed in the twin

- Documentary basis 2.0.13 to 2.1.6: `IMAGE` tag, `generation`, the intro,
  the frontend footnote, source links (2.1.6 URLs; the 2.0.13 profiles page
  kept as the source of the earlier wording; five sources added).
- Selection prose (trace `select` step at all five levels touched where the
  claim appears, selector region, catalog `automatic`, tour signature step):
  "excluded" dated to 2.0.13; documented preferences stated; the twin's rule
  narrowed to a tie-break among generic profiles.
- Low-memory definition: "the weights fit, the full context does not" to
  NVIDIA's 2.1.6 "fits only with a shorter context length"; the arithmetic is
  unchanged and labelled as the twin's stand-in.
- New engine functions `eligible()` and `fallback_profile()`; `select_profile`
  and the trace are unchanged. No number in the trace changed.
- Backend notes: "SGLang images for two models in 2.0.13" and "vLLM 0.28.0"
  to "one engine per image, vLLM or SGLang; 2.1.6 ships vLLM 0.32.0 and SGLang
  0.5.22".
- Licensing: both pages quoted and scoped in the catalog, the stats and the
  README.
- Tests 92 to 97. `frontend/smoke.json` needed no change: none of its text
  assertions touched an edited label.

## Left unverified

- The NVIDIA AI Product Agreement, which would settle the licensing question.
- Any rule between two generic profiles that both fit; which fallback profile
  is attempted; the no-eligible-profile case.
- The last ~70,000 characters of the support matrix and of the release notes;
  the 2.1.5 pages (the advisory-estimate change landed after 2.1.4, in 2.1.5
  or 2.1.6).
- Pages opened at build time and not re-read: the 1.x Migration Guide,
  Model-Free NIM, Model Signature Verification, the 2.0.13 release notes, the
  archived 1.15.0 profiles page.
- Release dates: none are printed on the pages read.

## Failure scenario `no-profile-fits` (added 2026-12-04)

No source was fetched for this pass. The scenario follows the 2.1.6 wording
recorded above ("warnings, not startup rejections"; "attempts to download and
start the selected profile without automatically reducing context length"),
which is why it downloads the fallback where `future_enhancements/51`
expected "nothing is downloaded" (the 2.0.13 behaviour). Still not documented
and labelled as the twin's reading in the scenario's copy: which fallback is
tried, how and when the backend fails, whether the proxy outlives it, and
what a restart does. The statement that the vLLM engine refuses to start when
its KV cache cannot hold the configured context length is from general
knowledge of that open-source project and was not checked against a source
in this pass.

## Context arithmetic (DCI-039, added 2026-12-05)

| Claim | Outcome | Date | URL actually read | What it settles |
|---|---|---|---|---|
| The KV cache block is 16 tokens, "vLLM's default" | confirmed for 0.32.0, corrected in general | 2026-12-05 | https://raw.githubusercontent.com/vllm-project/vllm/v0.32.0/vllm/config/cache.py (whole file, read as source) | `DEFAULT_BLOCK_SIZE: ClassVar[int] = 16`, applied when `block_size` is None. The same line reads 16 at the other tags checked (v0.18.0, v0.22.0, v0.26.0, v0.28.0, v0.30.0, v0.33.0). At v0.11.0 and v0.14.0 the field had no static default. |
| The same, for the newest vLLM | corrected | 2026-12-05 | https://raw.githubusercontent.com/vllm-project/vllm/v0.34.0/vllm/config/cache.py | `DEFAULT_BLOCK_SIZE: ClassVar[int] = 64`. So the copy attributes 16 to vLLM 0.32.0 and says 0.34.0 changed it. |
| `NIM_MAX_MODEL_LEN` overrides the context length | confirmed | 2026-12-05 | https://docs.nvidia.com/nim/large-language-models/2.1.6/reference/environment-variables.md (summarising fetch) | "Overrides the maximum sequence length (context window) for the model." Default: "None (uses model's default from config)". The page names no KV cache variable. |

Not checked in this pass, and relied on from the 2026-11-25 pass: that NIM
2.1.6 ships vLLM 0.32.0 (release notes), and that NIM does not reduce the
context length by itself (Troubleshooting GPU memory errors). Not documented
on any page read: whether a NIM image sets vLLM's block size, and how NIM's
own memory estimate sizes the KV cache. The twin does not claim NIM uses this
formula.

The model shape (48 layers, 8 KV heads, head dimension 128), the 102,400-token
context and the 8,192-token reference length are illustrative and labelled
"illustrative, not a named NIM" beside the numbers. The formula itself is the
definition of a key-value cache and needs no source: one key and one value
vector per layer and per KV head for each token.

DCI-039's worked table was recomputed by hand and reproduces exactly (81,376;
233,968; 152,576; 162,752 with fp8 KV; 0/2/1 at full context; 9/28/18 at
8,192). One of its acceptance criteria does not hold for every conceivable
host, only for the hosts the twin plays: because the classes compare whole
gigabytes with the cache rounded to 20, a 54 GB GPU is "compatible" at
101,712 tokens, and a 31 to 34 GB GPU is "low memory" at 0 tokens. Both are
pinned in `tests/test_context.py`. No number that existed before changed.

## Failure scenario `probe-too-short` (TI-074, added 2026-12-12)

| Claim | Outcome | Date | URL actually read | What it settles |
|---|---|---|---|---|
| NIM Operator default startup probe | confirmed in source | 2026-12-12 | https://github.com/NVIDIA/k8s-nim-operator/blob/4e061ef9486679611b706708e6c05fb35222591c/api/apps/v1alpha1/nimservice_types.go (file downloaded with the GitHub API) | `GetDefaultStartupProbe`: initialDelaySeconds 30, periodSeconds 10, failureThreshold 120, timeoutSeconds 1, successThreshold 1, GET `/v1/health/ready`. |
| The same, as documented | confirmed | 2026-12-12 | https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/kubernetes-deployment/nim-operator-deployment.md (summarising fetch) | 120 failures at 10 s, "about 20 minutes". NIMCache pre-downloads model artifacts into persistent storage in a Job before the NIMService starts. |
| nim-llm Helm chart default startup probe | confirmed from the docs page only | 2026-12-12 | https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/kubernetes-deployment/helm-k8s.md (summarising fetch) | periodSeconds 30, failureThreshold 120, about one hour plus the initial delay. The page states no initial delay figure. The chart's own values.yaml (NGC) was not opened. |
| Startup budget is failureThreshold x periodSeconds; the container is killed and restarted per restartPolicy | confirmed | 2026-12-12 | https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/ | The page's own example is 30 x 10 = 300 s. |
| An emptyDir outlives a container restart | confirmed | 2026-12-12 | https://kubernetes.io/docs/reference/storage/volume-types/ | So the scenario's lost cache is the container's own filesystem, not an emptyDir. |
| Whether an interrupted NIM download resumes | not found | 2026-12-12 | https://docs.nvidia.com/nim/large-language-models/2.1.6/deployment/model-download.md (summarising fetch) | No statement on resume, partial files or retries. A web search found no official one. Both behaviours are offered and labelled assumptions. |

NIM's defaults pass both of the twin's cold starts (279 s and 534 s), so the
300 s budget is one an operator writes by overriding them, and the scenario
says so. The budget in the twin leaves initialDelaySeconds out, and the
restart back-off Kubernetes applies is not on the clock. The 1 Gb/s link, the
30 and 60 GB profiles and the load rate are illustrative, so the thresholds
(28 and 54 periods of 10 s) are too. Real weights are several files; the twin
treats a profile as one download.
