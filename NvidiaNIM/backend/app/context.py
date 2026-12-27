"""The Explain entry for the context arithmetic: how much shorter "a shorter
context" is.

Pure data built from the engine's own functions (``kv_bytes_per_token``,
``kv_free_bytes``, ``max_context_tokens``, ``concurrent_sequences``). No
I/O, no clock. ``main.py`` attaches the result to the trace response and
resolves the reading level; nothing here changes the trace.

What is whose. The formula is the definition of a key-value cache: one key
and one value vector per layer and per KV head for every token. The shape
it is evaluated at (48 layers, 8 KV heads, head dimension 128) is
illustrative, not a named NIM. The block size of 16 tokens is vLLM's
default in the version NIM 2.1.6 ships. ``NIM_MAX_MODEL_LEN`` is NVIDIA's
documented override for the context length. That NIM computes any of this,
or shortens a context for the operator, is not claimed: NVIDIA says it
does not.
"""

from __future__ import annotations

from .engine import (
    BYTES_PER_KV_ELEMENT,
    GB,
    KV_BLOCK_TOKENS,
    KV_CACHE_GB,
    MANIFEST,
    MAX_MODEL_LEN,
    MODEL_SHAPE,
    REFERENCE_CONTEXT_TOKENS,
    concurrent_sequences,
    eligible,
    kv_bytes,
    kv_bytes_per_token,
    kv_free_bytes,
    verdicts,
)
from .leveling import L
from .models import ContextFit, ContextFitRow, SourceLink

KV_DTYPE = "bf16"
SHAPE_LABEL = "illustrative, not a named NIM"

VLLM_0_32_CACHE_CONFIG = (
    "https://raw.githubusercontent.com/vllm-project/vllm/v0.32.0/vllm/config/cache.py"
)
VLLM_0_34_CACHE_CONFIG = (
    "https://raw.githubusercontent.com/vllm-project/vllm/v0.34.0/vllm/config/cache.py"
)
NIM_ENVIRONMENT_VARIABLES = (
    "https://docs.nvidia.com/nim/large-language-models/2.1.6/reference/environment-variables.html"
)
NIM_MEMORY_TROUBLESHOOTING = (
    "https://docs.nvidia.com/nim/large-language-models/2.1.6/troubleshooting/memory.html"
)

SOURCES = [
    SourceLink(
        label="vLLM 0.32.0 source: vllm/config/cache.py (CacheConfig.DEFAULT_BLOCK_SIZE = 16)",
        url=VLLM_0_32_CACHE_CONFIG,
    ),
    SourceLink(
        label="vLLM 0.34.0 source: vllm/config/cache.py (DEFAULT_BLOCK_SIZE changed to 64)",
        url=VLLM_0_34_CACHE_CONFIG,
    ),
    SourceLink(
        label="NVIDIA NIM for LLMs and VLMs 2.1.6: Environment Variables (NIM_MAX_MODEL_LEN)",
        url=NIM_ENVIRONMENT_VARIABLES,
    ),
    SourceLink(
        label="NVIDIA NIM for LLMs and VLMs 2.1.6: Troubleshooting GPU memory errors",
        url=NIM_MEMORY_TROUBLESHOOTING,
    ),
]


def rows(hosts: tuple[dict, ...]) -> list[ContextFitRow]:
    """Every profile a host could start (enough GPUs), on each host."""
    out: list[ContextFitRow] = []
    for host in hosts:
        for (precision, tp), verdict in zip(MANIFEST, verdicts(host)):
            if not eligible(tp, host):
                continue
            out.append(ContextFitRow(
                host=host["name"],
                gpus=f"{host['gpu_count']} x {host['gpu_memory_gb']} GB",
                profile=verdict.description,
                fit=verdict.fit,
                selected=verdict.selected,
                kv_free_gb=kv_free_bytes(precision, tp, host) / GB,
                max_context_tokens=verdict.max_context_tokens,
                concurrent_at_full_context=verdict.concurrent_at_full_context,
                concurrent_at_8k=concurrent_sequences(
                    precision, tp, host, REFERENCE_CONTEXT_TOKENS
                ),
            ))
    return out


