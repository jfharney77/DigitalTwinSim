# Lambda — NVIDIA Quantum-X Photonics co-packaged-optics switches

Open `setup.html` in a browser for the drawing.

The hardware in this setup is NVIDIA's. Lambda names no server or rack maker, so the two
Dell twins on the page are tagged `representative` and drawn dashed.

The publicly reported facts:

- **Lambda, March 16, 2026 (GTC 2026 post):** an AI factory with 10,000+ NVIDIA GB300
  GPUs, GB300 NVL72 clusters, and "one of the largest deployments of NVIDIA Quantum-X
  InfiniBand Photonics co-packaged optics switches to date", described as running in
  production.
- **Lambda, June 1, 2026 (teardown post, Khushboo Goel):** an engineering sample of the
  Quantum-X InfiniBand Photonics Q3450-LD, shown installed in a rack. 4U, liquid cooled,
  144 × 800 Gb/s InfiniBand over 144 MPO connectors, 115.2 Tb/s, 18 removable external
  laser modules feeding eight ports each, 48 V DC busbar input, four UDQ4 coolant
  connections on two internal loops. 3.95 kW against 7.0 kW for a standard switch. A
  planning table (10,368 GB300 GPUs, 216 switches, 658 kW freed), with the caveat that
  CPO "doesn't automatically add to the number of deployable GPUs". Lasers stay external
  to remain field-serviceable; the rest of the optical path is in the sealed package.
  Lambda and NVIDIA worked together on rack design, power delivery, cooling and fibre
  termination.
- **Glenn Lockwood's notes:** Lambda was among the first GPU cloud providers to deploy
  the switch in production beside GB300 NVL72, in June 2026.
- **NVIDIA:** the switch has 144 ports of 800 Gb/s InfiniBand and is liquid cooled; a
  GB300 NVL72 rack holds 72 Blackwell Ultra GPUs and 36 Grace CPUs, with ConnectX-8
  SuperNICs giving each GPU 800 Gb/s.

Limits. Lambda's two posts differ on status: production in March, an engineering sample
in June. The page states both and does not resolve it. Lambda publishes no site, switch
count, topology, adapter model or rack maker. The page's "at least 139 racks" is our
division (10,000 ÷ 72). Lambda's planning table is a sizing model, not a description of
its own cluster.

Twins referenced by the drawing (frontend ports; start each with `scripts/dev.sh <name>`):

| Block | Twin | Port | Basis |
|---|---|---|---|
| Q3450-LD co-packaged-optics switches | `NvidiaQuantumXPhotonics/` | 5274 | sourced |
| Network adapters in the GPU racks | `NvidiaConnectX8/` | 5273 | inferred |
| GB300 NVL72 racks | `DellPowerEdgeXE9712/` | 5181 | representative |
| The same fabric with pluggable optics | `DellQuantumX800/` | 5202 | representative |

Not opened, and not cited: Business Wire's copy of Lambda's March 16, 2026 release and
Data Center Dynamics' report (both HTTP 403). A CASRAI page placing the deployment in
Quebec and dating an announcement to SC26 was seen only as a search excerpt and is not
relied on; no location is stated on the page.

## Photos

No openly licensed photograph of Lambda's AI factory or of the Q3450-LD switch was found; `setup.html` shows only the drawing.

<!-- photos:end -->

Sources:
- https://lambda.com/blog/unbox-one-of-nvidias-first-co-packaged-optics-samples-with-lambda
- https://lambda.com/blog/lambda-at-gtc-2026-building-the-superintelligence-cloud
- https://www.glennklockwood.com/garden/spectrum-x-photonics
- https://wccftech.com/nvidia-first-co-packaged-optics-switch-lands-at-lambda-cutting-3kw-per-rack/
- https://nvidianews.nvidia.com/news/nvidia-spectrum-x-co-packaged-optics-networking-switches-ai-factories
- https://www.nvidia.com/en-us/data-center/gb300-nvl72/
