"""Mount records for the monitor each model preset is named after (DCI-405).

A preset here is a class ("U2723QE-class"), not a product: its backlight and
carbon figures are the app's. The mount record is the named Dell monitor's
own, so a mounting question about a preset reads Dell's weight for that
monitor and nothing the app estimated. Read from the shared table in
``twinkit.mount``. Nothing here is served; ``twinkit/tests/
test_mount_records.py`` walks it.

Pure data: it imports only ``twinkit.mount``. ``tests/test_mount.py`` pins
``PROFILE_IDS`` to ``presets.MODEL_PRESETS`` and each model to its blurb.
"""

from __future__ import annotations

from twinkit.mount import RECORDS, MountSpec

#: The ids of ``presets.MODEL_PRESETS``.
PROFILE_IDS: tuple[str, ...] = ("edge-27", "miniled-32", "ipsblack-40", "ipsblack-27als",
                                "ipsblack-27qhd", "va-34c")

MOUNTS: dict[str, MountSpec] = {
    "edge-27": RECORDS["U2723QE"],
    "miniled-32": RECORDS["UP3221Q"],
    "ipsblack-40": RECORDS["U4025QW"],
    "ipsblack-27als": RECORDS["U2725QE"],
    "ipsblack-27qhd": RECORDS["U2724D"],
    "va-34c": RECORDS["S3425DW"],
}