def context_fit(hosts: tuple[dict, ...]) -> ContextFit:
    """The entry, with a worked row for every startable profile on
    ``hosts``."""
    layers, heads, dim = (
        MODEL_SHAPE["layers"], MODEL_SHAPE["kv_heads"], MODEL_SHAPE["head_dim"]
    )
    element = BYTES_PER_KV_ELEMENT[KV_DTYPE]
    per_token = kv_bytes_per_token(KV_DTYPE)
    full = kv_bytes(MAX_MODEL_LEN, 1, KV_DTYPE)
    block = per_token * KV_BLOCK_TOKENS
    return ContextFit(
        title="How long a context fits",
        shape_label=SHAPE_LABEL,
        formula=(
            "KV bytes per token = 2 x layers x KV heads x head dimension "
            "x bytes per element"
        ),
        worked=(
            f"2 x {layers} x {heads} x {dim} x {element} = {per_token:,} bytes "
            f"per token"
        ),
        layers=layers,
        kv_heads=heads,
        head_dim=dim,
        vectors_per_head=2,
        kv_dtype=KV_DTYPE,
        bytes_per_kv_element=element,
        kv_bytes_per_token=per_token,
        max_model_len=MAX_MODEL_LEN,
        full_context_kv_bytes=full,
        full_context_kv_gb=KV_CACHE_GB,
        kv_block_tokens=KV_BLOCK_TOKENS,
        bytes_per_block=block,
        reference_context_tokens=REFERENCE_CONTEXT_TOKENS,
        explanation=L(
            novice=(
                "NVIDIA marks a profile low memory when it fits only with "
                "a shorter context. The context is everything a "
                "conversation holds at once, counted in tokens, and a "
                "token is a word or a piece of a word. This panel works "
                "out how much shorter. While a model reads and writes, it "
                "keeps a note for every token so it does not have to "
                "reread the whole conversation each time. That store of "
                "notes is the KV cache. A note has a fixed size, set by "
                f"three numbers of the model's shape: {layers} layers, "
                f"{heads} key-value heads in each layer and {dim} numbers "
                "per head. Each head keeps two lists, a key and a value, "
                f"and each number takes {element} bytes, so one token "
                f"costs {per_token:,} bytes. The full context in this twin "
                f"is {MAX_MODEL_LEN:,} tokens, which comes to about "
                f"{KV_CACHE_GB} gigabytes. Take the GPU's memory, subtract "
                "the weights and the fixed costs, divide what is left by "
                "the bytes per token, and you have the longest "
                "conversation that fits. The shape is made up for this "
                "twin: it is illustrative, not a named NIM. NIM does not "
                "shorten the context for you. An operator who wants a "
                "shorter one sets NIM_MAX_MODEL_LEN."
            ),
            standard=(
                "The KV cache stores one key vector and one value vector "
                "per layer and per KV head for every token, so its size is "
                "exact once the model's shape is fixed. With this twin's "
                f"shape ({layers} layers, {heads} KV heads under "
                f"grouped-query attention, head dimension {dim}, bf16 "
                f"elements) one token costs {per_token:,} bytes, and the "
                f"full {MAX_MODEL_LEN:,}-token context costs {full:,} "
                f"bytes: the {KV_CACHE_GB} GB in the memory estimate. The "
                "longest context that fits is the memory left after "
                "weights, activations and overhead, divided by the bytes "
                f"per token and rounded down to whole {KV_BLOCK_TOKENS}-"
                "token blocks. The shape is illustrative, not a named NIM. "
                "This is the twin's arithmetic and not a NIM feature: "
                "NVIDIA says NIM does not reduce the context length by "
                "itself, and documents NIM_MAX_MODEL_LEN as the override."
            ),
            expert=(
                f"KV = 2 x {layers} x {heads} x {dim} x {element} B = "
                f"{per_token:,} B/token; {MAX_MODEL_LEN:,} tokens = "
                f"{full:,} B. Max context = free bytes / B per token, "
                f"floored to {KV_BLOCK_TOKENS}-token blocks. Shape "
                "illustrative, not a named NIM. NIM does not shorten the "
                "context; NIM_MAX_MODEL_LEN is the override."
            ),
        ),
        block_basis=(
            f"The cache is allocated in blocks of {KV_BLOCK_TOKENS} tokens "
            f"({block:,} bytes each here). {KV_BLOCK_TOKENS} is vLLM's "
            "default block size in vLLM 0.32.0, the version the NIM 2.1.6 "
            "release notes name. vLLM 0.34.0 changed the default to 64."
        ),
        not_modelled=L(
            novice=(
                "This sum is simpler than a real server. A real backend "
                "does not hand all of the GPU's memory to conversations. "
                "It holds some back, sets some aside to make the GPU "
                "faster, and can let conversations that start with the "
                "same text share notes. The twin leaves all of that out, "
                "so a real server holds somewhat less than these figures "
                "in some ways and more in others."
            ),
            standard=(
                "Real backends reserve memory differently. vLLM takes a "
                "fraction of GPU memory set by gpu_memory_utilization, "
                "holds some for CUDA graphs, and shares blocks between "
                "sequences with prefix caching. The twin models none of "
                "these, and its 2 GB for activations and 2 GB of overhead "
                "per GPU are illustrative."
            ),
            expert=(
                "Not modelled: gpu_memory_utilization, CUDA graph memory, "
                "prefix caching. Activations and overhead are illustrative."
            ),
        ),
        rows=rows(hosts),
        sources=SOURCES,
    )
