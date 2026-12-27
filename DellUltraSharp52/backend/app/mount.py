"""Mount records for the two monitors this twin draws (DCI-405).

Weight without the stand, VESA patterns and Dell's page for each id in
``monitors.MONITORS``, read from the shared table in ``twinkit.mount``.
Nothing here is served; ``twinkit/tests/test_mount_records.py`` walks it, and
an arm or wall-mount twin reads the same records.

Pure data: it imports only ``twinkit.mount``. ``tests/test_mount.py`` pins
``PROFILE_IDS`` to ``monitors.MONITORS``.
"""

from __future__ import annotations

from twinkit.mount import RECORDS, MountSpec

#: The ids of ``monitors.MONITORS``.
PROFILE_IDS: tuple[str, ...] = ("u5226kw", "u3225qe")

MOUNTS: dict[str, MountSpec] = {
    "u5226kw": RECORDS["U5226KW"],
    "u3225qe": RECORDS["U3225QE"],
}
