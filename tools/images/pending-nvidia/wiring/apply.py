"""Wire locked photos into each twin's tour.py and anatomy.py. Idempotent: skips a file already carrying PHOTO_REGIONS / the photo constant."""
import json, pathlib, re, sys, textwrap
ROOT = pathlib.Path("/home/john/fable5/DigitalTwinSim")
# twin -> list of (photo id, regions it illustrates, tour step id, anatomy regions to attach to)
CFG = {
 "NvidiaGeForceRTX5090": [
   ("plug-16-pin", ["cable", "sense0", "sense1"], "one-plug-sixteen-pins", ["cable"]),
   ("rtx5090-socket", ["pin-1", "pin-2", "pin-3", "pin-4", "pin-5", "pin-6", "sense0", "sense1"], "the-connector-takes-the-load", ["sense0"]),
   ("rtx5090-palit-card", ["cooler"], "full-power-under-the-limit", ["cooler"])],
 "NvidiaDLSS": [("rtx5090-palit-card", ["tensor-cores", "vram"], "what-the-models-cost", ["tensor-cores"])],
 "NvidiaReflex": [("rtx5090-palit-card", ["gpu"], "ten-milliseconds-remain", ["gpu"])],
 "NvidiaMIG": [("h100-card", ["heatsink", "host-link"], "what-stays-shared", ["heatsink"])],
 "NvidiaNIM": [("h100-card-side", ["gpu"], "profile-chosen-at-startup", ["gpu"])],
 "NvidiaTriton": [("hgx-b200-board", ["gpu"], "waits-to-ride-together", ["gpu"])],
 "NvidiaRunAI": [("dgx-b200-gpu-board", ["node-pool", "node-1", "node-2", "node-3", "node-4"], "in-quota-first", ["node-pool"])],
 "NvidiaGraceCPU": [("grace-lpddr5x-on-board", ["cpu-a", "mem-a-1", "mem-a-2"], "memory-on-the-module", ["cpu-a"])],
 "NvidiaVeraRubinNVL72": [
   ("gb200-tray-cables", ["midplane"], "a-board-where-the-cables-were", ["midplane"]),
   ("gb200-nvl72-rack", ["rack-spine", "rack-coolant", "rack-busbar"], "meets-the-rack", ["rack-spine"])],
 "NvidiaKyber800VDC": [("gb200-nvl72-rack", ["ghost-shelf"], "no-power-shelf-in-the-rack", ["ghost-shelf"])],
 "NvidiaQuantumXPhotonics": [
   ("quantum-x800-opened", ["asic", "ghost-trace"], "half-an-inch-of-copper", ["ghost-trace"]),
   ("qsfp-opened", ["ghost-cages"], "transceiver-deleted", ["ghost-cages"]),
   ("mtp-connector", ["mpo"], "a-laser-is-a-faceplate-job", ["mpo"])],
 "NvidiaConnectX8": [
   ("connectx3-card", ["nic-a", "nic-b"], "the-ordinary-route", ["nic-a"]),
   ("connectx7-ports-dgx-spark", ["nic-a", "nic-b", "wire"], "ready-to-send", ["wire"])],
 "NvidiaJetsonOrinNanoSuper": [("orin-nx-module", ["cpu", "gpu", "memory"], "eight-gigabytes-shared", ["cpu"])],
 "NvidiaJetsonAGXThor": [("jetson-agx-orin-devkit", ["gpu", "cpu", "lpddr5x"], "the-model-runs-on-the-module", ["gpu"])],
 "NvidiaDRIVEHyperion": [
   ("roof-lidar-volvo-ex90", ["lidar"], "thirty-six-sensors", ["lidar"]),
   ("drive-px-2015", ["thor-a", "thor-b"], "two-verified-channels", ["thor-a"])],
 "NvidiaGeForceNOW": [("shield-tv-2017", ["app", "controls"], "the-click-leaves", ["app"])],
}

def lit(s: str, indent: str, width: int = 68) -> str:
    """A parenthesised implicit-concatenation literal for a long string."""
    parts = textwrap.wrap(s, width, break_long_words=False, break_on_hyphens=False, drop_whitespace=False)
    if len(parts) == 1:
        return json.dumps(s, ensure_ascii=False)
    body = "\n".join(f"{indent}    {json.dumps(p, ensure_ascii=False)}" for p in parts)
    return f"(\n{body}\n{indent})"

def const(pid: str) -> str:
    return "PHOTO_" + pid.upper().replace("-", "_")

