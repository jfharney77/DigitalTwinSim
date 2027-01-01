# Every app opened in a real browser, 2027-01-01

All 382 apps were started with their own backend and opened in Chromium on Vite 6: every route in each `smoke.json`, 767 runs in all. The 179 apps that had never been opened also ran at phone width and with the keyboard alone. The other 203 had been opened before, and ran only the plain check.

| Run | Command | Apps |
|---|---|---|
| Light | `scripts/smoke.sh <App>` | 382 |
| Phone | `scripts/smoke.sh <App> --mobile` | 179 |
| Keyboard | `scripts/smoke.sh <App> --keyboard` | 179 |
| Dark | `scripts/smoke.sh <App> --dark` | 27 |

**Dark was run on only 27 apps**, to save time. 16 runs failed at first. 14 of them passed when run again, after the fixes below. The other two are `DellAlienware` and `compose` by keyboard: the page that the check opens has no keyboard map there, which `e2e/README.md` now says.

## What failed

| App and run | Cause | What was done |
|---|---|---|
| `DellAlienwareOLED39`, `DellDesksideAgenticAI`, phone | Tick boxes too small for a thumb | The label is 44 px tall on phones, in the shared skin |
| `PhysicsMX7000`, phone | The sled buttons were 30 px wide | 44 px on phones |
| `DellPowerEdgeMX7000`, phone | Held addresses too faint, 4.26:1 | A lighter grey |
| `PhysicsDisplay`, light and phone | Two labels under 11 px | They use the shared minimum |
| `DellPowerSwitchE3200`, phone | The check wanted a drawing 80 px tall, and a switch's front is a thin strip | 24 px is enough on a phone |
| `DellPowerFlex`, phone | The check measured a link inside a sentence as a button | Links in running text are left out |
| `DellPowerProtectOne`, `PhysicsClient`, phone | The check looked for something a phone hides on purpose | `visibleOnDesktop` in the manifest |
| `DellPowerEdgeR770`, keyboard | The check took a tick box for the play button | It picks a button that steps |
| `PhysicsMX7000`, keyboard | The check expected a region's name without its live reading | It compares the label |
| `DellPowerEdgeXE9712`, light | Two runs wrote to one results folder | No fault in the app |
| `DellOpenManageVMware`, light | Its port was still in use | No fault in the app |

## Every app

"–" means not run.

