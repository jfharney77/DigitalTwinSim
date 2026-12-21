"""The mount records for the monitors this twin models (DCI-405).

Weight without the stand, VESA pattern and Dell's page, read from the shared
table in ``twinkit.mount``. Nothing here is served; ``twinkit/tests/
test_mount_records.py`` walks it, and an arm or wall-mount twin reads the same
records.

Pure data: it imports only ``twinkit.mount``.
"""

from __future__ import annotations

from twinkit.mount import RECORDS, MountSpec

#: The twin's two profiles (``profiles.PROFILES``): the AW2725Q it is about
#: and the AW2725D it is compared with.
PROFILE_IDS: tuple[str, ...] = ("aw2725q", "aw2725d")

MOUNTS: dict[str, MountSpec] = {"aw2725q": RECORDS["AW2725Q"], "aw2725d": RECORDS["AW2725D"]}
