"""The mount record for the monitor this twin models (DCI-405).

Weight without the stand, VESA pattern and Dell's page, read from the shared
table in ``twinkit.mount``. Nothing here is served; ``twinkit/tests/
test_mount_records.py`` walks it, and an arm or wall-mount twin reads the same
record.

Pure data: it imports only ``twinkit.mount``.
"""

from __future__ import annotations

from twinkit.mount import RECORDS, MountSpec

#: The twin models one monitor, the Alienware 39 5K OLED (AW3926QW).
PROFILE_IDS: tuple[str, ...] = ("aw3926qw",)

MOUNTS: dict[str, MountSpec] = {"aw3926qw": RECORDS["AW3926QW"]}
