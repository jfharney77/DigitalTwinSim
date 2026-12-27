"""The mount record for the monitor this twin models (DCI-405).

Weight without the stand, VESA pattern and Dell's page, read from the shared
table in ``twinkit.mount``. Nothing here is served; ``twinkit/tests/
test_mount_records.py`` walks it, and an arm or wall-mount twin reads the same
record.

Pure data: it imports only ``twinkit.mount``.
"""

from __future__ import annotations

from twinkit.mount import RECORDS, MountSpec

#: The twin models one monitor, the Dell UltraSharp 49 Curved (U4924DW).
PROFILE_IDS: tuple[str, ...] = ("u4924dw",)

MOUNTS: dict[str, MountSpec] = {"u4924dw": RECORDS["U4924DW"]}
