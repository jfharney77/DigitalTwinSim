"""The mount record for the monitor this twin models (DCI-405).

Weight without the stand, VESA pattern and Dell's page, read from the shared
table in ``twinkit.mount``. Nothing here is served; ``twinkit/tests/
test_mount_records.py`` walks it, and an arm or wall-mount twin reads the same
record.

Pure data: it imports only ``twinkit.mount``.
"""

from __future__ import annotations

from twinkit.mount import RECORDS, MountSpec

#: The twin models one monitor twice over, the UltraSharp 34 (U3425WE).
PROFILE_IDS: tuple[str, ...] = ("u3425we",)

MOUNTS: dict[str, MountSpec] = {"u3425we": RECORDS["U3425WE"]}
