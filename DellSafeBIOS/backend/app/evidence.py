"""What the map draws about the hash itself (DCI-336): which bytes of the
modelled image differ, and how much of the SHA-512 digest differs with them.

Pure, like ``engine.py``. Nothing here changes a trace: the evidence for a
step is derived from that step's own fields. ``tampered_bytes`` says which
of the two modelled images the device holds, and the 12-character
``measured_digest`` picks which of their two real digests the agent last
took. A trace this module cannot explain raises instead of drawing a guess.

The figures are exact for this 544-byte model and say nothing about a real
BIOS image beyond the property they show: SHA-512 leaves no "nearly
matching" digest to aim for.
"""

from __future__ import annotations

from .engine import BLOCKS, REFERENCE, measure, released_image, tampered_image
from .models import BlockChange, StepEvidence, VerifyState

DIGEST_HEX_CELLS = 128
DIGEST_BITS = 512
IMAGE_BYTES = sum(size for _, size in BLOCKS)


def block_changes(image: dict[str, bytes]) -> list[BlockChange]:
    """Per block, the byte offsets that differ from the released image."""
    good = released_image()
    return [
        BlockChange(
            name=name,
            size=size,
            changed=[i for i in range(size) if image[name][i] != good[name][i]],
        )
        for name, size in BLOCKS
    ]


def cells_differing(a: str, b: str) -> int:
    """Hex characters that differ between two digests of equal length."""
    if len(a) != len(b):
        raise ValueError("digests differ in length")
    return sum(1 for x, y in zip(a, b) if x != y)


def bits_differing(a: str, b: str) -> int:
    """Bits that differ between two hex digests of equal length."""
    if len(a) != len(b):
        raise ValueError("digests differ in length")
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def _image_of(state: VerifyState) -> dict[str, bytes]:
    for image in (released_image(), tampered_image()):
        if sum(len(c.changed) for c in block_changes(image)) == state.tampered_bytes:
            return image
    raise ValueError(f"step {state.step}: no modelled image has {state.tampered_bytes} altered bytes")


def _full_digest(state: VerifyState) -> str:
    if state.measured_digest == "":
        return ""
    for image in (released_image(), tampered_image()):
        full = measure(image)
        if full.startswith(state.measured_digest):
            return full
    raise ValueError(f"step {state.step}: measured digest matches no modelled image")


def step_evidence(state: VerifyState) -> StepEvidence:
    changes = block_changes(_image_of(state))
    measured = _full_digest(state)
    return StepEvidence(
        step=state.step,
        phase=state.phase,
        block_changes=changes,
        image_bytes=IMAGE_BYTES,
        bytes_changed=sum(len(c.changed) for c in changes),
        measured_digest_full=measured,
        reference_digest_full=REFERENCE,
        digest_cells=DIGEST_HEX_CELLS,
        digest_bits=DIGEST_BITS,
        digest_cells_differing=cells_differing(measured, REFERENCE) if measured else 0,
        digest_bits_differing=bits_differing(measured, REFERENCE) if measured else 0,
    )


def evidence_for(trace: list[VerifyState]) -> list[StepEvidence]:
    """One row per trace step, in step order."""
    return [step_evidence(state) for state in trace]


#: Said beside the strips, so nobody takes the shading for BIOS content.
NOTE = (
    "The image is the twin's illustrative 544 bytes in five named blocks, "
    "not a real BIOS. The digests are real SHA-512 values of those bytes. "
    "The measured digest is the last one the agent took, so it stays the "
    "clean one until the next check."
)
