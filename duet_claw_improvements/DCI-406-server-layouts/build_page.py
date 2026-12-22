#!/usr/bin/env python3
"""Put layouts.json into page.src.html and write layout-comparison.html."""
import json, pathlib
h = pathlib.Path(__file__).parent
data = json.dumps(json.loads((h / "layouts.json").read_text()), separators=(",", ":"), ensure_ascii=False)
src = (h / "page.src.html").read_text()
assert src.count("/*DATA*/[]") == 1
(h / "layout-comparison.html").write_text(src.replace("/*DATA*/[]", data))