| App | Light | Phone | Keyboard | Dark | Date |
|---|---|---|---|---|---|
| `DDR5DIMM` | pass | pass | pass | pass | 2027-01-01 |
| `Dell14S` | pass | pass | pass | pass | 2027-01-01 |
| `Dell15Laptop` | pass | pass | pass | pass | 2027-01-01 |
| `Dell27Plus4K` | pass | pass | pass | pass | 2027-01-01 |
| `DellAIOpsIncidentManagement` | pass | – | – | – | 2027-01-01 |
| `DellAX770` | pass | – | – | – | 2027-01-01 |
| `DellAccidentalDamage` | pass | – | – | – | 2027-01-01 |
| `DellAlienware` | pass | pass | no map | pass | 2027-01-01 |
| `DellAlienware25` | pass | pass | pass | pass | 2027-01-01 |
| `DellAlienware25QDOLED` | pass | – | – | – | 2027-01-01 |
| `DellAlienware27DualResolution` | pass | – | – | – | 2027-01-01 |
| `DellAlienware27QDOLED` | pass | pass | pass | pass | 2027-01-01 |
| `DellAlienware34QDOLED` | pass | – | – | – | 2027-01-01 |
| `DellAlienwareAW3226Q` | pass | – | – | – | 2027-01-01 |
| `DellAlienwareArea51` | pass | pass | pass | pass | 2027-01-01 |
| `DellAlienwareAurora` | pass | pass | pass | pass | 2027-01-01 |
| `DellAlienwareOLED39` | pass | pass, second run | pass | pass | 2027-01-01 |
| `DellAlienwareProHeadset` | pass | – | – | – | 2027-01-01 |
| `DellAlienwareProKeyboard` | pass | – | – | – | 2027-01-01 |
| `DellAlienwareProMouse` | pass | pass | pass | pass | 2027-01-01 |
| `DellAvamar` | pass | – | – | – | 2027-01-01 |
| `DellBreakoutCable100To25` | pass | – | – | – | 2027-01-01 |
| `DellCableManagementArm` | pass | – | – | – | 2027-01-01 |
| `DellChassisIntrusion` | pass | – | – | – | 2027-01-01 |
| `DellChromebook11` | pass | – | – | – | 2027-01-01 |
| `DellChromebook14` | pass | pass | pass | pass | 2027-01-01 |
| `DellCircularDesign` | pass | pass | pass | pass | 2027-01-01 |
| `DellClientDeviceManager` | pass | – | – | – | 2027-01-01 |
| `DellCloudIQ` | pass | pass | pass | pass | 2027-01-01 |
| `DellCloudLink` | pass | – | – | – | 2027-01-01 |
| `DellCloudSnapshotManager` | pass | – | – | – | 2027-01-01 |
| `DellComfortViewPlus` | pass | – | – | – | 2027-01-01 |
| `DellCommandSecureBIOS` | pass | – | – | – | 2027-01-01 |
| `DellCompactKeyboardKB740` | pass | – | – | – | 2027-01-01 |
| `DellConferenceMonitorP5525QC` | pass | – | – | – | 2027-01-01 |
| `DellConnectedProvisioning` | pass | – | – | – | 2027-01-01 |
| `DellConnectrixDCX7` | pass | pass | pass | pass | 2027-01-01 |
| `DellConnectrixDS7710B` | pass | pass | pass | pass | 2027-01-01 |
| `DellConnectrixDS7730B` | pass | – | – | – | 2027-01-01 |
| `DellConnectrixDS8820B` | pass | – | – | – | 2027-01-01 |
| `DellConnectrixMDS9396V` | pass | – | – | – | 2027-01-01 |
| `DellConnectrixMP7850B` | pass | – | – | – | 2027-01-01 |
| `DellContainerStorageModules` | pass | – | – | – | 2027-01-01 |
| `DellControlledTurbo` | pass | – | – | – | 2027-01-01 |
| `DellCreatorEditionDesktop` | pass | – | – | – | 2027-01-01 |
| `DellCyberDetect` | pass | pass | pass | pass | 2027-01-01 |
| `DellDataDestruction` | pass | – | – | – | 2027-01-01 |
| `DellDataDomainCloudTier` | pass | – | – | – | 2027-01-01 |
| `DellDataDomainInstantAccess` | pass | – | – | – | 2027-01-01 |
| `DellDataDomainLowBandwidth` | pass | – | – | – | 2027-01-01 |
| `DellDataDomainRetentionLock` | pass | – | – | – | 2027-01-01 |
| `DellDataDomainVirtualEdition` | pass | – | – | – | 2027-01-01 |
| `DellDataLakehouse` | pass | pass | pass | pass | 2027-01-01 |
| `DellDataOrchestrationEngine` | pass | – | – | – | 2027-01-01 |
| `DellDataProcessingEngine` | pass | – | – | – | 2027-01-01 |
| `DellDataProtectionAdvisor` | pass | – | – | – | 2027-01-01 |
| `DellDataSearchEngine` | pass | – | – | – | 2027-01-01 |
| `DellDesksideAgenticAI` | pass | pass, second run | pass | pass | 2027-01-01 |
| `DellDiskLibraryDLm8700` | pass | – | – | – | 2027-01-01 |
| `DellDisplayPeripheralManager` | pass | – | – | – | 2027-01-01 |
| `DellE2426H` | pass | – | – | – | 2027-01-01 |
| `DellEnterpriseHub` | pass | – | – | – | 2027-01-01 |
| `DellEnterpriseSONiC` | pass | – | – | – | 2027-01-01 |
| `DellExascale` | pass | pass | pass | pass | 2027-01-01 |
| `DellExtendedBatteryService` | pass | – | – | – | 2027-01-01 |
| `DellFaultResilientMemory` | pass | – | – | – | 2027-01-01 |
| `DellForeignCardCooling` | pass | – | – | – | 2027-01-01 |
| `DellFortZero` | pass | pass | pass | pass | 2027-01-01 |
| `DellHBA465i` | pass | – | – | – | 2027-01-01 |
| `DellHuddleMonitorP4326QEB` | pass | – | – | – | 2027-01-01 |
| `DellIDRAC` | pass | pass | pass | pass | 2027-01-01 |
| `DellIDRACHeatAllowance` | pass | – | – | – | 2027-01-01 |
| `DellIDRACLockdown` | pass | – | – | – | 2027-01-01 |
| `DellIDRACSharedPort` | pass | – | – | – | 2027-01-01 |
| `DellIDRACVirtualMedia` | pass | – | – | – | 2027-01-01 |
| `DellIR7000` | pass | pass | pass | pass | 2027-01-01 |
| `DellImageAssist` | pass | – | – | – | 2027-01-01 |
| `DellIncidentRecoveryRetainer` | pass | – | – | – | 2027-01-01 |
| `DellInsightIQ` | pass | – | – | – | 2027-01-01 |
| `DellIntegratedRack5000` | pass | – | – | – | 2027-01-01 |
| `DellIntegratedRackController` | pass | – | – | – | 2027-01-01 |
| `DellKeepYourHardDrive` | pass | – | – | – | 2027-01-01 |
| `DellLACPFallback` | pass | – | – | – | 2027-01-01 |
| `DellLatitude7350Detachable` | pass | – | – | – | 2027-01-01 |
| `DellLatitude7455` | pass | – | – | – | 2027-01-01 |
| `DellLifecycleController` | pass | – | – | – | 2027-01-01 |
| `DellLiveOptics` | pass | – | – | – | 2027-01-01 |
| `DellLogisticsOnlineInventory` | pass | – | – | – | 2027-01-01 |
| `DellLongLifeBattery` | pass | – | – | – | 2027-01-01 |
| `DellME5AutoTiering` | pass | – | – | – | 2027-01-01 |
| `DellMainframeZDP` | pass | – | – | – | 2027-01-01 |
| `DellManagementPortal` | pass | – | – | – | 2027-01-01 |
| `DellMatchedPowerSupplies` | pass | – | – | – | 2027-01-01 |
| `DellMetroNode` | pass | – | – | – | 2027-01-01 |
| `DellMigrate` | pass | – | – | – | 2027-01-01 |
| `DellMixedUseDrive` | pass | – | – | – | 2027-01-01 |
| `DellMonitorP2424HT` | pass | – | – | – | 2027-01-01 |
| `DellMonitorP2425E` | pass | – | – | – | 2027-01-01 |
| `DellMonitorP8624QT` | pass | – | – | – | 2027-01-01 |
| `DellMouseMS526C` | pass | – | – | – | 2027-01-01 |
| `DellNVMePrepareToRemove` | pass | – | – | – | 2027-01-01 |
| `DellNativeEdge` | pass | pass | pass | pass | 2027-01-01 |
| `DellNetWorker` | pass | – | – | – | 2027-01-01 |
| `DellOS10ZeroTouch` | pass | – | – | – | 2027-01-01 |
| `DellObjectScale` | pass | pass | pass | pass | 2027-01-01 |
| `DellObjectScaleX560` | pass | – | – | – | 2027-01-01 |
| `DellOneFSSmallFiles` | pass | – | – | – | 2027-01-01 |
| `DellOneFSTransferLimits` | pass | – | – | – | 2027-01-01 |
| `DellOnsiteDiagnosis` | pass | – | – | – | 2027-01-01 |
| `DellOpenManageAnsible` | pass | – | – | – | 2027-01-01 |
| `DellOpenManageEnterprise` | pass | pass | pass | pass | 2027-01-01 |
| `DellOpenManageMobile` | pass | – | – | – | 2027-01-01 |
| `DellOpenManageServiceNow` | pass | – | – | – | 2027-01-01 |
| `DellOpenManageVMware` | pass, second run | – | – | – | 2027-01-01 |
| `DellOptimizer` | pass | – | – | – | 2027-01-01 |
| `DellOwnershipTransfer` | pass | – | – | – | 2027-01-01 |
| `DellPCaaS` | pass | – | – | – | 2027-01-01 |
| `DellPERC13` | pass | pass | pass | pass | 2027-01-01 |
| `DellPERCCapacityExpansion` | pass | – | – | – | 2027-01-01 |
| `DellPERCPatrolRead` | pass | – | – | – | 2027-01-01 |
| `DellPERCS160` | pass | – | – | – | 2027-01-01 |
| `DellPeakShift` | pass | – | – | – | 2027-01-01 |
| `DellPortableMonitorP1425` | pass | – | – | – | 2027-01-01 |
| `DellPowerCoolERDHx` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeC6600` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeHS5610` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeM9825` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeMX7000` | pass | pass, second run | pass | – | 2027-01-01 |
| `DellPowerEdgeR260` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeR360` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR470` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR4715` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeR570` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR5715` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR640` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR650` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR6525` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR660` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR660xs` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR6615` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR670` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR6715` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR6725` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR740` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR740xd` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR750` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR7515` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR7525` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR760` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR760Thermal` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR760xa` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR760xd2` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR760xs` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR7615` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR7625` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR770` | pass | pass | pass, second run | – | 2027-01-01 |
| `DellPowerEdgeR770AP` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR7715` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR7725` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR7725xd` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR860` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeR8815` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeR940` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeR960` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR9810` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeR9815` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeR9825` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeSmartFlow` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeStaticRails` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeT160` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeT360` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeT560` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXE7100` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeXE7740` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXE8545` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeXE8640` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXE8812` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXE9680` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXE9685L` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXE9712` | pass, second run | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXE9780` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXE9785` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeXE9785L` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXR5610` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXR8610t` | pass | – | – | – | 2027-01-01 |
| `DellPowerEdgeXR8720t` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerEdgeXR9700` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerFlex` | pass | pass, second run | pass | – | 2027-01-01 |
| `DellPowerFlexPublicCloud` | pass | – | – | – | 2027-01-01 |
| `DellPowerManager` | pass | – | – | – | 2027-01-01 |
| `DellPowerMax` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerMaxDataReduction` | pass | – | – | – | 2027-01-01 |
| `DellPowerPath` | pass | – | – | – | 2027-01-01 |
| `DellPowerProtect` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerProtectBackupServices` | pass | – | – | – | 2027-01-01 |
| `DellPowerProtectDD9410` | pass | – | – | – | 2027-01-01 |
| `DellPowerProtectDDReadyNode` | pass | – | – | – | 2027-01-01 |
| `DellPowerProtectDM5500` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerProtectDataManager` | pass | – | – | – | 2027-01-01 |
| `DellPowerProtectOne` | pass | pass, second run | pass | – | 2027-01-01 |
| `DellPowerRack` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerScale` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerScaleA3100` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleAccessZones` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleAzure` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerScaleCloudPools` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleCybersecurity` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerScaleF210` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleF910` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerScaleH710` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerScaleMetadataIQ` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerScalePA110` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleSmartConnect` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleSmartLockCompliance` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleSmartQuotas` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleSnapshotIQ` | pass | – | – | – | 2027-01-01 |
| `DellPowerScaleSyncIQ` | pass | – | – | – | 2027-01-01 |
| `DellPowerStore` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerStore1200T` | pass | – | – | – | 2027-01-01 |
| `DellPowerStore500T` | pass | – | – | – | 2027-01-01 |
| `DellPowerStoreElite` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchE3200` | pass | pass, second run | pass | – | 2027-01-01 |
| `DellPowerSwitchE3224F` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchN1108EP` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchN2248PX` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchN3248TE` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchS3248T` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchS4348T` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchS5212F` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchS5224F` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchS5232F` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchS5296F` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchS5448F` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchSN5400` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchSN5600D` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchSN5610` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchSN6000` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchSN6600` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchZ9432F` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerSwitchZ9864F` | pass | – | – | – | 2027-01-01 |
| `DellPowerSwitchZ9964F` | pass | pass | pass | – | 2027-01-01 |
| `DellPowerVaultMD2424` | pass | – | – | – | 2027-01-01 |
| `DellPowerVaultME5284` | pass | – | – | – | 2027-01-01 |
| `DellPrecision7875Tower` | pass | – | – | – | 2027-01-01 |
| `DellPrecision7960Tower` | pass | – | – | – | 2027-01-01 |
| `DellPremiumPanelExchange` | pass | – | – | – | 2027-01-01 |
| `DellPrivateCloud` | pass | pass | pass | – | 2027-01-01 |
| `DellPro13TwoInOne` | pass | – | – | – | 2027-01-01 |
| `DellPro14` | pass | – | – | – | 2027-01-01 |
| `DellPro14Premium` | pass | pass | pass | – | 2027-01-01 |
| `DellPro24AllInOnePlus` | pass | – | – | – | 2027-01-01 |
| `DellPro5HeadsetWH527` | pass | – | – | – | 2027-01-01 |
| `DellPro5Micro` | pass | pass | pass | – | 2027-01-01 |
| `DellPro5WirelessHeadset` | pass | pass | pass | – | 2027-01-01 |
| `DellPro5WirelessSpeakerphone` | pass | pass | pass | – | 2027-01-01 |
| `DellPro7Webcam` | pass | pass | pass | – | 2027-01-01 |
| `DellProAIStudio` | pass | – | – | – | 2027-01-01 |
| `DellProActivePenPN526` | pass | – | – | – | 2027-01-01 |
| `DellProEducation11` | pass | – | – | – | 2027-01-01 |
| `DellProKB525C` | pass | – | – | – | 2027-01-01 |
| `DellProKM555` | pass | pass | pass | – | 2027-01-01 |
| `DellProKM746` | pass | pass | pass | – | 2027-01-01 |
| `DellProMaxGB10` | pass | pass | pass | – | 2027-01-01 |
| `DellProMaxGB300` | pass | pass | pass | – | 2027-01-01 |
| `DellProMaxMicro` | pass | pass | pass | – | 2027-01-01 |
| `DellProMaxPlus` | pass | pass | pass | – | 2027-01-01 |
| `DellProMaxSlim` | pass | pass | pass | – | 2027-01-01 |
| `DellProMaxTowerT2` | pass | pass | pass | – | 2027-01-01 |
| `DellProMonitorArmMDA20` | pass | pass | pass | – | 2027-01-01 |
| `DellProP27Conferencing` | pass | pass | pass | – | 2027-01-01 |
| `DellProPlusEarbuds` | pass | pass | pass | – | 2027-01-01 |
| `DellProPrecision5` | pass | pass | pass | – | 2027-01-01 |
| `DellProPrecision516S` | pass | – | – | – | 2027-01-01 |
| `DellProPrecision7R1` | pass | pass | pass | – | 2027-01-01 |
| `DellProPrecision9T2` | pass | pass | pass | – | 2027-01-01 |
| `DellProPrecision9T4` | pass | – | – | – | 2027-01-01 |
| `DellProPrecision9T6` | pass | – | – | – | 2027-01-01 |
| `DellProPremiumHeadset` | pass | pass | pass | – | 2027-01-01 |
| `DellProRugged10Tablet` | pass | – | – | – | 2027-01-01 |
| `DellProRugged12Tablet` | pass | pass | pass | – | 2027-01-01 |
| `DellProRugged14` | pass | pass | pass | – | 2027-01-01 |
| `DellProSlimPlusXE5` | pass | – | – | – | 2027-01-01 |
| `DellProSmartDock` | pass | – | – | – | 2027-01-01 |
| `DellProSmartcardKeyboardKB813` | pass | – | – | – | 2027-01-01 |
| `DellProSupportInfrastructure` | pass | – | – | – | 2027-01-01 |
| `DellProTower` | pass | pass | pass | – | 2027-01-01 |
| `DellProTravelHubDA326` | pass | – | – | – | 2027-01-01 |
| `DellProWebcamWB5023` | pass | – | – | – | 2027-01-01 |
| `DellQSAAdapter` | pass | – | – | – | 2027-01-01 |
| `DellQuantumX800` | pass | pass | pass | – | 2027-01-01 |
| `DellRackConsoleFPM185` | pass | – | – | – | 2027-01-01 |
| `DellRecoverPointForVMs` | pass | – | – | – | 2027-01-01 |
| `DellRepositoryManager` | pass | – | – | – | 2027-01-01 |
| `DellRuggedControlCenter` | pass | – | – | – | 2027-01-01 |
| `DellS3225QC` | pass | – | – | – | 2027-01-01 |
| `DellSE2726HGS` | pass | – | – | – | 2027-01-01 |
| `DellSFlow` | pass | – | – | – | 2027-01-01 |
| `DellSRDFAsynchronous` | pass | – | – | – | 2027-01-01 |
| `DellSafeBIOS` | pass | pass | pass | – | 2027-01-01 |
| `DellSafeDataAbsolute` | pass | – | – | – | 2027-01-01 |
| `DellSafeID` | pass | pass | pass | – | 2027-01-01 |
| `DellSafeShutter` | pass | – | – | – | 2027-01-01 |
| `DellSafeSupplyChain` | pass | – | – | – | 2027-01-01 |
| `DellSecureConnectGateway` | pass | pass | pass | – | 2027-01-01 |
| `DellSecureEnterpriseKeyManager` | pass | – | – | – | 2027-01-01 |
| `DellSecuredComponentVerification` | pass | – | – | – | 2027-01-01 |
| `DellServerConfigurationProfile` | pass | – | – | – | 2027-01-01 |
| `DellSmartFabricManager` | pass | pass | pass | – | 2027-01-01 |
| `DellSmartFabricServices` | pass | – | – | – | 2027-01-01 |
| `DellSmartFabricStorageSoftware` | pass | – | – | – | 2027-01-01 |
| `DellSoundbarSB725` | pass | – | – | – | 2027-01-01 |
| `DellSpeakerphoneSP325` | pass | – | – | – | 2027-01-01 |
| `DellStorageDirect` | pass | – | – | – | 2027-01-01 |
| `DellStorageResourceManager` | pass | – | – | – | 2027-01-01 |
| `DellStormControl` | pass | – | – | – | 2027-01-01 |
| `DellSupportAssistBusiness` | pass | – | – | – | 2027-01-01 |
| `DellSupportAssistOSRecovery` | pass | – | – | – | 2027-01-01 |
| `DellSystemErase` | pass | – | – | – | 2027-01-01 |
| `DellTPMModule` | pass | – | – | – | 2027-01-01 |
| `DellTechDirect` | pass | – | – | – | 2027-01-01 |
| `DellTelecomAutomationSuite` | pass | – | – | – | 2027-01-01 |
| `DellThinClient` | pass | pass | pass | – | 2027-01-01 |
| `DellThunderboltDock` | pass | pass | pass | – | 2027-01-01 |
| `DellTransceiver100GSR12` | pass | – | – | – | 2027-01-01 |
| `DellTransceiver10GBaseT` | pass | – | – | – | 2027-01-01 |
| `DellTrustedUpdateExperience` | pass | – | – | – | 2027-01-01 |
| `DellUSBCAdapter280W` | pass | – | – | – | 2027-01-01 |
| `DellUltraSharp326K` | pass | pass | pass | – | 2027-01-01 |
| `DellUltraSharp32QDOLED` | pass | – | – | – | 2027-01-01 |
| `DellUltraSharp34` | pass | pass | pass | – | 2027-01-01 |
| `DellUltraSharp49` | pass | pass | pass | – | 2027-01-01 |
| `DellUltraSharp52` | pass | pass | pass | – | 2027-01-01 |
| `DellUnispherePowerMax` | pass | – | – | – | 2027-01-01 |
| `DellUniversalDockD6000S` | pass | – | – | – | 2027-01-01 |
| `DellUplinkFailureDetection` | pass | – | – | – | 2027-01-01 |
| `DellVirtualEdgePlatform1400` | pass | – | – | – | 2027-01-01 |
| `DellVirtualStorageIntegrator` | pass | – | – | – | 2027-01-01 |
| `DellVxRail` | pass | pass | pass | – | 2027-01-01 |
| `DellWebcamWB526` | pass | – | – | – | 2027-01-01 |
| `DellWyseManagementSuite` | pass | – | – | – | 2027-01-01 |
| `DellXCCoreXC770` | pass | – | – | – | 2027-01-01 |
| `DellXPS14` | pass | pass | pass | – | 2027-01-01 |
| `DellXPS16CreatorEdition` | pass | – | – | – | 2027-01-01 |
| `GPU` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaA100` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaBlueField3` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaConnectX8` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaDLSS` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaDRIVEHyperion` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaGSync` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaGeForceNOW` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaGeForceRTX5090` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaGraceCPU` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaIGX` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaJetsonAGXThor` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaJetsonOrinNanoSuper` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaKyber800VDC` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaMIG` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaNIM` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaOmniverse` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaQuantumXPhotonics` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaReflex` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaRunAI` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaTriton` | pass | pass | pass | – | 2027-01-01 |
| `NvidiaVeraRubinNVL72` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsAIFactory` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsCDU` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsClient` | pass | pass, second run | pass | – | 2027-01-01 |
| `PhysicsCompute` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsData` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsDataDomain` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsDisplay` | pass, second run | pass, second run | pass | – | 2027-01-01 |
| `PhysicsFabric` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsFleet` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsLifecycle` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsME5` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsMX7000` | pass | pass, second run | pass, second run | – | 2027-01-01 |
| `PhysicsRackPower` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsResilience` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsStorage` | pass | pass | pass | – | 2027-01-01 |
| `PhysicsXR` | pass | pass | pass | – | 2027-01-01 |
| `compose` | pass | pass | no map | – | 2027-01-01 |
