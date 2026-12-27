import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from apply import CFG, ROOT
for twin in sys.argv[1:]:
    p = ROOT / twin / "frontend/smoke.json"; text = p.read_text()
    if '"tour-photo"' in text: continue
    step = CFG[twin][0][2]
    m = re.search(r"\n(\s*)\}\s*\n(\s*)\]\s*\n\}\s*$", text); assert m, twin
    ind = m.group(1)
    route = (f',\n{ind}{{\n{ind}  "hash": "#tour/{step}",\n{ind}  "name": "tour-photo",\n{ind}  "svg": true,\n'
             f'{ind}  "visible": [".tour-caption", "button:text-is(\'Show the photo\')"],\n'
             f'{ind}  "play": {{ "click": "button:text-is(\'Show the photo\')", "watch": ".tour-stage", "times": 1 }}\n{ind}}}')
    close = text.rindex("}", 0, text.rindex("]"))
    text = text[:close + 1] + route + text[close + 1:]
    json.loads(text); p.write_text(text); print("smoke route", twin, step)
