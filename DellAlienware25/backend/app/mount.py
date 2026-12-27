"""The mount record for the monitor this twin models (DCI-405).

Weight without the stand, VESA pattern and Dell's page, read from the shared
table in ``twinkit.mount``. Nothing here is served; ``twinkit/tests/
test_mount_records.py`` walks it, and an arm or wall-mount twin reads the same
record.

Pure data: it imports only ``twinkit.mount``.
"""

from __future__ import annotations

from twinkit.mount import RECORDS, MountSpec

#: The twin models one monitor, the Alienware 25 320Hz (AW2525HM).
PROFILE_IDS: tuple[str, ...] = ("aw2525hm",)

MOUNTS: dict[str, MountSpec] = {"aw2525hm": RECORDS["AW2525HM"]}
