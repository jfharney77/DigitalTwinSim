"""Append a '## Photos' section to each Nvidia twin's README (idempotent) and the per-twin photo test."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from apply import CFG, ROOT
SEARCHED = {
 "NvidiaGeForceRTX5090": '"RTX 5090", "RTX 5090 Founders Edition", "GeForce RTX 5080", "12VHPWR", "12V-2x6" and the category "16-pin 12VHPWR connector". No licence-reviewed photograph of the Founders Edition card or its board was found, so the card shown is a partner card and the plug is the RTX 40-series adapter; both captions say so.',
 "NvidiaDLSS": '"DLSS" and "RTX 5090". DLSS is software, so the photograph is of hardware it runs on and is captioned as that.',
 "NvidiaReflex": '"Nvidia Reflex", "Nvidia Reflex Analyzer", "Nvidia LDAT" and "RTX 5090". Nothing shows Reflex or a latency analyzer; the photograph is of a graphics card, the GPU stage, and is captioned as that.',
 "NvidiaMIG": '"Nvidia H100", "Nvidia A100 GPU" and the categories "NVIDIA HGX H100" and "Nvidia". The H100 is the part this twin slices.',
 "NvidiaNIM": '"Nvidia H100", "Nvidia L40S", "Nvidia L4 GPU", "GPU server Nvidia". NIM is software; the photograph is an example of a GPU a container finds, and is captioned as that.',
 "NvidiaTriton": '"Nvidia HGX", "GPU server Nvidia", "Supermicro GPU server", "Nvidia Tesla T4". Triton is software; the photograph is an example of GPU hardware an instance runs on, and is captioned as that.',
 "NvidiaRunAI": '"Nvidia DGX", "Nvidia HGX", "Nvidia server rack", "GPU server Nvidia". Run:ai is software; the photograph is the GPU board of one server of the kind a pool is made of, and is captioned as that.',
 "NvidiaGraceCPU": '"Nvidia Grace", "Grace CPU Superchip", "Grace Hopper superchip" and the categories "NVIDIA Grace Hopper Superchip" and "NVIDIA GB200". No openly licensed still photograph of a Grace CPU Superchip module or of a Grace-only server was found (Commons has videos only); the photograph is a Grace processor on a GB200 board and is captioned as that.',
 "NvidiaVeraRubinNVL72": '"Vera Rubin Nvidia", "Vera Rubin compute tray", "Nvidia Rubin", "NVL72", "Nvidia GTC 2026", "Nvidia CES 2026", "Nvidia Computex 2026" and the category "NVIDIA GB200 NVL72". Nothing shows Vera Rubin hardware; both photographs are of the GB200 generation before it and are captioned as that.',
 "NvidiaKyber800VDC": '"Nvidia Kyber", "Kyber", "HVDC rectifier data center", "Open Rack power shelf", "Open Rack busbar", "data center busbar". Nothing shows Kyber or an 800 V DC power path, which is announced and not in service; the photograph is of the rack design it replaces and is captioned as that.',
 "NvidiaQuantumXPhotonics": '"co-packaged optics", "Nvidia photonics switch", "silicon photonics", "Ethernet switch co-packaged", "OSFP", "QSFP transceiver", "QSFP-DD", "MPO connector fiber" and the category "NVIDIA Quantum-X800". No photograph of a Quantum-X Photonics or Spectrum-X Photonics switch was found; the three photographs show the pluggable generation, a pluggable module and a fibre connector, and are captioned as those.',
 "NvidiaConnectX8": '"ConnectX-8", "ConnectX-7", "ConnectX-6", "ConnectX-5", "ConnectX-4", "ConnectX-3", "Mellanox ConnectX", "Mellanox MCX", "Mellanox network card", "OCP NIC 3.0" and the categories "Mellanox" and "NVIDIA ConnectX-7 SmartNIC". No photograph of a ConnectX-8 was found; the two photographs show earlier generations and are captioned as those.',
 "NvidiaJetsonOrinNanoSuper": '"Jetson Orin Nano", "Jetson Orin Nano Super", "Jetson Orin", "Nvidia Jetson developer kit" and the category "Nvidia Jetson". No photograph of the Orin Nano kit or module was found; the photograph is of the sibling Orin NX module and is captioned as that.',
 "NvidiaJetsonAGXThor": '"Jetson AGX Thor", "Jetson Thor", "Nvidia Thor", "Nvidia Jetson developer kit" and the category "Nvidia Jetson". No photograph of the Thor kit or the T5000 module was found; the photograph is of the previous generation\'s kit and is captioned as that.',
 "NvidiaDRIVEHyperion": '"Nvidia Drive", "Drive Hyperion", "Nvidia Drive AGX", "Drive PX 2", "Nvidia autonomous vehicle", "Volvo EX90 lidar", "Waymo Jaguar sensors". No photograph of DRIVE AGX Thor or of a Hyperion 10 vehicle was found; the photographs are of the 2015 ancestor and of a lidar on a production car, and are captioned as those.',
 "NvidiaGeForceNOW": '"GeForce Now", "Nvidia Shield", "Nvidia RTX Blade", "Nvidia server rack" and the categories "Shield TV" and "Nvidia GRID". No photograph of a GeForce NOW server was found; the photograph is of a client device and is captioned as that.',
}
NONE = {
 "NvidiaBlueField3": 'No photograph ships. Wikimedia Commons was searched on 2026-11-27 and 2026-11-30 for "BlueField DPU", "BlueField-3", "BlueField-2", "Mellanox BlueField", "Nvidia DPU", "SmartNIC" and "data processing unit DPU card", and through the categories "Mellanox", "Nvidia products" and "NVIDIA ConnectX-7 SmartNIC". Nothing showing a BlueField card of any generation was found, and no look-alike adapter is shown in its place.',
 "NvidiaGSync": 'No photograph ships. Wikimedia Commons was searched on 2026-11-27 and 2026-11-30 for "G-Sync", "G-Sync monitor", "G-Sync module board", "ROG Swift monitor", "PG278Q", "Acer Predator XB monitor" and "gaming monitor 360Hz". No photograph of a G-SYNC module, a G-SYNC monitor or a Pulsar display was found. One screenshot of the NVIDIA app was looked at and declined ([`images.json`](images.json), `declined`).',
 "NvidiaIGX": 'No photograph ships. Wikimedia Commons was searched on 2026-11-27 and 2026-11-30 for "Nvidia IGX", "IGX Orin", "IGX Thor", "Clara Holoscan", "RTX PRO 6000 Blackwell" and "surgical robot operating room". Nothing showing an IGX board or system was found, and a Jetson kit or an unrelated surgical robot would be a look-alike.',
 "NvidiaOmniverse": 'No photograph ships. Wikimedia Commons was searched on 2026-11-27 and 2026-11-30 for "Nvidia Omniverse". Omniverse is software; the results were people at events and unrelated artwork, and nothing shows hardware this twin draws.',
}
TEST = '''

def test_a_step_shows_a_photo_only_of_a_region_it_lights():
    """future_enhancements/03: a photo appears only on a beat that lights a
    region it illustrates, never on the first beat, and every photo the tour
    carries is local, used and mapped to real regions."""
    import pathlib

    from app.anatomy import ANATOMY
    from app.tour import PHOTO_REGIONS, TOUR_RESPONSE

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    tour = TOUR_RESPONSE.tour
    photos = {p.id: p for p in tour.photos}
    assert photos and set(photos) == set(PHOTO_REGIONS)
    region_ids = {r.id for r in ANATOMY.regions}
    for pid, regions in PHOTO_REGIONS.items():
        assert regions and set(regions) <= region_ids, pid
        assert photos[pid].url.startswith("/photos/"), pid
        assert (public / photos[pid].url.lstrip("/")).is_file(), pid
        assert photos[pid].caption.strip() and photos[pid].credit.strip(), pid
    assert tour.steps[0].photo_id is None, "never on the first beat"
    shown = set()
    for step in tour.steps:
        if step.photo_id is None:
            continue
        shown.add(step.photo_id)
        lit = set(PHOTO_REGIONS[step.photo_id]) & set(step.region_ids)
        assert lit, f"{step.id} shows {step.photo_id} and lights none of its regions"
    assert shown == set(photos), "a photo no step shows"


def test_region_photos_are_the_tours_photos():
    """The anatomy page and the tour show the same file, caption and credit,
    and a region carries a photograph only if the photograph illustrates it."""
    from app.anatomy import ANATOMY
    from app.tour import PHOTO_REGIONS, TOUR_RESPONSE

    by_url = {p.url: p for p in TOUR_RESPONSE.tour.photos}
    attached = [r for r in ANATOMY.regions if r.photo is not None]
    assert attached
    for r in attached:
        photo = by_url[r.photo.url]
        assert (r.photo.caption, r.photo.credit) == (photo.caption, photo.credit), r.id
        assert r.id in PHOTO_REGIONS[photo.id], r.id
'''
def section(twin):
    lp = ROOT / twin / "photos.lock.json"
    if not lp.exists(): lp = pathlib.Path(__file__).parent.parent / "prelock" / f"{twin}.json"
    lock = {e["id"]: e for e in json.loads(lp.read_text())["images"]}
    man = json.loads((ROOT / twin / "images.json").read_text())
    out = ["## Photos", "",
           "Each photograph is a local file under `frontend/public/photos/`, fetched from",
           "Wikimedia Commons and locked by `scripts/fetch_images.py` (the repo's",
           "[image pipeline](../docs/IMAGE_PIPELINE.md)); nothing is hotlinked. The manifest",
           "is [`images.json`](images.json), the record of source, licence, author and",
           "hashes is [`photos.lock.json`](photos.lock.json), and the credits are collected",
           "in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md). Each Commons page was read before",
           "the file was added. A photograph shows on the tour beat named (behind the",
           "\"Show the photo\" button) and on the anatomy page for the region named.",
           "",
           "| Image | Tour beat | Region | What it actually shows | Credit |", "|---|---|---|---|---|"]
    what = {m["id"]: m["illustrates"] for m in man["images"]}
    for pid, regs, step, attach in CFG[twin]:
        e = lock[pid]
        title = e["source"]["commons_title"].removeprefix("File:")
        out.append(f"| `{pid}` | `{step}` | {', '.join('`'+a+'`' for a in attach)} | {e['caption']} (Commons file \"{title}\") | {e['credit']} |")
    out += ["", f"Searched on Commons, 2026-11-27 and 2026-11-30: {SEARCHED[twin]}"]
    dec = man.get("declined", [])
    if dec:
        out += ["", "Looked at and declined (also under `declined` in `images.json`):", ""]
        for d in dec:
            out.append(f"- \"{d['commons'].removeprefix('File:')}\": {d['reason']}")
    return "\n".join(out) + "\n"
def put(twin, text):
    p = ROOT / twin / "README.md"; s = p.read_text()
    if "\n## Photos\n" in s:
        a = s.index("\n## Photos\n") + 1
        b = s.find("\n## ", a + 5)
        s = s[:a] + text + ("\n" + s[b + 1:] if b != -1 else "")
    elif "\n## Layout\n" in s:
        a = s.index("\n## Layout\n") + 1
        s = s[:a] + text + "\n" + s[a:]
    else:
        s = s.rstrip("\n") + "\n\n" + text
    p.write_text(s)
only = sys.argv[1:]
for twin in CFG:
    if only and twin not in only: continue
    put(twin, section(twin))
    t = ROOT / twin / "backend/tests/test_tour.py"; s = t.read_text()
    if "test_a_step_shows_a_photo_only_of_a_region_it_lights" not in s:
        t.write_text(s.rstrip("\n") + "\n" + TEST)
    print("readme+test", twin)
for twin, line in NONE.items():
    if only and twin not in only: continue
    put(twin, "## Photos\n\n" + line + "\n")
    print("readme", twin)
