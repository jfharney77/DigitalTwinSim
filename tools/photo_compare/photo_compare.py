#!/usr/bin/env python3
"""Command line for twin maps against product photos (README.md beside this file).

The engine is ``twinkit/photo_compare/core.py``; every twin's web app runs the
same code from its anatomy page.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from twinkit.photo_compare.core import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
