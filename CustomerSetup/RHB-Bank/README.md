# RHB Banking Group — Malaysia

Open `setup.html` in a browser for the drawing.

The publicly reported facts: RHB is a featured Dell customer story for PowerProtect Cyber
Recovery — securing data with an air-gapped, immutable vault and AI-driven analytics
(CyberSense, which Dell now brands Cyber Detect for PowerProtect) so recoveries start from a
provably clean copy. PowerProtect Cyber Recovery is
the first solution endorsed under the Sheltered Harbor standard for financial-sector data
vaulting and counts 1,300+ customers.

This setup is the one deployment pattern two of the repo's twins were explicitly built to
model as a pair: `DellPowerProtect/` (does a copy survive?) and `DellCyberDetect/`
(which copy is clean?).

Twins referenced by the drawing (frontend ports — start each with its `scripts/start_all.sh`):

| Block | Twin | Port |
|---|---|---|
| Backup + air gap + vault + clean room | `DellPowerProtect/` | 5183 |
| CyberSense-style content analytics | `DellCyberDetect/` | 5192 |
| Production storage (representative) | `DellPowerStore/` | 5175 |
| Core-banking storage (representative) | `DellPowerMax/` | 5178 |

Note: PowerMax (8005/5178) and CyberDetect (8019/5192) follow the port plan in `ports.json`.
PowerMax no longer shares its ports: PowerSwitchE3200 moved to 8159/5332 on 2026-12-19.

## Photos

No openly licensed photograph of RHB's data centres or its recovery vault was found; `setup.html` shows only the drawing.

<!-- photos:end -->

Sources:
- https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/powerprotect-cyber-recovery
- https://www.delltechnologies.com/asset/en-us/products/data-protection/industry-market/h18661-dell-powerprotect-cyber-recovery-reference-architecture-wp.pdf
- https://indexengines.com/products/cybersense-for-dell-technologies/