def main(only):
    for twin, items in CFG.items():
        if only and twin not in only: continue
        lp = ROOT / twin / "photos.lock.json"
        if not lp.exists(): lp = pathlib.Path(__file__).parent.parent / "prelock" / f"{twin}.json"
        lock = {e["id"]: e for e in json.loads(lp.read_text())["images"]}
        def big(pid): return max(lock[pid]["files"], key=lambda f: f["width"])["url"]
        # ---- tour.py
        p = ROOT / twin / "backend/app/tour.py"; s = p.read_text()
        if "PHOTO_REGIONS" not in s:
            if "    TourPhoto,\n" not in s:
                assert "from twinkit.tour import (\n" in s and "    Tour,\n" in s, twin
                s = s.replace("    Tour,\n", "    Tour,\n    TourPhoto,\n", 1)
            # keep the import block sorted-ish: move TourPhoto after Tour, if present
            block = "\n#: Photographs of real parts the tour may show. Each is a local file under\n#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``\n#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``\n#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if\n#: they drift.\nPHOTOS = [\n"
            for pid, regs, step, _ in items:
                e = lock[pid]
                block += f"    TourPhoto(\n        id={json.dumps(pid)},\n        url={json.dumps(big(pid))},\n        caption={lit(e['caption'], '        ')},\n        credit={json.dumps(e['credit'], ensure_ascii=False)},\n    ),\n"
            block += "]\n\n#: The regions each photograph illustrates. A step may show a photo only\n#: while it lights at least one of them (``tests/test_tour.py``).\nPHOTO_REGIONS: dict[str, list[str]] = {\n"
            for pid, regs, step, _ in items:
                block += f"    {json.dumps(pid)}: [{', '.join(json.dumps(r) for r in regs)}],\n"
            block += "}\n"
            m = re.search(r"^SIGNATURE_STEP_ID\s*(:[^=\n]+)?=.*\n", s, re.M); assert m, twin
            s = s[:m.end()] + block + s[m.end():]
            for pid, regs, step, _ in items:
                i = s.find(f'id="{step}"', m.end() + len(block))
                if i == -1:
                    assert f'SIGNATURE_STEP_ID = "{step}"' in s, (twin, step)
                    i = s.index("id=SIGNATURE_STEP_ID", m.end() + len(block))
                m2 = re.compile(r"^(\s*)duration_ms=.*,\n", re.M).search(s, i); assert m2, (twin, step)
                nxt = s.find("TourStep(", i)
                assert nxt == -1 or m2.start() < nxt, (twin, step)
                s = s[:m2.end()] + f"{m2.group(1)}photo_id={json.dumps(pid)},\n" + s[m2.end():]
            if re.search(r"^\s*photos=\[\],\n", s, re.M):
                s = re.sub(r"^(\s*)photos=\[\],\n", r"\1photos=PHOTOS,\n", s, count=1, flags=re.M)
            else:
                assert "photos=" not in s[m.end() + len(block):], twin
                m3 = re.search(r"^(\s*)steps=steps,\n", s, re.M); assert m3, twin
                s = s[:m3.end()] + f"{m3.group(1)}photos=PHOTOS,\n" + s[m3.end():]
            p.write_text(s); print("tour  ", twin)
        # ---- anatomy.py
        p = ROOT / twin / "backend/app/anatomy.py"; s = p.read_text()
        if "frontend/public/photos" not in s:
            consts = "\n# Photographs of real parts, attached to the regions they illustrate. Local\n# files under frontend/public/photos, fetched and locked by\n# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and\n# credit are literals copied from the lock.\n"
            for pid, regs, step, _ in items:
                e = lock[pid]
                consts += f"{const(pid)} = Photo(\n    url={json.dumps(big(pid))},\n    caption={lit(e['caption'], '    ')},\n    credit={json.dumps(e['credit'], ensure_ascii=False)},\n)\n"
            # ensure Photo imported from .models
            mi = re.search(r"^from \.models import (\(([^)]*)\)|([^\n]*))\n", s, re.M | re.S); assert mi, twin
            names = mi.group(2) if mi.group(2) is not None else mi.group(3)
            if not re.search(r"\bPhoto\b", names):
                if mi.group(2) is not None:
                    new = mi.group(0).replace("(\n", "(\n    Photo,\n", 1) if "(\n" in mi.group(0) else mi.group(0).replace("(", "(Photo, ", 1)
                else:
                    new = mi.group(0).replace("import ", "import Photo, ", 1)
                s = s[:mi.start()] + new + s[mi.end():]
                mi = re.search(r"^from \.models import (\(([^)]*)\)|([^\n]*))\n", s, re.M | re.S)
            # put constants after the last top-level import line
            last = max(mm.end() for mm in re.finditer(r"^(from [^\n]+ import (\([^)]*\)|[^\n(]+)|import [^\n]+)\n", s, re.M | re.S) if mm.start() < 6000)
            s = s[:last] + consts + s[last:]
            manual = []
            for pid, regs, step, attach in items:
                for rid in attach:
                    mr = re.search(rf'^(\s*)id="{re.escape(rid)}"', s, re.M)
                    if mr and s[:mr.start()].rstrip().endswith("("):
                        eol = s.index("\n", mr.start())
                        if s[:eol].rstrip().endswith(","):
                            s = s[:eol + 1] + f"{mr.group(1)}photo={const(pid)},\n" + s[eol + 1:]
                        else:
                            s = s[:mr.start()] + f"{mr.group(1)}photo={const(pid)},\n" + s[mr.start():]
                    else:
                        manual.append((rid, const(pid)))
            if manual:
                s = s.rstrip("\n") + "\n\n# Regions built by helpers take their photographs here.\n_REGION_PHOTOS = {" + ", ".join(f"{json.dumps(r)}: {c}" for r, c in manual) + "}\nfor _region in ANATOMY.regions:\n    if _region.id in _REGION_PHOTOS:\n        _region.photo = _REGION_PHOTOS[_region.id]\n"
            p.write_text(s); print("anat  ", twin, "manual:", manual)
main(sys.argv[1:])
