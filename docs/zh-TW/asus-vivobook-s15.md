# ASUS Vivobook S 15 移植與 Linux-only 工作流程

[简体中文](../zh-CN/asus-vivobook-s15.md) · **繁體中文** · [English](../en/asus-vivobook-s15.md)

狀態日期：2026-12-23。目標機：**ASUS Vivobook S 15 S5507QAD / X1E-78-100 / 32 GB / 2880×1620 OLED / 無觸控螢幕 / 主動散熱**。

本分支的核心最佳化是：**從系統碟建構到使用者空間編譯都不需要另一台 Apple Silicon Mac**。以下只有已在 ASUS 或其 Linux 宿主確認的結果才標為「實測」，並區分「已建置/宿主模擬」與「未移植」。

## 1. 目前狀態

<p align="center">
  <img src="../../.images/info.png" alt="ASUS Vivobook S 15 實機執行 macOS 27 的關於本機與系統資訊截圖" width="100%">
</p>

<p align="center">
  <sub>ASUS Vivobook S 15 實機執行 macOS 27：產品名稱與 Qualcomm CPU 已顯示；相容性「名稱」欄位暫時保留 MacBook Pro。</sub>
</p>

| 項目 | 證據 | 結論 |
| --- | :---: | --- |
| GPU Native 進桌面 | ASUS 實測 | 預設第 1 項可進桌面，圖形加速正常 |
| 32 GB 記憶體 | ASUS 實測 | 系統資訊顯示 32 GB |
| 2880×1620 OLED 與顯示模式 | ASUS 實測 | 物理面板 2880×1620@120；僅保留兩個模式：預設 1440×810 精確 2× HiDPI（2880×1620 backing、120 Hz）與原生 2880×1620 1×（不縮放，可能需在「系統設定 > 顯示器 > 進階…」勾選「顯示所有解析度」）；非整數 1.8× 縮放 1600×900 會造成字型/字形失真，已移除，非原生 1366×768/1280×720/2560×1440/2732×1536 及先前 1920×1080/2K/4K 模式同樣已移除；LaunchAgent 預設值為 `--ensure 1440 810` |
| 可見裝置名稱與 CPU 品牌 | ASUS 實測 | 「關於本機」大標題與系統資訊「晶片」已顯示 ASUS Vivobook S 15 / Qualcomm Snapdragon X Elite X1E-78-100；相容性機型為無瀏海的 MacBookPro17,1 |
| 內建 NVMe p19/p20 | ASUS 實測 | p19 APFS 根卷、p20 iSC；p1–p18 未移動 |
| 鍵盤與指標 | ASUS 實測 | 修正 GENI I²C 串流後，基本鍵盤與指標可用；觸控板手勢已手動驗證正常；Fn 亮度/音量鍵與鍵盤背光已手動驗證正常 |
| TimeSync / clocksyncd | ASUS 實測 | WindowServer/TimeSync 正常初始化；連網後日期、時區與狀態列時間正確。冷開機透過 PMK8350 `RTC_RW` 計數 + UEFI `RTCInfo` 偏移唯讀取得時間（缺失/非法時回退 2026-12-02 UTC 固定基準） |
| 電池健康 | ASUS 實測 | `system_profiler SPPowerDataType` 顯示 `Condition: Normal`、`Maximum Capacity: 84%`、循環 54；`powerd` 可無寫入錯誤地把 `02:battery-health` 寫入易失 CHRP NVRAM 代理。跨開機持久化仍需 `IONVRAMController` |
| Wi-Fi | ASUS 實測 | 可掃描並關聯 5 GHz 網路；首次開機偶有 `en0`/radio 競態，重新啟動後恢復。LQM 發布路徑現回報 `LinkQuality : 100` |
| 音訊 | ASUS 實測 | 單 WSA 匯流排、2× WSA884x、GPIO12 重設與 2 聲道已生效；CoreAudio 預設輸入/輸出可見（2 聲道、48 kHz），揚聲器實機有聲；WCD9385 MIC BIAS3 已驅動內建 DMIC 對，開機自測回傳非零取樣（`pk=577`，`nz=58367`） |
| 相機 | ASUS 實測 | OV02C10 → CSIPHY4 → CSID0 → IFE0 實機取流正常；感測器 HFLIP/VFLIP 將畫面校正 180°，本機預覽正向；X1E Camera CMIO 擴充功能已核准（`[activated enabled]`），`system_profiler SPCameraDataType` 列出 `X1E FaceTime HD Camera`（OV02C10），Photo Booth / AVFoundation 預覽已於 2026-12-21 手動驗證正常，直接以 `x1e-camsnap` 擷取約 4 秒 ~60 幀（~15 fps，AE 正常）；FaceTime 本身尚未單獨測試 |
| Photos / 桌布設定 | ASUS 實測 | Photos Color XR GPU bundle 已從合併後的 NativeMetal/Mesa 原始碼帶重新產生的 Photos XR 修補重建（cdhash `06095ac6cbd0e662831dfd2cf20f1cae5351aeab`），並安裝到 p19 `/Library/GPUBundles/NativeAdrenoMetalV2.bundle`；trustcache 已更新，保留舊模組並僅加入新 CDHash；WindowServer 已在 `26B8125` 載入新 bundle 且 GPU 重設為 0，使用者已於 2026-12-23 確認已登入工作階段中的 Photos 圖庫介面與縮圖正常 |
| USB-C×2 / USB-A×2 / TF | 已建置 | ASUS DWC3 拓撲已實作；完整周邊回歸未完成。上游 USB4/Thunderbolt 4 第二階段（隧道 NVMe、ThunderboltIP、EDID DP 交接）已合併並適配到 ASUS 兩個 USB-C 埠（SoC Port 0/1，`kBoardPortMask=0x3`）；`X1E_USB4=1` 可在 legacy 27.2 建置，驅動預設惰性載入（`com.x1e.driver.Usb4`，mask 0）。可選 `macos-usb4` 選單項（`x1e-usb4=3`）及真實 USB4 儲存/DP/Thunderbolt 硬體尚未實機驗證 |
| ASUS 風扇/EC | 未移植 | 已停用 Yoga EC，未讀取 ASUS 風扇 |
| 隱私管理、定位、螢幕錄製權限 | ASUS 實測 | 移除對 `/usr/libexec/dasd` 的錯誤禁用後，隱私與安全性頁面可直接開啟，定位/螢幕錄製等權限可管理。2026-12-23 locationd 日誌顯示系統級定位服務被關閉；備份 `/tmp/locationd-backup-093123` 後，向 `/var/db/locationd/Library/Preferences/ByHost/com.apple.locationd.<locationd-UUID>.plist` 寫入 `LocationServicesEnabled=true` 並重新啟動 locationd，天氣由 `denied` 變為 `notDetermined` 並顯示定位授權提示。2026-12-23 10:29 已部署並驗證 Apple80211 事件 15 掃描快取修正：locationd 記錄 `scanCache resultCount 25` 與 `@ClxWifi Fix ... acc 40.00`（先前為 `usableAps=0`/`nofix`）；使用者已於 2026-12-23 確認天氣 App 介面與定位權限正常 |
| WorkBuddy、天氣等 App | 部分處理 | Photos 可啟動並保持執行，使用者已於 2026-12-23 確認其圖庫介面與縮圖正常；天氣的 VFX 深度 mip 崩潰已由 TILE6_3 深度/模板 mip GPU bundle 修正，天氣可啟動並保持執行（探針 5 級 mip 全部通過）；天氣定位方面，已開啟系統級定位服務，天氣現顯示 `notDetermined` 定位授權提示；Apple80211 事件 15 掃描快取修正已建置、部署並驗證（locationd 記錄 `scanCache resultCount 25`、`usableAps 11`、`@ClxWifi Fix ... acc 40.00`）；使用者已於 2026-12-23 確認天氣 App 介面與定位權限正常；本 ASUS 鏡像未安裝 WorkBuddy |
| Apple Account / App Store 登入 | ASUS 實測 | 2026-12-22 互動式 Apple Account 登入成功（`LinkQuality : 100`，`apsd` 收到 APNs 推送，`akd`/`accountsd` 儲存帳號），並在本機啟用了尋找我的 Mac（`findmydeviced` 儲存 FMM 帳號與 token，`CP_IsActivationLockAllowed = 1`）。`k27-deny-exec` 保留已簽章的本機橋接 `/usr/local/libexec/x1e-absentd` 提供 MobileActivation 狀態並回傳乾淨的本機 `com.apple.MobileActivation.ErrorDomain` 錯誤；這不是 SEP 繞過，App Store 登入也已驗證（可能有顯示/UI 類 bug，待排查），依賴 SEP/OIC 的 BAA/啟用鎖證明仍不完整 |
| 藍牙 | ASUS 實測 | 安裝 `x1e-bluetool` 取代 `com.apple.BlueTool` 並停用 stock `BlueTool` 後，控制器回報 `State: On` 與有效位址；`bluetoothd` 已開啟 `/dev/cu.BLTH`，BLE/Classic 掃描可發現鄰近裝置。核心韌體載入與 `/dev/cu.BLTH` 在用戶空間修正前已正常；Broadcom 多廣播 VSC `0xFD4A`/`0xFD4B`/`0xFD4D` 已轉換為標準 LE 廣播 HCI，`bluetoothd` 廣播啟動成功 |
| 睡眠/喚醒 | ASUS 實測 | 2026-12-22 已實測 s2idle：闔蓋進入 s2idle，開蓋或 30 秒計時器可喚醒回桌面；`machdep.x1e_sleep` 達到 `count=35 aborts=0 last_reason=lid(3)`（實測 `last_ms=6302`，計時喚醒 `30010 ms`）。預設參數啟用 `x1e-sleep=1` 與 `idle-psci=0`；周邊喚醒尚未涵蓋；2026-12-24 19:12 複測闔蓋 lid 睡眠/喚醒 `count=2 aborts=0 last_reason=lid(3) last_ms=7052`（Bluetooth 修正後無 30 秒 ack 逾時）；2026-12-27 26C60 根治複驗 `count=6 aborts=0`，含一次 307.460 秒真實 Idle Sleep 由鍵盤喚醒，p20 進出睡眠日誌乾淨 |
| iPhone 鏡像 | 不可用 | 需要 Apple silicon 或 T2/SEP 硬體證明；軟體 KeyStore 只提供 keybag/FileVault/SecureToken，不提供 SEP 簽章金鑰、遠端工作階段與 Apple attestation。2026-12-24 應用程式通過支援性/資格/iCloud/Wi-Fi 檢查（`OS_ELIGIBILITY_DOMAIN_IRON = 4`）後停在 `noCompatiblePhone`（「無法連接 iPhone」）；`sharingd` 的 `SDAKSGenerateLocalLTK` 失敗，`identityservicesd`/`akd` 回報 `SecKeyCreateRandomKey_ios -26275`（`CryptoTokenKit Code=-3 <sepk>`）與 `BAA failed`。開源方案要麼只實作 Watch 解鎖（HAO selector 57），要麼需要第二台越獄 iPhone bridge、Intel x86_64 主機與關閉 SIP（Mirra） |
| 開機速度 / 失敗復原 | ASUS 實測 | 2026-12-22：`cs-native4k-skip=1` 將 p20 中 `map_and_slide_2_np pid=1` 從 27.72 s 提前到 3.28 s，launchd boot-mode 距核心 `boottime` 約 2.4 s，SSH 約在 `boottime` 後 20 s 可達；`x1e-boot-wdog=300` 武裝軟體 watchdog 與 SBSA GWDT，`x1e-display-ready` 在 WindowServer 穩定後解除；hold 測試（`x1e-boot-wdog=60 x1e-boot-wdog-hold=1`）經 PSCI reset 自動回到 Ubuntu。預設 `macos` 參數 997/1000 位元組 |
| 外接顯示 | 待驗 | USB-C DP 輸出回歸仍待完成 |

> [!NOTE]
> `radio request failed: -19` 是系統第一次要求開啟無線電時 `en0` 尚未註冊的競態；驅動之後仍會到 `radio on applied` 與 stage 4，不是 Wi-Fi 硬體失敗。

**每機專屬時間參數（`x1e-rtc-offset`）**：`tools/uefi-rtc-offset.py` 從本機 UEFI 變數 `RTCInfo-882f8c2b-9646-435f-8de5-f208ff80c1bd` 讀取 `offset_gps`，再加 GPS→Unix 紀元常數 `315964800`；核心以 PMK8350 `RTC_RW` 計數加該偏移取得 UTC。範本裡的 `1785720245` 只是第一台 ASUS（`offset_gps=1469755445`）的範例值，不能跨機器沿用（另一台 ASUS 實測相差約 58 天）。`tools/deploy-esp.sh` 與 `tools/install-nvme-esp.sh` 安裝時會自動替換成本機值（可手動執行 `python3 tools/uefi-rtc-offset.py` 查看，或傳 `--rtc-offset` 覆寫）；`tools/update.py esp` 更新時保留已安裝的本機值。`x1e-wifi-aj=0` 讓 macOS `airportd` 管理網路；只有僅依賴 `join.txt` 的無頭/實驗室機器才用 `x1e-wifi-aj=2`（保留板級連線並忽略 `airportd` 的 leave 請求）。

2026-12-19 的關鍵開機修正：`timesync_local=0` 已讓 `IOTimeSyncClockManager` 完成註冊，但 `MacBookPro17,1` 的 `target-type=J293` 被 Apple `IOgPTPPlugin` 對應到不存在的 `PMU tdev7` HID 溫度感測器，導致 `IOTimeSyncgPTPManager::start` 中止。建置時清除此機型的 `TemperatureSensor` 對應後，gPTP/clocksyncd 可正常註冊並進入桌面；連網後 macOS 會校正日期、時區與狀態列時間。

2026-12-21 的 RTC、電池健康與文字主控台修正：`ArmDTPlatform::getGMTTimeOfDay()` 現在透過唯讀 PMK8350 `RTC_RW` 計數 + `x1e-rtc-offset=` 指定的 UEFI `RTCInfo` 偏移取得時間（p20 實測：APID 51，count + 1785720245 得到正確 UTC；缺失或非法時回退 2026-12-02 UTC 固定基準）。電池健康改用 `ArmDTPlatform::excludeList() = "('options')"`，讓 `IODeviceTree:/options` 唯一解析為 `IODTNVRAM` 而不再被 `IOPlatformDevice` 遮蔽；`AppleSmartBatteryPack` 在同步註冊前發佈完整 `BatteryData`（`FullyCharged`、`Temperature`/`VirtualTemperature`、`StateOfCharge`、`FullChargeCapacity`、`AppleRawCurrentCapacity`、`InstantAmperage`、`AvgTimeToEmpty`）並設定 `BankCount=0`。ASUS 實測（KC SHA-256 `9c8cab161f1f13d0a919bb7679e23f4ce284abd9c1866d9cad191df0c4fd1e26`）：`system_profiler SPPowerDataType` 顯示 `Condition: Normal`、`Maximum Capacity: 84%`（循環 54），`powerd` 可無錯誤寫入易失 CHRP NVRAM 代理中的 `battery-health`；跨開機持久化仍需要 `IONVRAMController`。另外，XNU 補丁 `0049-x1e-vc-no-paint.patch` 與 `vc-no-paint=1` 保留 p20 日誌環但跳過 framebuffer 文字繪製，避免 verbose 主控台繪製卡死；同時移除了在關中斷上下文執行的 XHCI 暫存器鉤子中的除錯 `IOLog`。

2026-12-21 的熱重啟開機修正：Ubuntu 透過一次性 `BootNext` 熱重啟進入 macOS 時，DWC_usb3 控制器 `usb-host-tf` 偶發卡在 `AppleUSBXHCI::start`。`X1EUsbXhci` 現在在移交前執行 halt + HCRST（驗證 HCRST 與 USBSTS.CNR 清零），對 `GSNPSID` 為 `0x5533` 的 DWC_usb3 核心補做 `GCTL` core soft reset，並修正輪詢中斷在 AppleUSBXHCI 反註冊/重註冊視窗提前清除 `IMAN.IP` 的競態；若 `start` 逾時，看門狗會把控制器暫存器狀態寫入 p20 日誌環。此建置（KC SHA-256 `3a4ad67f83aab487486369938eb53ee6869be8b2ab6725dd4fe28be2f22cf20b`）已在 ASUS 實測：Ubuntu 熱重啟後可進入 macOS 桌面並以 SSH 登入。

2026-12-23 上游 USB4 第二階段同步與 ASUS 適配：合併上游 `f8f8f0b`（下游 USB4 Router 發現、隧道 NVMe 區塊裝置、ThunderboltIP E2E/2032 位元組分片、EDID 驅動 DP 訓練與交接、USB 儲存占位）、`a8c95a6`（Wi-Fi 恢復保護）與 `fb2a5dc` 文件。ASUS DT 顯示兩個 USB-C 埠正好對應 X1E80100 的 USB4 Port 0/1（PS8830 `0xB8C000`/`0xB9C000`、QMP `0xFD5000`/`0xFDA000`、DP0/DP1）；Port 2（`usb@a000000`、Router `0x15500000`）在 ASUS 上停用。ASUS 的 `QcUsb4Filter8380.sys` 通過上游韌體擷取檢查（40816 位元組，SHA-256 `cd4f5929...`）。適配新增 `X1EUsb4Board.h`（`kBoardPortMask=0x3` 與板級裝置名），把遮罩檢查限制到板級埠，允許 ASUS legacy 27.2 選擇性建置，並在選單新增 `macos-usb4` 項目（`x1e-usb4=3`，955/1000 位元組；預設仍為 `macos`）。`X1E_USB4=1` 建置成功（108 個 fileset 成員 / 13 個 native kext，`verify_fileset_layout PASS`）；預設與 ASUS 巨集下的宿主測試皆通過。已部署 KC SHA-256 `d37d86bccd19e0e81b762071b1e0997daa992bd2ed91f507829df645513293f5`、ADT `f70b0113c12cc1ce7acaad94518de05af2750054ff2b2faa477a4a5a35b1749f`、addon `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`；備份 `build/esp-backup/full-ESP-20261223-105841`、`gpt-20261223-105841.bin`、`UniXNU-20261223-105841`。預設開機驗證：`com.x1e.driver.Usb4` 已載入，`X1EUsb4RawMask=0`/`AllowedMask=0`，`debug.x1e_usb4_status boot_mask=0x0`，GPU 重置 0，顯示/SSH/Wi-Fi 正常；`macos-usb4` 與真實 USB4 NVMe/DP/Thunderbolt 硬體仍需裝置驗證。NPU 方面，上游 NPU 提交在 `c0d3d98` 已全部包含且之後無新提交；ASUS CDSP 硬體/韌體一致（`qccdsp8380.mbn`/`cdsp_dtbs.elf` 及 Windows `CDSP/` dsp 檔案），韌體路徑已適配到板級目錄，但執行環境仍限定 27.3/26C60，目前 27.2 未啟用。

2026-12-21 的上游同步：將 `sqlsec/Snapdragon-Hackintosh` 的 `c0d3d98`（新增 35 個提交）合併到本機 `dev`；據此建置的 KC SHA-256 為 `a266af62e630f558046d726c4768f0f3dff123a12ed693c97d45c829885ae1b0`，已在 ASUS 實機開機驗證。本次同步帶來可選的 3 埠 USB4/Thunderbolt 4 驅動（`X1E_USB4=1`，開機參數 `x1e-usb4=7`）、圓角工具，以及上游 Metal AIR 編譯器 pool/pack cache/A740 blit 變更；USB4 尚未在 ASUS 實機驗證。新的上游使用者空間 Metal 前端功能隨後已從合併後的 NativeMetal/Mesa 原始碼重建到 ASUS Linux GPU bundle，並在 ASUS 上由 WindowServer 載入（見下方 2026-12-23 Metal bundle 紀錄）。

2026-12-22 s2idle 睡眠/喚醒：`0050-x1e-root-powerchangedone-override.patch` 對 `IOPMrootDomain` 強制設定 `fPCDFunctionOverride=true`，因為 `OSMemberFunctionCast` 虛擬函式 override 探測在 clang arm64e/ptrauth 下會摺疊成相等；此前它導致 `powerChangeDone()` 與 `sleepKernel()` 從未被呼叫。`0051-x1e-s2idle-wake-and-parking-fixes.patch` 修正 12 CPU 越界迴圈（`cpu_datap()` 斷言）、為停靠執行緒增加遷移重試與原始 SPI IPI/SEV、在輪詢迴圈期間遮罩並清除全部 GIC SPI 且喚醒後恢復，並在進入睡眠與喚醒時刷新 p20 日誌環。預設開機參數新增 `idle-psci=0`（讓 secondary CPU 以 WFI 閒置並可被 IPI 喚醒）與 `x1e-sleep=1`（999/1000 位元組；CPU 安全回退項維持不啟用睡眠）。ASUS 2026-12-22 實測：`machdep.x1e_sleep` 達到 `count=35 aborts=0 last_reason=lid(3) last_ms=6302 total_ms=978373 last_irq=1023`；`pmset` 與核心日誌顯示多次 30 秒計時器喚醒（`30010 ms`）與開蓋喚醒（`6302 ms`），喚醒後 `en0` 維持連線。最終清理建置（KC SHA-256 `702c94489434fbfed03faa8a07bf07847fac0691cee904475d2a741a3cfa8e6f`）預設啟用 `x1e-sleep=1` 開機，並完成一次 9.403 s 的 s2idle 循環（`count=1 aborts=0 last_reason=keyboard(4)`）。目前喚醒來源為輪詢的闔蓋開關、電源鍵、內建鍵盤/觸控板以及選用的計時器（`debug.x1e_sleep_max`）；s2idle 期間 SPI 被遮罩，因此外接 USB/DP 喚醒及外接顯示回歸仍待完成。開蓋後立即要求解鎖屬於本機 Lock Screen 設定；Wi-Fi 選單/`networksetup` 可能在 `en0` 位址正常時仍回報未關聯 SSID（Apple80211 關聯狀態上報限制）。

2026-12-22 開機速度與失敗復原修正：`0053-x1e-cs-native4k-threads-and-skip.patch`、`0054-x1e-cs-native4k-skip-published-only.patch`（來自 UniXNU-piano k27 0067/0070）新增 `cs-native4k-skip=1`，並且只標記由該跳過路徑發布的簽章。p20 實測：`map_and_slide_2_np pid=1 files=83 mappings=104 enter` 從 `t=27.72 s` 提前到 `t=3.28 s`；launchd boot-mode 為 05:04:13.438，核心 `boottime` 為 21:04:11（約 2.4 s），SSH 約在 `boottime` 後 20 s 可達；p20 報告 `code-signature pre-hash skipped (cs-native4k-skip=1): 452 files, 7131 MiB not hashed (110194 4 KiB pages accepted without a hash so far)`。代價：這些檔案的 4 KiB 頁內容不再與 16 KiB 頁簽章雜湊比對；code directory、cdhash 與 trust-cache 檢查仍會執行，移除 `cs-native4k-skip=1` 或改用 `cs-native4k-threads=6` 可恢復完整驗證。為容納在 997/1000 位元組預設 `macos` 參數，移除了預設值已為 1 的 `x1e-wifi`、`x1e-wifi-irq`、`x1e-bt-irq`。`0052-x1e-boot-hardware-watchdog.patch` 讓 `x1e-boot-wdog=<secs>` 在 `EARLY_BOOT` 同時武裝原有 PSCI 計時器與 ARM SBSA GWDT（refresh `0x1C840000` / control `0x1C850000`，45 s offset），並每 5 秒由核心心跳續期；macOS 側將 `tools/stage1-kc/native-display/x1e-display-ready.sh` 與 `org.x1e.display-ready.plist` 安裝到 `/usr/local/libexec` 與 `/Library/LaunchDaemons`，daemon 最多等待 30 秒讓 `debug.x1e_boot_wdog` 就緒，要求 WindowServer/DPU flip 連續 5 次、每次間隔 5 秒穩定，再寫 `debug.x1e_boot_wdog=0` 同時解除軟體與硬體 watchdog。正常開機實測日誌：`GWDT armed (offset=45 s, ...)`，隨後 `GWDT disarmed` 與 `disarmed cleanly (was 300 s)`；失敗測試使用 `x1e-boot-wdog=60 x1e-boot-wdog-hold=1`，日誌記錄 `[x1e-boot-wdog] TIMEOUT (60 s) without disarm -> flushing klog & PSCI SYSTEM_RESET`，隨後自動回到 Ubuntu（`BootCurrent: 0002`、`BootOrder: 0002,0001`、無 `BootNext`）。最終乾淨 KC SHA-256：`7e943c7a3c46c1bd18403ea5812cbea25039d8c0c26a6b46ab619c316aee753b`。此機制涵蓋 XNU `EARLY_BOOT` 之後的卡死（包括 dyld、launchd、WindowServer）；`EARLY_BOOT` 之前或韌體/DarwinBoot 階段的卡死仍依賴韌體/硬體看門狗復位或回退開機項目。

2026-12-22 PerfPowerServices 與快速開機音訊自動拉起修正：ASUS 的 Data 卷缺少 `/Library/Preferences/com.apple.powerlogd.plist` 中的 `SMCMonitorCadence=0`，導致 `PerfPowerServices` 卡在 `PLSMCMetricsAgent getAllKeys -> SMCGetKeyFromIndex` 自旋（實測 99.6% CPU，30 秒觀測時累計 CPU 時間約 12:43）。寫入 `SMCMonitorCadence=0` 並重新啟動該 job 後，30 秒平均 CPU 降至 0.067%；`tools/macos/x1e-powerlog.sh enable` 現在會對執行中的 job 執行 kickstart，`x1e-powerlog.sh guard 8 4` 實測平均 CPU 為 0.00%。快速開機時 LaunchDaemon 可能在 `X1EGopDisplay` 註冊 `debug.x1e_adsp_pas` 之前執行，導致 `x1e-audio-auto.sh` 回報 `unknown oid`；現在最多等待 30 秒，下一次開機已自動把音訊拉到 `st=70 hal=1`（exit 0）。實測備註：尚無主控台使用者登入時，`audiomxd` 可能以高 CPU 重試 `BTAudioRoutingRequest`（`No user logged in`）；自動登入/主控台工作階段註冊後，它與 `audioaccessoryd` 同步，並在 10 秒觀測視窗內降到 0% CPU，`configd` 與 `PerfPowerServices` 同期也為 0%。

2026-12-22 Apple Account 與尋找我的 Mac：ASUS macOS 27.2 上互動式 Apple Account 登入成功（實測 `LinkQuality : 100`、`apsd` 收到 APNs 推送、`akd`/`accountsd` 儲存帳號）。`k27-deny-exec=/usr/libexec/mobileactivationd,...` 將 `mobileactivationd` 對應到已簽章的本機橋接 `/usr/local/libexec/x1e-absentd`（`launchctl print system/com.apple.mobileactivationd` 顯示 `state = running`、`runs = 1`、`last exit code = (never exited)`）；橋接對 `issueClientCertificateWithReferenceKey:options:completion:`、`issueDCRT`/`issueUCRT` 與證明請求回傳乾淨的本機 `com.apple.MobileActivation.ErrorDomain` `-1` 錯誤，避免 NSXPC 丟棄回覆。這只是本機 MobileActivation 狀態橋接，不是 SEP/啟用繞過；由於缺少 SEP/BAA，進階啟用鎖/遺失模式抹除證明仍可能不完整，尋找我的 Mac 不應作為唯一防盜手段。尋找我的 Mac 於 22:52:16 啟用：`findmydeviced` 記錄 `Enabling Find My Mac`，儲存 FMM 帳號與 token，並回報 `FMMCanBeEnabled returning TRUE` / `CP_IsActivationLockAllowed = 1`；之後沒有停用或移除帳號記錄。先前本機 `ODRecordVerifyPassword` 失敗屬於本機 Mac 帳號認證檢查，未阻止啟用尋找我的 Mac，也不是 Apple 伺服器認證造成。App Store 登入也已驗證；是否有顯示/UI 類 bug 仍待排查。`tools/macos/x1e-apple-account-check.command` 用於收集使用者側驗證所需狀態與日誌。

2026-12-23 開機畫面清理：`patches/efi/darwinboot-quiet-handoff.patch` 避免 DarwinBoot 正常路徑的 `Print`/`DEBUG` 文字出現在 UEFI 主控台（開機參數 `x1e-dboot-log=1` 可恢復），並從 `Entry.S` 移除交接綠色條；XNU `0055-x1e-quiet-early-boot-screen.patch` 預設關閉早期 framebuffer 進度條（`x1e-early-fb-progress=1` 可開啟 C 側進度條）並保留早期崩潰畫面；`X1EGopDisplay` 將開機 framebuffer 清除畫面從深藍色改為黑色。ASUS 實測（DarwinBoot SHA-256 `d731b329b0180032454b8a1efe0197671f101c28872000e3ba9354e526f06658`，KC SHA-256 `ee1e66261a7263596fdd951e1898f374a9b833ff23b1b47e231611a95dc92f0d`）：開機順序為 UniXNU 選單 → 黑畫面 → Apple 開機畫面，不再出現交接文字、彩色色帶、藍畫面或綠色條。這是畫面清理，不是開機加速（從重開到 SSH 實測約 22–26 秒，含 UniXNU 8 秒選單逾時）。保留 macOS 登入時自動恢復應用程式視窗時，登入過程中仍可能短暫閃出一個被恢復的應用程式視窗；關閉登入自動恢復可消除該閃現，本次依要求未修改。

2026-12-23 ASUS 內建 DMIC 擷取修正：先前 VA macro 只擷取到純零，因為 WCD9385 MIC BIAS3 供電與 SoundWire CSR 介面從未啟用。`X1EAudioEngine.h` 現在會投票 `bobb1`（`vreg_bob1`）3.6 V HPM 電源，設定 LPI TX/RX SoundWire 腳位（gpio0-5），透過 `lpasscc` TX CGCR 重設（`0x06EA0000 + 0xC010`）拉起 TX macro `0x06AE0000` 與 `swr2` `0x06D30000`，在 TLMM GPIO191 上給 WCD938x 重設脈衝，執行 WCD938x `io_init` 與 1.8 V MIC BIAS3 啟用序列，並補上缺少的擷取 MFC（`0x6031`）模組/設定以及 VA-SWR 除頻/重設與 DMIC 時鐘/PGA 順序。ASUS 2026-12-23 實測（KC SHA-256 `b38aaee9b7ecc67fd1478f1015074dc1eb3b37123cecf481461aa628e4bc171f`，ADT `552e18f857844fba8c8fd5ee26ae347bfb6b0c748978757ad277ee6730652463`）：`wcd(dev=1,id=0x1170223,err=0,bias=1,swr=0x4)`、`gs=0x3ff`、`rail=0xf`，開機自測 `mic(ok=1,rd=65/61,pk=577,mn=71,nz=58367)`，即時 `debug.x1e_audio_ctrl=2` 探測 `mic(ok=1,rd=128/120,pk=345,mn=51,nz=56372)`，`periodErr=0`，GPR 讀取逾時為 0。

2026-12-23 上游 Metal 前端 bundle：已刷新並重建 NativeMetal `f884d7e` + 目前 `NativeMetal-x1e-v59.patch`（補齊末尾缺少的 hunk 上下文）+ `NativeMetal-x1e-compat.patch`，以及 Mesa `85fda3b` + 目前 `mesa-85fda3b-x1e-ir3.patch`。`build-bundle-linux.py` 現在於 Linux 重新產生 AIR/PM4/frontend 原始碼，編譯 AIR 編譯池、pack cache、動態 threadgroup 特化與 A740 blit 改動並連結 bundle；Photos XR 修補已針對新產生的前端重新產生（SHA-256 `77510bcda14448f3c557326f7edcacb9fe80399c02d910f88646f695d4d2c08d`）。已安裝 Photos XR bundle cdhash `06095ac6cbd0e662831dfd2cf20f1cae5351aeab`（二進位 SHA-256 `cecf488d1f0ffa00981ffd1b61a5d85f2c45c3e13476baf824d53e96582cc294`），trustcache SHA-256 `e670211cdafbc593be9abc9e0311c65620868ace4e8a432916eb85e6455135ac`（保留舊模組並新增 CDHash）；非 XR 建置 cdhash `0f80311dafd44e07ffb8bdfaaf24b3ecde73fd9c`。ASUS `26B8125` 開機驗證：WindowServer 已載入新 bundle，日誌出現 `CA_FORCE_TRIPLE_BUFFERED_LATENCY set`、`nmv2-cache-init mode=dir`、`nmv2-air-cache ... cold=30`、`nmv2-pass-emit submits=1536`，且 `X1EGpuResets=0`、`X1EGpuRecoveryFailures=0`、`X1EGpuPoisoned=No`、`X1EPresentLatch timeouts=0`、`X1EDpuUnderrunCount=0`；登入視窗階段開機檢查的 GPU 重設為 0；主控台登入並啟動 Photos/Safari/Codex 後，WindowServer 繼續正常繪製，觀察到 1 次已自癒的 GPU 搶占逾時（`X1EGpuResets=1`、`X1EGpuRecoveryFailures=0`、`X1EGpuPoisoned=No`、`X1EGpuPreempt dead=1 tmo=1`、`X1EPresentLatch timeouts=0`、`X1EDpuUnderrunCount=0`），其後數分鐘無崩潰、無新增重設；已登入工作階段中的 Photos 圖庫介面與縮圖已由使用者於 2026-12-23 確認正常；ASUS Metal 跑分尚未寫入 benchmarks.md。

2026-12-23 天氣深度/模板 mip 修正：Weather 建立 16x16 四級 mip 的 `Depth32Float_Stencil8` TILE6_3 紋理時崩潰（`newTextureWithDescriptor:` 回傳 nil 並報 `tiled63_depth_mips_unsupported`，隨後 VFX `TexturePool.swift:62` fatal error）。`NativeMetal-x1e-weather-depth-mips.patch` 新增 TILE6_3 深度/模板 mip 佈局、D32F/S8 分平面視圖與逐 mip 深度附件定位，並放寬 Rust 視圖校驗以接受子級 D32F/X32_Stencil8 分平面視圖；`build-bundle-linux.py` 現在透過 Linux Rust 工具鏈從原始碼重建 `native-metal-v2-ffi`。重新產生的 Photos XR 修補固定前端 SHA-256 `77510bcda14448f3c557326f7edcacb9fe80399c02d910f88646f695d4d2c08d`。已部署 bundle cdhash `06095ac6cbd0e662831dfd2cf20f1cae5351aeab`（二進位 SHA-256 `cecf488d1f0ffa00981ffd1b61a5d85f2c45c3e13476baf824d53e96582cc294`），trustcache SHA-256 `e670211cdafbc593be9abc9e0311c65620868ace4e8a432916eb85e6455135ac`。首個探針（bundle cdhash `c7b3bca9050c42db7a17a31298d85eb41f9b6fec`）已驗證 16x16 D32S8 mip 紋理建立、D32F/X32_Stencil8 分平面視圖及合併深度+模板 mip0 渲染通道，但 mip1 子視圖仍被 Rust 校驗拒絕。帶 Rust 修正的建置與 `06095ac` bundle 已於 02:47 部署；之後重開機主機失聯，最終探針及 Weather 啟動驗證仍待完成。 下一次開機並登入主控台後（2026-12-23 09:07），對 bundle cdhash `06095ac` 的最終探針通過全部 5 級 mip（16x16、8x8、4x4、2x2、1x1；所有命令緩衝 `rc=0`），Weather 啟動並持續執行超過 2 分鐘，未產生新的 DiagnosticReports 崩潰報告。Weather 仍會記錄非致命的 `MTLBinaryArchive is unsupported`（-5）/ renderbox precondition 故障，與上游 main 相同。

## 2. 與上游 Yoga 的硬體差異

| 子系統 | ASUS S5507QAD | 上游 Yoga Slim 7x |
| --- | --- | --- |
| 面板 | 2880×1620，340×190 mm，無瀏海/觸控；僅提供預設 1440×810 精確 2× HiDPI 與原生 2880×1620 1×（原生模式可能需勾選「顯示所有解析度」） | 2944×1840，90 Hz，有觸控與瀏海 |
| 鍵盤 | GENI `0x00B94000`、位址 `0x3A`、0B05:4543、report `0x36/0x37` | GENI `0x00B80000`、048D:8987、`0x32/0x33` |
| 觸控板 | GENI `0x00B80000`、位址 `0x15`、093A:3016、desc `0x01` | 同位址匯流排、`0x2C`、desc `0x20` |
| 觸控螢幕 | 此 SKU 沒有，ADT 不產生節點 | Goodix 27C6:0123 |
| USB | MP `0x0A400000`（右 A×2）、C0 `0x0A600000`、C1 `0x0A800000`、TF `0x0A200000` | 上游三控制器表 |
| 音訊 | 單 WSA `0x06B10000`；WSA884x dev2=左、dev1=右；共用低有效重設 GPIO12；mask `0x3` | 雙 WSA、4 聲道 |
| 相機 | OV02C10 經 CCI1/i2c1 `0x36` → CSIPHY4 → 完整 CSID0 → IFE0；無 GPIO99/GPIO110 | CSID-lite0 → IFE-lite0，有快門/LED |
| 韌體路徑 | `qcom/x1e80100/ASUSTeK/vivobook-s15/` | `LENOVO/83ED/` |
| 散熱 | 有主動風扇，但 ASUS EC 協定未移植 | Yoga EC 讀取已驗證 |

ASUS 資料位於 `tools/stage1-kernel/build_x1e_adt.py` 的 `MACHINES["asus-vivobook-s15"]`；編譯巨集位於 `tools/stage1-kc/X1EMachineDefs.h`；以 `X1E_MACHINE=asus-vivobook-s15` 選擇。

## Linux-only 系統碟建構

上游需要 Mac 的真正原因是「以 Apple 安裝器產生 iSC/Preboot/Data」。本分支把此步拆成可審計的 Linux 操作；以下方法已用 27.2 元件於 ASUS 實測開機到使用者空間。

### 輸入與邊界

需要：

- 自備且已校驗的 UniversalMac IPSW；
- DVM `scripts/product.py inputs` 產物；
- `apfsprogs`、`linux-apfs-rw`、QEMU 與可執行 `linux-apfs-rw` 的 Linux 核心；
- 只在未掛載映像或專用 APFS/iSC 分割區操作。

不要同時在宿主 `linux-apfs-rw` 掛多個磁碟區寫入；ASUS 建置採 QEMU 內 `linux-apfs-rw`，一次只掛一個磁碟區。

### 1. 元件與 trustcache

```bash
cd "$WORKSPACE/xnulinux-dvm"
python3 scripts/product.py inputs

cd "$WORKSPACE/Snapdragon-Hackintosh"
tools/build-trustcache.py --ipsw "$WORKSPACE/deps/ipsw/<your>.ipsw"
```

`artifacts/27.2/` 需有 `os.raw`、解密 SystemOS/AppOS DMG 與 root hash。trustcache 必須與最終系統碟版本一致。

### 2. 主 APFS 容器

以 OS 原始容器擴充到 55 GiB，加入同組 Data 與 Preboot、VM、Update：

```bash
cd "$WORKSPACE"
cp --sparse=always xnulinux-dvm/artifacts/27.2/os.raw deps/work/main.apfs
truncate -s 55G deps/work/main.apfs
python3 xnulinux-dvm/scripts/apfs-add-volumes.py add deps/work/main.apfs \
  --grow-to $((55 * 1024 * 1024 * 1024)) --group-with 0 \
  Data:D Preboot:B VM:V Update:E
```

把 `System/Library/Templates/Data/` 複製到 Data，保留數值擁有者 `0:0`/`0:80` 與權限。其餘由 QEMU APFS 工具離線加入。

### 3. 實際可開機的 cryptex 佈局

只把 SystemOS 放在 `Preboot/<BOOT_UUID>/cryptex1/current/os.dmg` 在 ASUS 失敗：

```text
shared cache not found: root = system volume, path = System/Library/dyld/
ignition boot failed: 19
```

ASUS 可開機佈局：

1. 將解密 `Cryptex1,SystemOS` 合併進 `System`，讓 `/System/Library/dyld/` 在 ignition 前存在。
2. 建立 `Preboot/Cryptexes/OS -> /`。
3. 把 `Cryptex1,AppOS` 放到 `Preboot/Cryptexes/App`。
4. 建立 `Preboot/com.apple.security.cryptexd/Cryptexes`。
5. 將舊 `Preboot/<BOOT_UUID>/cryptex1` 改名為 `cryptex1.disabled`。

最後用 `apfsck` 檢查。此為 ASUS 實測；換 macOS 版本後必須重新核對 ignition。

### 4. iSC 容器

```bash
cd "$WORKSPACE/deps/work"
truncate -s 1536M isc.apfs
unshare -r "$WORKSPACE/xnulinux-dvm/sources/apfsprogs/mkapfs/mkapfs" \
  -L xART isc.apfs 393216
python3 "$WORKSPACE/Snapdragon-Hackintosh/tools/apfs-set-role.py" isc.apfs xART 0x100
python3 "$WORKSPACE/xnulinux-dvm/scripts/apfs-add-volumes.py" add isc.apfs \
  iSCPreboot:B Hardware:H
"$WORKSPACE/xnulinux-dvm/sources/apfsprogs/apfsck/apfsck" isc.apfs
```

iSC GPT 分割區用 2 GiB：前 1536 MiB 放容器，剩餘空間包含尾部 1 MiB 核心日誌環。`apfsck` 必須回傳 0。

### 5. GPT 與寫入

目前 ASUS 磁碟保留 p1–p18，只使用新增空間：

- p19：Apple APFS，253 GiB；
- p20：Apple Silicon boot/iSC，2 GiB。

核對 `sgdisk -p`、備份與 `lsblk` 後再寫入：

```bash
sudo dd if="$IMAGE" of="$TARGET_PARTITION" bs=16M \
  iflag=fullblock oflag=direct conv=fsync status=progress
```

再執行 `sudo tools/detect-disk-layout.py /dev/nvme0n1 --write`，使白名單、日誌環 LBA 與 UUID 匹配。

### 6. 離線修改與 QEMU 閉環

QEMU APFS 工具把目標分割區視為未掛載區塊裝置，不依賴宿主 APFS：

- `tools/qemu-apfs-inspect.sh`：唯讀列出/擷取；
- `tools/qemu-apfs-install-files.py`：保留 mode/uid/gid 複製檔案；
- `tools/qemu-apfs-gpu-install.sh`：安裝 GPU bundle；
- `tools/qemu-apfs-seed-user.py`：建立自動登入使用者，`--password` 必須明示提供；
- `tools/qemu-apfs-seed-perfpower.sh`：寫入 `/Library/Preferences/com.apple.powerlogd.plist` 的 `SMCMonitorCadence=0`，關閉沒有真實 SMC 的機器上會空轉的 PowerLog SMC 輪詢；
- `tools/apfs-repair-cloneinfo.py --repair`：修復離線寫後的 `cloneinfo_xid`。

**硬規則：** 每次經 QEMU/linux-apfs-rw 寫 p19 後，在開機 macOS 前執行：

```bash
sudo tools/apfs-repair-cloneinfo.py /dev/nvme0n1p19 --repair
```

第一次離線安裝 GPU bundle 後，此問題曾使系統停在 `/sbin/launchd` 前；修復 Data 卷 superblock 的 `cloneinfo_xid` 後恢復。

### 7. QEMU 能證明與不能證明什麼

QEMU + AAVMF 唯讀接上真實 ESP 可驗證：

- `UniXNU.efi` 載入選單 TOML；
- `DarwinBoot.efi` 驗證參數並載入 KC/ADT/trustcache/addon；
- `ExitBootServices` 與 hand-off 到核心。

QEMU `virt` 沒有 ASUS GIC/DWC3/SMMU/顯示硬體，不能取代真機 APFS、使用者空間、GPU、Wi-Fi、音訊與相機驗證。

## 為什麼 Linux 編譯鏈足夠

### DVM 與 XNU/KC

```bash
export DVM_DIR="$WORKSPACE/xnulinux-dvm"
export X1E_FW_ROOT="$WORKSPACE/deps/firmware"
export X1E_CAMERA_LINUX="$WORKSPACE/linux-v7.3.8"
export X1E_MACHINE=asus-vivobook-s15

tools/fetch-refs.sh
tools/build-unixnu-efi.sh
tools/stage1-kernel/prepare-tree.sh
tools/stage5-wifi/prepare-ath12k.sh
tools/stage1-kc/build-kc-x1e.sh
```

ASUS 的 aarch64 Ubuntu 主機使用 DVM 原生 `toolchains/linux-aarch64`；EDK2 `GenFw` 亦按本機 aarch64 架構重建。

### GPU 外掛

- `tools/build-xnucpu-metal-linux.py`：以 LLVM 21 與 cctools 建 `XnuCpuMetal.bundle` arm64/arm64e slice，並為 arm64e Objective-C metadata 建連結樁。
- `tools/stage4-native-metal/build-bundle-linux.py`：從合併後的 NativeMetal 原始碼樹重新產生 AIR/PM4/frontend 原始碼，透過 `deps/native-metal/tooling` 的 cargo + `llvm-objcopy` PAC 重新命名重建 arm64e `native-metal-v2-ffi` Rust 靜態庫，用 Linux clang 編譯 C/C++/ObjC++ 單元並透過 `link-bundle-linux.py` 連結 `NativeAdrenoMetalV2`。`--photos-xr` 時套用針對新前端（SHA-256 `77510bcda14448f3c557326f7edcacb9fe80399c02d910f88646f695d4d2c08d`）重新產生、適配 ASUS `&BGA/&RhA` 表面路徑的 Photos Color XR 修補，並在 `26B8125`/`26C60` 對系統照片與 WindowServer 啟用 XR 表面。
- `tools/stage4-native-metal/link-bundle-linux.py`：以 cctools、Mesa 靜態庫與精確符號樁連結 `NativeAdrenoMetalV2.bundle`，再更新 ad-hoc CodeDirectory。
- `tools/add-gpu-bundle-trustcache.py`：把所有 Mach-O slice CDHash 加入 KC trustcache 本機模組。

### 音訊、Wi-Fi 與相機

- **上游同步基準**：`sqlsec/Snapdragon-Hackintosh` 的 `c0d3d98`（35 個新提交已合併到本機 `dev`；ASUS 開機驗證 KC SHA-256 `a266af62e630f558046d726c4768f0f3dff123a12ed693c97d45c829885ae1b0`）。本 fork 沿用其 HID 鎖序修復、Metal 前端提交/回呼修復、Adreno CP 修復、電池/SMC 腳本、可選的 3 埠 USB4/Thunderbolt 4 驅動（`X1E_USB4=1`、開機參數 `x1e-usb4=7`）、圓角工具以及 Metal AIR 編譯器 pool/pack cache/A740 blit 變更；USB4 尚未在 ASUS 實機驗證；新的上游 Metal 前端功能已於 2026-12-23 重建進 ASUS GPU bundle 並由 WindowServer 載入（見下方 Metal bundle 項目）。音訊、顯示與相機保留上游實作，並把 ASUS 硬體差異隔離在機型巨集中，不另外維護一套分叉協定堆疊。
- **已按 ASUS 適配並納入 KC 的模組**：`X1ECamera` 使用 OV02C10、CSIPHY4、完整 CSID0→IFE0 路徑與單一 2.8 V 供電軌，並移除 Yoga 的機械快門/LED 假設；ASUS 模組相對 Yoga 旋轉 180°，驅動在感測器內同時啟用 HFLIP/VFLIP（`XWin=2/YWin=2/0x3820=0xB0`），因此預覽、CMIO 與 AVFoundation 共用正確方向且 Bayer 相位不變。宿主測試在 Yoga 與 ASUS 設定下均為 `30/30 passed`。相機是最後一個 native fileset；位址由確定性槽位配置，不再要求與歷史建置逐位址一致。預設 GPU 開機項啟用 `x1e-camera=3`，CPU 回退項不啟用相機，保留安全復原入口。
- **已移植的 Photos/桌布相容層**：上游 Photos Color XR 修補已針對合併後原始碼產生的 ASUS 前端重新產生，並在 Linux 重建為獨立 GPU bundle（Photos XR cdhash `06095ac6cbd0e662831dfd2cf20f1cae5351aeab`），安裝到 p19 `/Library/GPUBundles/NativeAdrenoMetalV2.bundle`；trustcache 已更新，保留舊模組並僅加入新 CDHash。目前 `26B8125` 與上游 `26C60` 會啟用受限 XR 路徑，其他系統版本自動維持原路徑。WindowServer 已在開機時載入該 bundle 且 GPU 重設為 0；使用者已於 2026-12-23 確認已登入工作階段中的 Photos 圖庫介面與縮圖正常。
- **暫緩引入的上游項目 / 27.3 建置狀態**：Hexagon NPU/CDSP 執行環境仍僅適用於上游 `26C60`/27.3（`X1ECdspService.cpp` 檢查 26C60 核心 banner/IOSurfaceRoot 佈局，腳本要求 build 26C60），因此未在目前 27.2 `26B8125` KC 中啟用。2026-12-23 已在 Ubuntu 以已校驗的 `27.3 26C60` vma2 kernelcache 與 trust cache 離線建置 ASUS 27.3 設定（`X1E_KC_PROFILE=26C60 X1E_USB4=1 X1E_MACOS_BUILD=custom`）：`verify_26c60.py --usb4-u1` 通過，108 個 fileset 成員 / 13 個 native kext，包含 `com.x1e.driver.CdspNpu` 與 `com.x1e.driver.Usb4`，NPU 宿主測試通過。建置產物（尚未實機啟動）：KC SHA-256 `af000668e0cbc3222775fef7bc645aaf620b0cad4426a22640458ba0bb99b773`，ADT `4d93a2c9f005ffcec9dfed0af7a5c905bfd66071824cde57fac634cdc12ff11d`，addon `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache `07dc863a7772b4d6ece412f40fc90fd337ae45de2f862316f1e588839846e0ee`（4 模組；原始 Apple 3 模組 SHA-256 `469a677af33f5b970768fa6e09a3da27a6eb81e2ab502268deefbf34c8afd971`）；`X1E_MACOS_BUILD=custom` 跳過僅適用於 Yoga 的 `kc-x1e-26C60-menubar.trustcache` 負載。合併上游 `febb885` 到 `dev`（`7416870`，後續 `2c9d023`）後以相同參數重新建置，`verify_26c60.py --usb4-u1` 再次通過（108 個 fileset 成員 / 13 個 native kext；包含 `CdspNpu`/`Usb4`；`osrelease=27.3.0`、KPI `27.3.0`、94 個 Apple UUID 一致），CDSP/proxy、`test_typec_dp`（預設與 ASUS）、電池策略、CPU 拓撲、memlat、USB poll/RX、Wi-Fi quality、free-wakeup、P0 orientation（預設與 ASUS）、USB4 off/handback/R1/R3/lab、ASM NVMe 和 `test_update.py` 宿主測試全部通過。更新後產物：KC SHA-256 `dcc04ecf5b5641bc7c0bd340392ab3a073bff52ce03edad44aa7693a269f48fa`，ADT `53da9dc2d738db754c80c3d94596f2e333887788c51901fea25a62089a200aa8`，addon `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache `07dc863a7772b4d6ece412f40fc90fd337ae45de2f862316f1e588839846e0ee`。27.3 實際啟動、27.3 系統磁碟重建、NPU 執行時期/韌體部署及 ASUS CDSP `dsp/` 檔案仍待完成；`archive/27.2-26B8125` 未改動。`kDspSearchDirs` 中相鄰字串常值已加括號以符合 Clang 21 `-Wstring-concatenation`。26C60 實驗核心設定與只適用於 Yoga 面板的 Dynamic Island/90 Hz 程式碼也暫緩。上游 `0047-dev-no-assertions` 在 ASUS 上兩次停在 launchd 階段，補丁保留在倉庫中但預設不啟用，需單獨回歸後再決定。
- `tools/stage5-wifi/build-supplicant-macos.sh`：Linux 交叉編譯 macOS arm64 `wpa_supplicant`，隨 addon 離線安裝。
- `tools/stage1-kc/native-audio/hal/build-hal-linux.sh`：在 Linux 建置 universal `arm64 + arm64e` 的 `X1EAudio.driver`，並產生含 `Info.plist`/`CodeResources` 專用槽的 ad-hoc CodeDirectory。
- `tools/stage5-camera/build-macos.sh` 與 `cmio/build.sh`：在 Linux 交叉編譯相機工具、檢視器與 CMIO。
- 目標 macOS 內建 `codesign` 只用於本機 ad-hoc 簽署與延伸功能啟用，不需要第二台 Mac。

音訊 HAL 的 Linux 交叉建置已補上 `arm64e` slice，並修正尾頁雜湊規則：XNU 與 Apple `codesign` 對最後一個不足一頁的頁面只校驗 `codeLimit` 內的實際位元組，不會先補零。真機已確認揚聲器、內建麥克風非零擷取、相機本機取流與 180° 方向校正；重建後的 Photos XR bundle 已在 `26B8125` 由 WindowServer 載入，使用者已於 2026-12-23 確認已登入工作階段中的 Photos 圖庫介面與縮圖正常。

## KC 佈局與結構校驗

macOS 不要求 `com.x1e.driver.*` 固定在某一組歷史位址。firmware、XNU fileset
載入器與 `OSKext` 都讀取每個 `LC_FILESET_ENTRY`、子 Mach-O 與 `kmod_info`
的實際位址；舊位址只能視為可開機快照指紋，不能當作原始碼 ABI。

無 Mac 建置鏈在 `tools/stage1-kc/kc_build_x1e.py` 使用確定性槽位：程式碼
`__TEXT_EXEC` 採 256 KiB 配置桶，標頭 `__TEXT` 採 16 KiB 配置桶，資料段按實際
大小配置。桶內的普通編譯變化不會推動後續 native kext；跨桶時由打包器自動重排。
不要再以 NOP、填充陣列或日誌字串長度湊歷史位址。

每次建置會自動執行 `tools/stage1-kc/verify_fileset_layout.py`，檢查 fileset
段包含/重疊、檔案映射、`kmod_info`、預連結位址、native start/stop 指標與所有
chained fixup 目標。只有通過檢查的 KC 才可寫入 ESP；Linux 上保留上一份可開機
備份僅用於回滾，不以位址逐位相同作為條件。

2026-12-19 的實際回歸兩度改變 `X1EGopDisplay` 程式體積：診斷探針使 `__TEXT`
由 `0xf3c0` 增至 `0xf3e0`，恢復完整 R1 診斷後再增至 `0xf5a0`、`__TEXT_EXEC`
增至 `0x848f0`；兩次對照中其餘 11 個 native kext 的入口位址均不變，且沒有新增
NOP、填充陣列或日誌長度調整。

## 安全邊界與備份

| 範圍 | 規則 |
| --- | --- |
| p1–p18 | Windows、Ubuntu 與原 ESP：不移動、不改寫 |
| p19 | 僅 macOS APFS；核對白名單區間 |
| p20 | 僅 iSC/日誌環；尾部 512 KiB 為核心日誌環 |
| ESP | 只新增/更新 `EFI/UniXNU/`；保留 `EFI/ubuntu`、`EFI/Microsoft` |
| UEFI | 保留既有項目；測試用一次性 `BootNext` |
| 韌體 | 永不寫入 |
| `config/machine.env` | 不入庫、不外傳 |

備份放在 Linux，不要塞滿 ESP。離線修改後先備份 Data 關鍵區塊，再修復 `cloneinfo_xid`。

## ASUS 本機 Ubuntu 工作流程

### 分工

| 階段 | 執行位置 |
| --- | --- |
| 開發與原生建置 | ASUS Ubuntu：aarch64 原生工具鏈、KC/ADT/bootloader、使用者空間元件與 QEMU 離線檢查 |
| 磁碟與部署 | ASUS Ubuntu：ESP/p19/p20 寫入、備份、回退與一次性 `BootNext` |
| 真機驗證 | ASUS macOS：桌面功能、顯示/輸入/Wi-Fi/音訊/相機以及系統日誌與崩潰報告 |
| 日誌分析 | ASUS Ubuntu：p20 日誌環與離線 APFS 檔案的檢查與修復 |

所有工作都在同一台 ASUS 的 Ubuntu 與 macOS 之間切換完成，不需要第二台 Linux 或 Mac 主機。

### 建議閉環

1. 直接在 ASUS Ubuntu 的本機 fork 工作區修改和檢查原始碼。
2. 在 ASUS Ubuntu 執行 aarch64 原生建置、相關宿主測試與 QEMU 離線載入鏈驗證。
3. 寫入前把 ESP、KC/ADT/trustcache 與關鍵區塊備份到 Ubuntu 檔案系統；只更新 `EFI/UniXNU/` 並設定一次性 `BootNext`。
4. 重開 ASUS 進入 macOS，完成桌面與硬體驗證。
5. 重開回 ASUS Ubuntu，從 p20 取得上一輪核心日誌環，再從 APFS 取得 DiagnosticReports 與系統偏好，繼續分析。
6. 每次實驗至少記錄：提交、開機項、KC/ADT/trustcache SHA-256、p20 日誌摘要、重現步驟與回退版本。

### 可重現性

儲存庫中的程式、文件、提交史與脫敏日誌摘要構成可重現的權威狀態。每台機器都在自己的 Ubuntu 中產生 `config/machine.env`；不要提交或傳播密碼、私鑰、IP、`machine.env`、韌體或 IPSW。

2026-12-24 軟體 SecureToken / AppleKeyStore 與本機認證修正：原生 `com.x1e.driver.KeyStore`（`tools/stage1-kc/native-keystore/X1EKeyStoreStandIn.cpp`，BSD-2-Clause-Patent，移植自 `yzddmr6/onepluspad-2pro-macos`）替換 `com.apple.driver.AppleVPKeyStore`，提供軟體 `AppleKeyStore`、裝置/使用者 keybag、`aks_fv_*` 與 SecureToken；KC 保留 `com.apple.driver.AppleVPCredentialManager`（`acm_fastsim=1`），ADT `/defaults` 增加 `no-effaceable-storage = 1`，`com.apple.keystore.filevault` 能力移除 root 限制以便 `coreautha` 呼叫 `aks_fv_*`。修正 selector 75 `fvVerify` 的 ACM `PasscodeValidated2`（type 10）憑證註冊：核心傳輸庫 `ACMKernContextAddCredentialWithScope` 的呼叫者遮罩 `0x02000000` 被 `Cred_VerifyCallerPermissions` 拒絕（type 10 要求 bits 40..63），改為呼叫 `AppleCredentialManager::ACMSecContextAddCredential`（`_AddCredential` 使用 bit 59 遮罩 `0x0800000000000000`），憑證 flags `0x14`（base 4 + machine-owner 0x10），屬性 `0x1f5`/`0x1f6`/`0x1f7` 為 16 位元組 user/token/zero keybag UUID。實測（ASUS 2026-12-24，KC 建置 `verify_fileset_layout PASS`，108 成員 / 14 原生 kext，部署備份 `build/esp-backup/full-ESP-20261224-125847`、`UniXNU-20261224-125847`、`gpt-20261224-125847.bin`）：開機時 `addCredentialToSet: Added kACMCredentialTypePasscodeValidated2(10)`，`coreauthd` `BootPolicy (satisfied: 1)` / `state: 2`；`sysadminctl -secureTokenStatus dengxl` 為 `Secure token is ENABLED`；使用者確認系統設定修改密碼成功、關閉尋找我的 Mac 時不再出現第二次密碼錯誤彈窗，13:00:35 日誌 `FindMyMac state set as disabled, error: (null)`，13:00:38/56/58 均 `state reported as disabled`，無 `Cred_VerifyCallerPermissions denied`/`Machine ownership is required`；之後重新開啟時 13:01:03 仍為 `BootPolicy (satisfied: 1)`，目前偏好保留 `FMMEnabled = 1`。先前直接改寫 `AppleVPCredentialManager` `transportContext` bit0 的嘗試開機時會卡在 Apple logo，已棄用。限制不變：無 SEP/BAA，`findmydeviced` UCRT/identity pre-check 仍經本機 `x1e-absentd` MobileActivation 橋接回傳 `com.apple.MobileActivation.ErrorDomain -1`，進階啟用鎖/遺失模式抹除證明不完整；舊 keychain 項目可能因 keybag provider 更換遺失，儲存的密碼可能需要重新輸入。

2026-12-24 麥克風/TCC 授權彈窗修正：先前啟動參數含 `amfi_get_out_of_my_way=1`，Apple AMFI 辨識後會將所有二進位檔標記為 platform binary，而第三方應用程式並非 Apple 簽章，`tccd` 記錄 `CS_PLATFORM_BINARY set but not AppleSigned; prompt policy is Deny` 並靜默拒絕麥克風/相機/螢幕錄製等授權（實測微信、網易雲音樂與 `iCloudNotificationAgent` 均受影響），系統設定中沒有對應授權列。修正方式：XNU `0017-x1e-macos27-syscalls-and-amfi-bypass.patch` 的自訂繞過參數改為獨立 `x1e-amfi-bypass`，所有 `config/unixnu*.toml` 改傳 `x1e-amfi-bypass=1`，不再向 Apple AMFI 暴露原生關閉參數；本專案 XNU 層的 library-validation/mmap/exec MAC 繞過維持不變。實測（ASUS 2026-12-24，KC SHA-256 `5e9032255e56891b0b505212ff1cdfa5a1e17bee3495f6e8ed7bf1708e4172b6`，ADT `5fed1a097a989e2db959b999dc08666d0d288df35bddf8863d9076eefc45664a`，備份 `build/esp-backup/full-ESP-20261224-132222`、`UniXNU-20261224-132223`、`gpt-20261224-132222.bin`）：啟動參數為 `x1e-amfi-bypass=1`，14 個 native kext 與 WindowServer/NativeMetal 正常啟動；開啟微信的 `tccd` 串流日誌中 `CS_PLATFORM_BINARY` 計數為 0，`SecStaticCodeCheckValidity` 對非 Apple 應用回傳正常 `-67050`；觸發 `kTCCServiceMicrophone` 請求出現 `AUTHREQ_PROMPTING` / `display_prompt: called`，無 `Policy disallows prompt`，確認麥克風權限彈窗鏈路恢復（日誌證據，待使用者在微信語音/系統設定中實測實際開關）。

2026-12-24 開機 locationd 啟動 PAC 當機修正：先前每次開機後約 3 秒 locationd 在 `Cohort:0` 工作執行緒的 `_dispatch_lane_serial_drain` 中執行 `autda x16, x17` 時觸發 `EXC_ARM_PAC_FAIL`（實測 2026-12-24 01:02、02:48、12:44、13:22 四次啟動都產生 `locationd-*.ips`，之後 launchd 重新拉起 locationd，Wi-Fi 不受影響）。這是 iOS 27/macOS 27 的 CoreLocation 自動 cohort 啟動競態（上游公開重現與規避見 Lakr233/vphone-cli `locationd_27_0_1_startup_race`：關閉 `CoreLocation/CLAutoCohort` 可避免 PAC 失敗與佇列卡住）。系統卷受 SIP 保護，改用本機覆寫 `/Library/Preferences/FeatureFlags/Domain/CoreLocation.plist`：複製系統 `CoreLocation.plist` 並把 `CLAutoCohort` 設為僅 `Enabled = false`；注意不能同時保留 `Enabled` 與 `DevelopmentPhase`，否則 `init_featureflags` 會報 `A flag cannot have both Enabled and DevelopmentPhase keys` 並忽略整個網域檔案。安裝/檢查/還原由 `tools/macos/x1e-corelocation-cohorts.sh`（`disable`/`enable`/`status`）完成，修改後必須重新開機，因為共用記憶體 flag 表由 `init_featureflags` 在開機時建立（實測 root 呼叫 `shm_unlink` 也回傳 EPERM，無法在執行中熱重載）。實測（ASUS 2026-12-24 15:12 開機）：`_os_feature_enabled_impl("CoreLocation","CLAutoCohort")` 回傳 `0`（對照 `CLAutoPrompt` 仍為 `1`），locationd 日誌記錄 `#Cohorting Process intended to sign up for auto cohorting but CoreLocation/CLAutoCohort=off`，所有 silo 的 `CohortId` 都是空字串；locationd PID 146 持續執行超過 1 分鐘且沒有新的 `locationd-*.ips` 當機報告。本次僅驗證守護程序啟動穩定與無當機，定位權限/Weather 定位結果 UI 尚未重新人工確認。

2026-12-24 GPU DCVS 與 XNU PM 關機/睡眠守衛修正：cherry-pick 上游 `36ca554`（`gpu: reset DCVS downCount only when clamping to floor (Refs #82)`，修改 `X1EAdrenoGmu.cpp`/`X1EGpuDcvsPolicy.h`/`test_gpu_route2.cpp`），修正持續換頁時 `downCount` 被無條件歸零導致 GPU 無法從高 OPP 回落；宿主測試 `test_gpu_route2: ALL_PASSED`。依上游 PR #92 改寫 `0050-x1e-root-powerchangedone-override.patch` 並新增 `0057-x1e-pm-ptrauth-and-clamshell-guards.patch`：`IOService::PMinit` 在沒有 `__builtin_load_member_function_pointer` 且啟用 ptrauth member-function discrimination 時直接設定 `fPCDFunctionOverride = true`，`notifySystemShutdown` 不再因 thunk 比較跳過驅動的 `systemWillShutdown()` 回呼，`evaluatePolicy` 在合蓋已重新開啟後跳過滯後的 `kIOPMSleepReasonClamshell` 睡眠請求；`prepare-tree.sh` 55 個補丁套用成功並編譯通過。2026-12-24 17:29 建置、17:34 部署驗證：KC SHA-256 `6b621c4c4ff26dbdb3e3a567e3e427d2ca00a5fda4ac18a409fe6657764523f4`，ADT `367039e2fe876180c32cc10f191e06fe3e57f1fbfca98eeafb33f150e8b3c8c1`，addon `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache `88adffbf47505a41d697586fd488c5b4005894887fac9fe90445223ddbe85209`；`verify_fileset_layout PASS`（108 members / 14 native kexts / 476201 chained pointers），27.3/26C60 校驗通過（osrelease 27.3.0、KPI 27.3.0、APFS 3288.60.11、IOSurface 403.1.3、444 segments、93 Apple kext UUIDs match）。備份 `build/esp-backup/full-ESP-20261224-173349`、`UniXNU-20261224-173350`、`gpt-20261224-173349.bin`、`efibootmgr-20261224-173349.txt`，部署日誌 `build/26C60/deploy-20261224-173349.log`；僅設定一次性 `BootNext=0003`，`BootOrder` 維持 `0002,0003,0001`。17:34/17:37 兩次 ASUS 開機都載入 14 個 native kext、無新當機報告，locationd 仍 `CLAutoCohort=off`。遺留：17:35 關機仍產生 `shutdown_stall_2026-12-24-173535_MacBook-Pro.shutdownStall`（launchd `system_override` 等待堆疊與舊版一致），需繼續定位；GPU 降頻/功耗與睡眠喚醒效果待使用者實測。

2026-12-24 NativeMetal `targetDeviceArchitecture` / OpenGL mipmap GPU bundle 修正：在 64e7 前端與 Photos XR 補丁之後對產生前端套用 `NativeMetal-x1e-gl-mipmap-targetinfo.patch`，重建 `NativeAdrenoMetalV2.bundle`（cdhash `a95e4169dc64a413cff9187e91daccefdebb2b18`，二進位 SHA-256 `3cc9253195991eafa562af7e134dff22dca231b130242e6389cb1e135f3e9649`，17679632 bytes；已確認包含 `targetDeviceArchitecture`/`nm_v2_target_device_architecture`，OpenGL `canGenerateMipmapLevels` 改走 blit encoder）。Trustcache 由 4 模組 451772 bytes 增至 5 模組 451824 bytes（僅新增 owner module 1 個 CDHash，舊模組保留），SHA-256 `e5b187c6f53a8c901e14ac58f93925692d878fbf6db27c63e567018ba76239ef`。安裝前將舊 bundle 匯出備份到 `build/efi/apfs-backups/20261224-183924/NativeAdrenoMetalV2.bundle.before-glmipmap.tar`（sha256 `0ef30cea855aae55c549285d9a485d284474e544cded8a928fc0fb53f109e2a0`），透過 `qemu-apfs-gpu-install.sh --image /dev/nvme0n1p19` 安裝到 Data 卷並執行 `apfs-repair-cloneinfo.py --repair`（superblock 備份 `build/efi/apfs-backups/20261224-183958/p1-data-vsb-block14393365.bin`），再以 `deploy-esp.sh --kc-profile 26C60` 更新 ESP（自動備份 `UniXNU-20261224-184014`，BootNext=0003，BootOrder 維持 `0002,0003,0001`）。2026-12-24 18:41 ASUS 開機驗證：14 個 native kext、安裝檔案 SHA-256/cdhash 一致，WindowServer 日誌載入新 bundle（`nmv2-cache-init`/`nmv2-air-cache`/`nmv2-pass-emit`），無新 `MTLAssetUpgraderD`/當機報告，`X1EPresentLatch timeouts=0`、`X1ESurfFence hits=1149 misses=3`、`X1EGpuResets=0`。同日 18:36 睡眠喚醒實測新 KC：`machdep.x1e_sleep` 為 `enable=1 count=1 aborts=0 last_reason=keyboard(4) last_ms=3351034 total_ms=3351034 last_irq=1023`，約 56 分鐘後鍵盤喚醒正常且無新當機；合蓋 lid 喚醒已於 19:12 實測（見下方 Bluetooth/闔蓋音訊條目），GPU 降頻/續航與重啟耗時待使用者回歸。

2026-12-24 闔蓋後約 30 秒無聲與 Bluetooth stock BlueTool 搶佔修正：使用者回報闔蓋再開蓋後暫時無聲，之後自行恢復。實測原因並非音訊通路：原版 `/usr/sbin/BlueTool`（`com.apple.BlueTool`）與 `org.x1e.bluetool` 同時執行，原版搶佔了 `com.apple.BlueTool` Mach 服務，`x1e-bluetool` 記錄 `listener failed to activate: xpc_error=[1: Operation not permitted]`；原版 BlueTool 找不到平台/晶片韌體組合回傳 `result 10`，藍牙停在 `State: Off` / `Address: NULL` / `Firmware: v0`。`audioaccessoryd` 主執行緒阻塞在 `IOBluetoothCoreBluetoothCoordinator` 初始化信號量，無法在 30 秒內確認睡眠通知（`pmset`: `Kernel Client Acks ... [audioaccessoryd timed out(30000 ms)] [audioaccessoryd timed out(30000 ms)]`），核心 `PMRD` 需等 30 秒逾時才能完成睡眠取消/喚醒，導致 `coreaudiod` 在開蓋後一直處於 `DarkWakeSilenceBuffers`，約 28-30 秒後才恢復 FullWake。修正：執行 `launchctl disable system/com.apple.BlueTool` 並 bootout 原版 BlueTool，重啟 `org.x1e.bluetool` 與 `system/com.apple.bluetoothd`；`tools/update.py` 在真實 Darwin `/` 安裝/選取 bluetool 元件時已自動執行這些步驟。19:00-19:12 實測：`x1e-bluetool` 的 boot/init 腳本 `result=0`；藍牙 `State: On`、`Address: 8E:AA:B4:ED:00:03`、`Firmware Version: v252 c0`，識別到 AirPods Pro；`audioaccessoryd` 主執行緒恢復正常 runloop；19:12:04 `Clamshell Sleep` 進入睡眠，`PM Client Acks` 只有 `com.apple.bluetooth.sleep is slow(1524 ms)`，無 `audioaccessoryd timed out`；19:12:12 由 `x1e.lid` 喚醒（`WakeTime: 0.008 sec`），`coreaudiod` 在 19:12:12.967 回到 `FullWake`，`machdep.x1e_sleep` 為 `enable=1 count=2 aborts=0 last_reason=lid(3) last_ms=7052 total_ms=120191`；19:12:20 NeteaseMusic `AudioDeviceStart (err 0)`，使用者確認開蓋後聲音恢復。持久化已寫入 `/var/db/com.apple.xpc.launchd/disabled.plist`（`com.apple.BlueTool => true`、`org.x1e.bluetool => false`）；重啟後藍牙保持 On 已確認（見下方 20:24 重啟複驗），多次闔蓋/開蓋及使用 AirPods 播放待回歸。

2026-12-24 27.3/26C60 `X1ECamera` 漏編與微信視訊通話相機修正：X1E Camera 擴充功能啟用並彈出相機權限後，微信仍無法開啟相機；CMIO 擴充功能日誌 `debug.x1e_camera_next unavailable: No such file or directory`，微信 `CMIODeviceStartStream Error: 2`，且 `kmutil showloaded` 只有 14 個 native kext、沒有 `com.x1e.driver.Camera`，`debug.x1e_camera*` sysctl 缺失。根因是目前 27.3/26C60 KC 重建時未設定 `X1E_CAMERA_LINUX`，`build-kc-x1e.sh` 因此跳過 `X1ECamera` 的 OV02C10/CSIPHY 規格產生、編譯與 fileset 嵌入。修正：在 Ubuntu 上以 `X1E_CAMERA_LINUX=/home/dengxl/workspace/linux-v7.3.8 X1E_KC_PROFILE=26C60 X1E_USB4=1 X1E_MACOS_BUILD=custom JOBS=12 bash tools/stage1-kc/build-kc-x1e.sh` 重建（日誌 `build/26C60/build-26C60-camera.log`），`verify_fileset_layout PASS` 109 members / 15 native kexts / 476588 chained pointers；KC SHA-256 `8bdc94075f5fe9f739f7042bd49c83f608e7c61e92defc2918aa81c7c3f9bb5a`，ADT `92a6cfc08b430639eb85d91071b05fc4ceb352c400ff235db59f8b68b0dd5568`，gpuaddon 仍 `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache 仍 `e5b187c6f53a8c901e14ac58f93925692d878fbf6db27c63e567018ba76239ef`。部署前備份 `build/esp-backup/full-ESP-20261224-202347`、`UniXNU-20261224-202348`、`gpt-20261224-202347.bin`、`efibootmgr-20261224-202347.txt`，`deploy-esp.sh --kc-profile 26C60 --esp /boot/efi`（日誌 `build/26C60/deploy-20261224-202348.log`），一次性 `BootNext=0003`，`BootOrder` 維持 `0002,0003,0001`。2026-12-24 20:24-20:28 開機驗證：15 個 native kext 含 `com.x1e.driver.Camera`，`debug.x1e_camera_status` 為 `allowed=3 level=4 result=0 opts=0 stream=0/0 seq=175`，X1E Camera 擴充功能 `activated enabled` 且裝置列出；微信取得相機權限後視訊通話可正常開啟相機（使用者確認）。核心串流日誌 `kernel fps=15.05`、擴充功能 `76 frames in 5 s`、`late=0 rearm=0 gap=69 ms`；使用者回報畫面略卡，列為後續幀率/ISP/CMIO 管線最佳化項目。同次重啟也確認 Bluetooth/BlueTool 修正持久化：`State: On`、`Address: 8E:AA:B4:ED:00:03`、`Firmware: v252 c0`，`x1e-bluetool` boot/init `result=0`，stock `com.apple.BlueTool` 仍 disabled。
2026-12-24 鎖定畫面喚醒 Wi-Fi 自動加入延遲修正：閒置睡眠後約 22:29:44 鍵盤喚醒，鎖定畫面約 12 秒內 Wi-Fi 仍未連線，直到 22:29:56 解鎖後約 4 秒才自動關聯 B0514。喚醒時 `airportd` 立即送出 `power set 1` 並排入自動加入掃描，而同一時刻 `X1EWifi` 韌體恢復（`CRASH_FLUSH`）尚未完成；首次 WMI 掃描回傳 `-108 (ESHUTDOWN)` 並觸發 mac80211 `Hardware restart`。恢復完成時螢幕已經解鎖，macOS 取消喚醒自動加入（`Wake triggers after screen is unlocked` / `DeviceAlreadyUnlocked`），改由後續 `power_on` 自動加入。修正：`tools/stage1-kc/native-wifi/X1EApple80211.cpp` 在 `kPower(on)` 時呼叫 `nw_wifi_defer_scan(1200)`；`nw_mainline.c`（新增 `patches/drivers/Ath12kWifi-wake-scan-settle.patch`，由 `tools/stage5-wifi/prepare-ath12k.sh` 在 overlay 後套用）在 `ui_defer_scan_until_ms` 視窗內保留待送 `NW_CONTROL_SCAN_REQUEST`，並透過 `nw_mainline_next_wait_ms()` 在視窗結束時喚醒 worker。全量重編 Ath12kWifi 物件 `compiled 128/128 units, 0 failed`；KC 建置日誌 `build/26C60/build-26C60-wifi-wake2.log`（`verify_fileset_layout PASS`，109 members / 15 native kexts / 476588 chained pointers）：KC SHA-256 `085c78d29dceb625973d0b62689dcf3215eb062730f135a42ff05d25d40732c0`，ADT `f1843f5dda49ddf85fcd818e7d702344e80bb2ec3ef697592f45a80189348acf`，gpuaddon 仍 `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache 仍 `e5b187c6f53a8c901e14ac58f93925692d878fbf6db27c63e567018ba76239ef`。備份 `build/esp-backup/full-ESP-20261224-225507`、`UniXNU-20261224-225508`、`gpt-20261224-225507.bin`、`efibootmgr-20261224-225507.txt`，部署日誌 `build/26C60/deploy-20261224-225507.log`；僅設定一次性 `BootNext=0003`，`BootOrder` 維持 `0002,0003,0001`。2026-12-24 實測：`a80211: power set 1` 22:58:11.246 → `SCAN_REQUEST` 22:58:12.446（+1.200 s），23:01:24.633 → 23:01:25.834（+1.201 s）；鎖定畫面狀態（`CGSSessionScreenIsLocked=Yes`）下 B0514 於 23:01:27.198 關聯完成、23:01:27.222 取得 IPv4，且無 `failed to start hw scan: -108` 或 `Hardware restart`。macOS → Ubuntu → macOS 往返重啟也驗證了開機自動加入（23:18:34.435 power on → 23:18:36.068 scan request → 23:18:44.698 join request → 23:18:46.885 connect done 0，15 個 native kext，Wi-Fi active）。多次 `pmset sleepnow`/Idle Sleep 嘗試被既有 `machdep.x1e_sleep` park/freeze 逾時中止（`last_reason=aborted(1)`），因此長睡韌體重載完整路徑仍需閒置/闔蓋真實睡眠喚醒複驗。

2026-12-24 iPhone 鏡像標記為不可用（SEP/T2 硬體需求）：ASUS macOS 27.3/26C60 上應用程式可啟動，並通過 Mac 支援性、資格（`OS_ELIGIBILITY_DOMAIN_IRON = 4`）、設定描述檔、iCloud、Wi-Fi 與連續互通功能啟用檢查，隨後立即以 `noCompatiblePhone` 結束工作階段，介面顯示「無法連接 iPhone」。`replicatord` 無已配對裝置，`sharingd` 的 `SDAKSGenerateLocalLTK` 失敗（`Getting session handle failed`、`Local key generation failed`），`identityservicesd`/`akd` 建立金鑰失敗 `SecKeyCreateRandomKey_ios -26275`（`CryptoTokenKit Code=-3 <sepk:...>`）與 `BAA failed`，原因是本平台沒有 Apple silicon/T2 Secure Enclave，`X1EKeyStoreStandIn` 僅模擬 keybag/FileVault/SecureToken，不提供 SEP 簽章金鑰、遠端工作階段與 Apple 硬體 attestation。參考核對：OpenCore Legacy Patcher 明確標記 iPhone 鏡像不支援（需要 T2 attestation）；UniXNU AppleKeyStoreState 與 pectin 同樣不模擬 SEP；HAO-X299 的 selector 57 修正只實現了 Apple Watch 解鎖；Mirra 是唯一已運作的開源 Hackintosh 路線，但要求 Intel x86_64 主機、SIP 關閉或部分關閉，並需要額外一台已越獄且 SEP 正常的 iOS 15+ iPhone 作為 bridge，無法直接用於本 arm64e Qualcomm 主機，需大幅移植。除非後續引入第二台越獄 iPhone bridge 並做系統級移植，否則依硬體限制標記為不可用；隨航、接力仍單獨保持待驗證。

2026-12-25 ASUS 安裝/更新流程納入 PowerLog 與 AppleSMC 樁：針對 Data 卷新裝/重建後重複出現的兩處缺失——`/Library/Preferences/com.apple.powerlogd.plist` 缺少 `SMCMonitorCadence=0` 導致 `PerfPowerServices` 在 `PLSMCMetricsAgent getAllKeys -> SMCGetKeyFromIndex` 空轉，以及缺少 `com.x1e.smc-enable.plist` 導致 `debug.x1e_smc=0`、`powerd` 無法下發 80/75 充電上限——`tools/update.py macos` 新增 `smc-boot`、`smc-enable-plist`、`powerlog-script` 元件，並在真實 Darwin `/` 執行後自動載入 `com.x1e.smc-enable`、寫入 `SMCMonitorCadence=0` 且重新啟動執行中的 `PerfPowerServices`；三語 `install.md` 補充離線安裝需執行 `qemu-apfs-seed-perfpower.sh` 並安裝兩個 SMC 檔案。驗證：`tools/test_update.py` 新增 PowerLog/SMC helper 與元件安裝/回滾測試，Linux Python 3.12 容器完整執行 `test_update: PASS`；第二台 ASUS `asus2-macos`（192.168.10.131，macOS 27.3/26C60）實測同樣缺少 `SMCMonitorCadence`，修復前 `PerfPowerServices` 約 99.9% CPU，寫入 0 並 `kickstart -k` 後降至 0.0%（47s 累計 1.00s CPU），`debug.x1e_tsens max=52.1C`；該機 `debug.x1e_smc=1` 已由 `com.x1e.smc-enable` 生效，但 `/usr/bin/python3` 僅為需安裝 CommandLineTools 的樁，未能直接執行 `tools/update.py`。

2026-12-27 Safari 重新整理頁面/登入視窗灰色段條根因與修正：NativeMetal Track A 的 `T2 (0x02)` 將 WindowServer 1x 單 MRT 顏色 CLEAR pass 從 A2D clear 替換為 `DONT_CARE` + 全螢幕 3D RB clear draw。透過 `/Library/GPUBundles/x1e_ws_trackA_flags` 單變數執行期 A/B 實測：`63`（T2 開）重現灰條；`61`（`0x3D`，僅關閉 T2，T1/T3/T4/T5/T6 維持啟用）後 Safari 重新整理灰條與登入視窗同類短條均消失；`31`（僅關 T6）灰條仍在，`29`/`21`（T2 關）灰條消失，確認問題在 T2 而非 T4/T6、surface_fence 或 DPU 掃描同步（`X1EGpuResets=0`、`X1EPresentLatch timeouts=0`、`X1EDpuUnderrunCount=0`、`X1EDpuFlipFallbacks=0`）。修正：將 `tools/stage4-native-metal/patches/NativeMetal-x1e-v59.patch` 中 `g_x1e_trackA_flags` 的預設值及檔案缺失回退值由 `63u` 改為 `61u`；在 Linux 重建 `NativeAdrenoMetalV2.bundle`（cdhash `551876576017268d0a33f64f1f487a5c95a6fda3`，二進位 SHA-256 `c403a075c987a44d8a0533d7c99331e2895b4d69e9ccc23c569471af019e133d`，17679632 bytes）並安裝到 `/Library/GPUBundles/`，安裝前備份舊 bundle、ESP 全量 tar、GPT 首尾各 1 MiB 與舊 trustcache（`$HOME/x1e-backups/20261227-t2fix`）。新 trustcache 已產生（`800968ab448322b42e10fdda0799990530490fc9aa9c538db5a0e4d97f4bdbb4`，6 模組 / 451876 bytes，保留全部舊模組），但執行中的 macOS 無法寫入 ESP（`/dev/rdisk0s1` 與 fskit 均回傳唯讀/EIO），故 ESP 仍為舊 trustcache `e5b187c6f53a8c901e14ac58f93925692d878fbf6db27c63e567018ba76239ef`；新 bundle 在 `x1e-amfi-bypass=1` 下已正常載入（2026-12-27 15:45 開機日誌 `NativeAdrenoMetalV2` 與 `nmv2-cache-init ... err=0`），重啟後 `X1EGpuResets=0`、`X1EPresentLatch timeouts=0 late=0`、`X1EDpuUnderrunCount=0`、`X1EDpuFlipFallbacks=0`。已刪除暫時熱切檔案 `x1e_ws_trackA_flags` 與 `x1e_ws_gmem_mode`，使 bundle 預設 `61/9` 生效；使用者確認灰條已消失。新 trustcache 暫存待下次 Ubuntu/離線 ESP 更新寫入。2026-12-27 另行觀察：測試期間及最終重啟後偶發 Safari 影片綠屏（重新開啟同一影片即恢復），與 T2 無穩定單變數對應；重啟後使用者回報開機時閃一下、單擊後亮度變化一次，日誌見自動亮度將背光由 `592/2047`（144.5 nits）升至 `682/2047`（166.6 nits）及 `loginwindow LoginTransition fadeOutSnapshotWindows`，無 GPU 重置或顯示 underrun；兩者均列為獨立待確認項。

2026-12-27 asus2 閒置睡眠 s2idle 中止 / Wi-Fi 斷線 / 疑似忘記密碼根治：在 asus2（macOS 27.3/26C60，開機參數 `x1e-wifi-aj=2`、`x1e-sleep=1`、`idle-psci=0`）實測到兩個獨立根因。(1) XNU s2idle CPU 停靠：每次 Idle Sleep 都在進入硬體睡眠前中止；修正前 p20 日誌為 `[x1e-sleep] suspend 40..47 ABORTED: cpus=0x10 (park timeout)`、`scheduler: thread x1e-sleep-park ... triggered fail-safe by spinning for at least 1000000us at fixed priority`、`PMRD: requestUserActive ... x1e.aborted`，`machdep.x1e_sleep count=47 aborts=47 last_reason=aborted(1) last_ms=0 total_ms=0`。CPU4 的 park 執行緒建立時 `cpu_to_processor(4)` 仍為 `PROCESSOR_NULL`，`thread_bind()` 未綁定成功，執行緒永遠沒有停靠到 CPU4。修正：新增 `patches/xnu-x1e/0058-x1e-s2idle-parking-handshake.patch` 並加入 `patches/xnu-x1e/series`：增加 `x1e_park_ready`；僅在目標 processor 已存在時建立 park 執行緒；park 執行緒等待 processor、綁定後顯式 `thread_block()` 遷移，並最多以 1 ms 有界重試檢查 `cpu_number()==cpu`，遷移失敗絕不設 ready；進入 suspend 時先最多等 500 ms 讓全部線上 secondary CPU ready（每 25 ms 喚醒/重試），再等最多 500 ms 完成停靠握手；中止路徑釋放並排空狀態。(2) 已儲存憑證與 board join 重試預算：該次開機的 airportd 記錄 `EmptyKnownNetworksList` 與 `No configured known networks`，`/Library/Preferences/com.apple.wifi.known-networks.plist` 和 `System.keychain` 均無 B0514，連線只能依賴板級 `join.txt`（`x1e-wifi-aj=2`）。13:26 透過 Wi-Fi 選單手動加入後建立了 `System.keychain` 項目（`AirPort`/`B0514`，`cdat`/`mdat` 2026-12-27 05:26:09Z）及已知網路 `B0514`（`AddedAt` 2026-12-27 05:26:15Z，`AddReason WiFi Menu`）。此外 `tools/stage1-kc/native-wifi/X1EApple80211.cpp` 在 board join 仍生效且使用者未接管時於 `kPower(on)` 呼叫 `x1e_wifi_board_join_resume()`；`tools/stage1-kc/native-wifi/X1EWifi.cpp` 增加按上電工作階段計數的 epoch，在電台重新上電後重置 `joinRounds`/`nextJoin`，並在站點達到 `NW_STA_UP` 時重置 `joinRounds`。因此反覆睡眠/喚醒的上電循環不會再耗盡僅有 `join.txt` 機器的 6 輪 board join 預算（程式路徑保證；本次實測走已儲存網路路徑），同時保留 `nw_wifi_defer_scan(1200)`。建置/部署：Ubuntu 執行 `X1E_CAMERA_LINUX=$HOME/workspace/linux-v7.3.8 X1E_KC_PROFILE=26C60 X1E_USB4=1 X1E_MACOS_BUILD=custom JOBS=12 bash tools/stage1-kc/build-kc-x1e.sh`（日誌 `build/26C60/build-20261227-rootfix.log`）通過：`verify_fileset_layout PASS`（109 members、15 native kexts、476588 chained pointers），KC SHA-256 `9654b9cb223aec7f8cccc341308614afdfd07300b3615e744458412316fe915c`，ADT `b29535793ef8aeb9ec3a366bf1d178f92f562e5cdcfaadd6c90b66ee7edfd5b6`，trustcache 未變 `db954a440fb679b391a2d49fd6778de236b4bd48e1f80354b4ec8b94aa138852`，gpuaddon 未變 `3fea33ded5d8c849cc59f67021caf726d09b056af51b931fadca8850a20fab6b`。備份 `build/esp-backup/full-ESP-20261227-150226`、`UniXNU-20261227-150234`、`gpt-20261227-150226.dump`/`gpt-primary-20261227-150226.bin`/`gpt-backup-20261227-150226.bin`、`efibootmgr-before-20261227-150226.txt`；部署日誌 `build/26C60/deploy-20261227-rootfix.log`；僅一次性 `BootNext=0003`，`BootOrder` 維持 `0000,0001`。宿主測試 `test_wifi_scan_cache_notify`、`test_wifi_driver_availability`、`test_wifi_quality` 與 `python3 tools/test_update.py` 全部通過。asus2 15:03:07 開機後實測：15 個 native kext；5 輪強制 s2idle（8、5、5、5、15 秒）加 1 次真實 `Idle Sleep`（`debug.x1e_sleep_max=0`，307.460 秒，`pmset` 為 `Entering Sleep state due to 'Idle Sleep'`，由 `x1e.keyboard` 喚醒）；最終 `machdep.x1e_sleep enable=1 count=6 aborts=0 last_reason=keyboard(4) last_ms=307460 total_ms=345470 max_s=0`。p20 採集 `build/logs/xnu-klog-20261227-rootfix-verify.txt` 含 6 對乾淨 `suspend ... enter`/`woke`，零 `ABORTED`/`park thread`/`fail-safe`；無新當機報告；`X1EGpuResets=0`、`X1EGpuPoisoned=No`；電池/藍牙/顯示正常。每次短睡眠喚醒均在 `CGSSessionScreenIsLocked=Yes` 下以已儲存憑證自動加入（`a80211: power set 1` → `join request ... B0514 ... key length 11` → `event 9` → link up）。15:13:23 真實長睡喚醒時，`Hardware restart was requested` 出現在 15:13:24.498，自動加入於 15:13:23.761 開始；airportd 於 15:13:46.494 加入 B0514，15:13:46.915 `connect done: 0`，15:13:46.975 IPv4 就緒；密碼解鎖完成於 15:13:50.901。因此 Wi-Fi 在解鎖前 4.2 秒已用儲存憑證自動恢復且沒有密碼提示；這次長睡後的 23 秒等待來自 Wi-Fi 韌體重載，而不是 XNU 停靠中止或憑證遺失。

## TurnipMetal v2（x1e-native-metal=2）ASUS 適配（2026-12-31 更新）

- **來源與使用者空間**：將 `iicto/Snapdragon-Hackintosh`（Yoga Slim 7x 83ED）的 TurnipMetal v2 4 環核心適配移植到 ASUS Vivobook S 15，並同步 `iicto/TurnipMetal-X1E` 2026-12-30 的 `kernel/`（`GpuDevice`/`GpuResidency`/`GpuScheduler`/`GpuSpace`/`ArmSmmu4K`，`gpu_abi.h` v2 未變）與 `X1EAdrenoRings.h`；保留 ASUS 分支的 `X1ECpuMetal` 除錯日誌與 `X1EAdrenoProbe` 熱重啟/SMR 行為。`TurnipMetal.bundle` 由 `iicto/TurnipMetal-X1E` 提交 `e4c4fac`（v1.1.0 + 2026-12-30 修正）以 macOS 26.1 SDK 建置，並套用 `tools/turnip-metal-asus-linear-surface.patch`（`driver/Texture.mm`，SHA-256 `55c090b7493e0c6937176a1a75c122d79a1b8959f3105fd6def1f0752b591df3`）：`TurnipMetal` SHA-256 `8bb8b1171c72cb618b305f82efd73a98bc6cd86cea2be77b0c2ad82aa8823d24`，`libAdrenoCompiler.dylib` SHA-256 `3c7bcc95055775df6288e22d0d081c7b8a6cf2c9bb8d4fa847b8b05130b01748`；由 `tools/install-macos-turnip.sh` 安裝到 `/Library/GPUBundles/TurnipMetal.bundle` 與 `/System/Library/Caches/TurnipMetal/libAdrenoCompiler.dylib`，與 mode 1 的 `NativeAdrenoMetalV2.bundle` 共存。舊 `1f2d396` bundle（`7343800e90d1757057f8abc25ba9249d788e5da0fc22a837d67eac3e4a4ca28d`）已棄用。
- **開機項目**：`config/unixnu-asus-vivobook-s15-nvme.toml` 與 `...s15.toml` 新增 `macos-turnip`（`x1e-native-metal=2 x1e-gpu-slumber=0`，987/1000 位元組；預設仍為 `macos` mode 1）。Turnip 模式明確停用 GPU slumber（與上游 Yoga 設定一致）；slumber=1 實測出現搶占逾時 recovery，slumber=0 不再出現（`debug.x1e_gpu_slumber_stats mode=0 entries=0`）。
- **ASUS 核心適配與修正**：
  1. `TurnipHwState` / `GmuBringupState` 由大型靜態物件改為延遲 `new`，因 ASUS KC 還包含 `X1ECamera`/`X1EUsb4`/`X1EKeyStore`，`__DATA` 空隙不足；同時修正首版 `IOMallocZero` 漏掉 `GpuDevice::asked_last_`/`next_id_` 與 `GpuScheduler` 三個鏈表尾指標導致 mode 2 首次開機卡死/過熱的問題。
  2. `kc_build_x1e.py` 改為 best-fit `__DATA` 配置；`build-kc-x1e.sh` 依 `__DATA` 大小遞減排列 `--native` 連結順序，並保持 `X1ENVMeBlock` 位於 `X1EWifi` 之前（提供 `_x1e_klog_flush_now`）。
  3. 4 環 Turnip 搶占修正（ASUS 實測重現 `CP_CONTEXT_SWITCH_CNTL.STOP` 卡住造成逾時/恢復；最終閾值 5 s 見第 7 條）：來源環閒置時在寫 STOP 前先入列 `CP_THREAD_CONTROL BOTH -> CP_SET_MARKER IFPC on -> CP_CONTEXT_SWITCH_YIELD` 並 flush（`submit` 在 armed 時對目前來源環回傳 `kIOReturnBusy`，STOP 設定其間不再刷新新 wptr）；觸發前等待 `GPU_GMU_CX_GMU_RPMH_POWER_STATE` 為 ACTIVE；完成一次切換後下一次切換延後至後續 `look()`（200 µs watchdog），並避開未清除的 `CP_SW` 狀態；100 ms 仍未完成時重寫 STOP（CNTL `0 -> 0x341`）；恢復時清除 `CP_CONTEXT_SWITCH_CNTL`/`PRIV_NON_SECURE` 避免殘留 STOP 串聯；另修正 SMMU CB0 FSR 只把 fault 位（`0xC00001FE`）視為故障、忽略 FORMAT=2（`0x400`），消除大量假 page fault 與假 FAR。
  4. 實作 `X1ERingsOps.armWatchdog` 執行緒呼叫，並提供 `X1ETurnipStats` / `X1ETurnipRings` IORegistry 唯讀遙測。
  5. **整屏花屏根因與修正（使用者空間）**：TurnipMetal 的 `SurfacePixels.h`/`pixelsOf()` 把帶 `compressionType` 的 WindowServer `&BGA` 合成表面按 UBWC 5.0 壓縮佈局寫入，而 ASUS `XnuDisplay` 只按線性 BGRA 讀取 `&BGA`/`&b38`（`losslessBgraView()`/`losslessLinearRowBytes()`，Turnip 模式下不做 UBWC 解碼；原生 mode 1 也透過 `patch-bga-linear.py` 將 `&BGA` 視為線性），舊邏輯還會把桌面 `&BGA` 誤當壓縮佈局。`tools/turnip-metal-asus-linear-surface.patch` 在 `driver/Texture.mm::pixelsOf()` 對 `&BGA`/`&b38` plane 0 強制 `compressionType=0` 並以 `bpr/16` 正規化行距，與核心 `losslessBgraView()` 一致；新 bundle 同時包含上游 `0ca651e`（revert `5a74bac` 的 10-bit 合成器幀），匹配 ASUS 預設 `x1e-dpu-10bit=0` 的 8-bit scanout。替換舊 bundle 後整屏花屏消失（人工確認）。
  6. **視窗縮放閃爍根因與修正（核心顯示同步）**：Turnip 模式下 `X1EGpuLastFence` 回傳 0、`X1EGpuWaitFence` 直接成功、`X1EGpuSurfaceFence` 回傳空，`XnuDisplay` 的 copy/flip 執行緒會在 GPU 尚未寫完目前幀時就掃描/拷貝表面，即時縮放/動畫出現撕裂閃爍。新增 `X1EGpuWaitSurface` platform function（`X1EAdrenoService`）→ `x1eTurnipWaitSurfaceTimeout()` → Turnip `GpuDevice::waitSurface()`，依 IOSurface 最新寫入 job 的 `GpuMoment` 等待（沿用原幀預算）；`XnuDisplay::copyLoop()` 與 `captureSurfacePhase1()` 在翻轉/拷貝前等待，實測視窗縮放不再閃爍（人工確認）。
  7. **長 dispatch 搶占逾時**：單次不可搶占的 2 秒 dispatch（`commands.a-dispatch-of-two-seconds`）期間若有桌面幀等待，1 s `kPreemptSwitchTimeoutUs` 會觸發 recovery 並跳過該命令緩衝；將 `X1EAdrenoRings.h` 的 `kPreemptSwitchTimeoutUs` 提高到 5 s（與 `GpuScheduler::tick` 的 5 s 掛起偵測對齊）後該用例通過且無 reset。
- **建置與部署（asus2 Ubuntu，26C60）**：命令 `X1E_CAMERA_LINUX=$HOME/workspace/linux-v7.3.8 X1E_KC_PROFILE=26C60 X1E_USB4=1 X1E_MACOS_BUILD=custom JOBS=12 bash tools/stage1-kc/build-kc-x1e.sh`，日誌 `build/26C60/build-20261231-turnip15.log`；`verify_fileset_layout: PASS (109 members, 15 native kexts, 477413 chained pointers)`。最終 KC SHA-256 `8fb16efd980abdfb5d94133b0b08f8be19e48f04b194bcd7279dfd3892404c3f`，ADT `68e405fcd11bb88f73dcd52355e5666f5e66162a7d46d7112f7a09facdaa5097`，trustcache 未變 `db954a440fb679b391a2d49fd6778de236b4bd48e1f80354b4ec8b94aa138852`，gpuaddon 未變 `3fea33ded5d8c849cc59f67021caf726d09b056af51b931fadca8850a20fab6b`。部署前有完整 ESP/GPT 備份（`build/esp-backup/full-ESP-20261231-004734`、`gpt-20261231-004734.dump`、`efibootmgr-20261231-004734.txt`、`UniXNU-20261231-004735`），部署日誌 `build/26C60/deploy-20261231-004734.log`；只使用一次性 `BootNext=0002`，`BootOrder` 保持 `0000,0001`。
- **實測結果（asus2，`x1e-native-metal=2 x1e-gpu-slumber=0`）**：使用者人工確認整屏花屏消失、視窗縮放/拖曳正常無閃爍。`metal-conformance` 363/364：僅上游 1.1.0 新增 `commands.presented-handler-after-the-commit` 少報約 0.5–1% presented 回呼（實測 987–993/1000，不涉及 GPU reset/fault），`commands.a-dispatch-of-two-seconds` 通過；`metal-conformance`+`metal-bench`+`metal-rays` 三程序並行無 bench/rays 失敗、`X1EGpuResets=0`、`X1ETurnipStats faults=0`、`X1EPresentLatch timeouts=0`。Geekbench 7 最終 KC：CPU 單核 2220 / 多核 16146，Metal 16004，OpenCL 11385（`X1EGpuResets=0`，無 recovery）。
- **回歸與回退**：最終 KC 以預設 `macos`（`x1e-native-metal=1`，slumber 開啟）冷啟動正常：`X1EGpuResets=0`、`X1EGpuPreempt mode=3 active=1 dead=0 ... trig=4 comp=4 tmo=0`、`X1EPresentLatch done=126 timeouts=0`、WindowServer/Dock/Finder 正常、`pmset sleep 0` 與 `caffeinate` 執行中；ESP 預設已恢復 `macos`，asus2 留在 macOS mode 1。註：用上游 1.1.0 新測例跑 mode 1 的 >1 s 單次 dispatch（`commands.a-dispatch-of-two-seconds`）會觸發既有 2 環 1 s 搶占逾時/`cp-watchdog` 恢復（`X1EGpuResets` 增加並 `dead=1`），舊 1.0.0 命令套件無此測例；本輪聚焦 Turnip 顯示修正，未改 mode 1 2 環搶占。宿主測試 `test_gpu_adaptive_caps/app_pacing/dcvs_wave3/preempt_a6/ring_deps/route2/slumber/wait_telemetry/watchdog`、`test_iomfb_swap_compat`、`test_update.py`、`test_uefi_rtc_offset.py`、`check-bootargs-len.py`、`check-asus-env.sh` 全部通過。回退至 mode 1 只需保持 `default = "macos"`；移除 Turnip 使用者空間執行 `sudo tools/install-macos-turnip.sh --uninstall`（不影響 mode 1 bundle）；恢復舊 KC 使用 `build/esp-backup/` 中的 `full-ESP-*`/`UniXNU-*` 備份。

## 已知未修問題（更新於 2026-12-27）

- **開機時螢幕閃爍及點擊後亮度變化（2026-12-27 使用者回報，待確認）**：2026-12-27 重啟後使用者回報開機時會閃一下，且單擊後螢幕亮度會變化一次。日誌實測：`X1EBacklight` 啟動發布 `raw=1024/2047`，15:45:25 首次套用 `raw=592/2047`（144.5 nits），隨後在自動亮度（`DisplayBrightnessAuto=1`）下升至 15:46:14 的 `raw=682/2047`（166.6 nits）；`loginwindow` 於 15:46:06 記錄 `LoginTransition fadeOutSnapshotWindows`；`X1EGpuResets=0`、`X1EPresentLatch timeouts=0 late=0`、`X1EDpuUnderrunCount=0`。需確認發生的具體階段（Apple logo/登入視窗/鎖定畫面/桌面）、閃爍顏色類型及點擊後亮度變亮或變暗，以判斷是否屬於正常登入切換/自動亮度行為或獨立回歸。

- **長閒置睡眠喚醒後 Wi-Fi 等待約 23 秒（2026-12-27 實測，後續最佳化）**：0058 CPU 停靠與 board join epoch 修正已消除 Idle Sleep 中止迴圈，並可從已儲存憑證自動加入無需密碼；但 307.460 秒真實 Idle Sleep 後 `X1EWifi` 仍需在喚醒時重載韌體（喚醒後 0.77 秒出現 `Hardware restart was requested`，到掃描完成約 20 秒），B0514 在鍵盤喚醒約 23 秒後關聯，當時仍處於鎖屏（解鎖前 4.2 秒），使用者會在這段視窗看到 Wi-Fi 未連線。`nw_wifi_defer_scan(1200)` 的 1.2 秒視窗無法覆蓋約 20 秒的韌體重載。後續：在修改程式前先評估正確的 mac80211/ath12k suspend/resume（或避免重載）方案，並做宿主測試與真實閒置/闔蓋睡眠複驗。
- **微信視訊通話相機畫面偏卡（2026-12-24 使用者回報，後續最佳化）**：相機已可正常開啟；目前測得 OV02C10 串流約 `15.05 fps`（5 秒 76 幀）、1280x720 BGRA、`late=0 rearm=0 gap=69 ms`，無掉幀錯誤。後續評估 30 fps sensor 模式、解析度/格式轉換與 CMIO/微信呈現開銷。

- **iCloud 登入後部分內容載入異常（2026-12-24 使用者回報，待補充具體表現）**：使用者尚未指出具體 App/頁面；已蒐集 2026-12-23 23:05 `bird` 兩次當機（`PQLConnection _fullSync`/`BRCAccountSession` 拋 NSException 後 SIGABRT，隨後新程序 `_dispatch_workloop_invoke` PAC_FAIL）與 `accountsd` Notes/CoreData 合併 `objc_msgSend` PAC_FAIL 報告；2026-12-24 開機日誌中 `bird` 有 FileProvider `FP -2001/-2014`、`BRCloudDocsErrorDomain Code=10`，`brctl status` 回傳 Code=141 Access denied。
- **Metal 二進位封存 / IconServices 診斷雜訊**：2026-12-23 23:24–2026-12-24 00:38 共 6 份 `MTLAssetUpgraderD` SIGABRT 報告（`MTLLoader sliceIDForDevice:legacyDriverVersion:airntDriverVersion:`，與上游 issue #38 同堆疊），非前景應用程式當機；上游根因是 NativeMetal 未實作 `-[MTLDevice targetDeviceArchitecture]`，PR #56 的 `NativeMetal-x1e-gl-mipmap-targetinfo.patch`（含 `canGenerateMipmapLevels` 回傳 NO 以修正 OpenGL mipmap abort）已收錄到 `tools/stage4-native-metal/patches/`，並已接入 `build-bundle-linux.py` 在 Photos XR 前端補丁之後對產生檔案套用，已於 2026-12-24 18:38-18:41 重建部署到 p19/ESP 並開機驗證；`nsattributedstringagent` 的重複 `ExcUserFault` 報告為 IconServices XPC 沙箱拒絕觸發的非致命診斷報告；目前開機均未復現。
- **登入時短暫閃出已恢復的應用程式視窗**：保留 macOS 應用程式視窗自動恢復時，登入會恢復上次執行的 13 個應用程式（`~/Library/Group Containers/group.com.apple.loginwindow.persistent-apps/persistantApps`），某個已恢復視窗（例如網易雲音樂）可能被提前置前約 1.5 秒，之後才被 `WindowManager` 移回桌面後面。GPU 重置為 0，這是 macOS 登入/TAL 恢復順序行為，不是開機畫面修補造成。使用者選擇保留應用程式恢復，因此問題仍未修復；可選方案（隱藏啟動已恢復應用程式或停用登入自動恢復）均未採用。
- **調度中心小工具閃爍與液態玻璃殘留**：三指上滑進入調度中心時，桌面左側三個小工具（行事曆、天氣、照片回憶）會一閃一閃；下滑退出後仍停留在半透明液態玻璃狀態，輕點桌面觸發重繪後才恢復正常。ASUS 2026-12-23 實測：GPU 重置 0、`X1EGpuPoisoned = No`、NotificationCenter/GPU 無報錯；懷疑是退出 Exposé 後 `WindowManager`/SkyLight 的 backdrop 或重繪狀態問題，仍待修復。
- **App Store 介面顯示問題（待補充）**：ASUS 上 App Store 已驗證可登入，但可能仍有顯示/UI 類 bug；目前缺少截圖與重現描述，待進一步定位。
- **微信最小化/恢復時 Dock 動畫先顯示半窗（2026-12-24 使用者回報，待重現/補充細節）**：使用者回報微信按 `command+m` 最小化及點擊 Dock 圖示恢復時，「神奇/縮放」動畫會先只顯示微信視窗的一半，之後才顯示完整動畫；尚未確認「一半」指水平/垂直裁切還是半尺寸，也未確認 Dock 動畫設定（神奇或縮放）及其他 App 是否重現。目前 ASUS 啟動參數啟用 `x1e-dpu-flip=2`、`x1e-surface-fence=1`，WindowServer 主幀經 `X1EGopDisplay` 的 `copyLoop()`/`dpuDirectFlip()` 零拷貝直翻，並在翻轉前按 `X1ESurfaceFence.h` 等待表面 GPU fence；正常全螢幕顯示表面不進入 VIG0/VIG1 縮放路徑。靜態判斷較可能是動畫首幀的視窗快照/合成幀未完整就緒（macOS 27 上其他 App 亦有 Genie 恢復殘影或視窗邊緣閃爍的公開回報，改 Scale 可規避），而非 OLED/DPU 硬體故障，但尚無本機日誌證明具體漏等點。待錄影並確認半窗方向、Dock 設定及其他 App 對照，擷取 `WindowServer`/`Dock`/`QuartzCore`/`NativeAdrenoMetalV2` 日誌與 X1E GPU/顯示計數，必要時對比 Apple Silicon 參考機或切換 `x1e-dpu-flip`/`x1e-surface-fence`；改動顯示/GPU 路徑後需按 `benchmarks.md` 記錄前後測並跑 `pixel_regression` 21/21。
- **天氣深度/模板 mip 修正、定位與權限（2026-12-23）**：Weather 的 VFX 崩潰（`tiled63_depth_mips_unsupported` -> `TexturePool.swift:62`）已由 `NativeMetal-x1e-weather-depth-mips.patch` 與 bundle `06095ac` 修正；無頭探針全部 5 級 mip 通過（`rc=0`），Weather 啟動並持續執行超過 2 分鐘且無新崩潰報告。Weather 仍記錄非致命的 `MTLBinaryArchive is unsupported` / renderbox precondition 故障。定位服務先前被系統級關閉（locationd 拒絕可執行檔）；備份 `/tmp/locationd-backup-093123` 後，向 `/var/db/locationd/Library/Preferences/ByHost/com.apple.locationd.<locationd-UUID>.plist` 寫入 `LocationServicesEnabled=true` 並重新啟動 locationd，Weather 由 `denied` 變為 `notDetermined`，現已顯示定位授權提示。更深的實測原因：`airportd` 的即時掃描以 `error=0` 完成並更新自身掃描快取，`locationd` 也記錄 `WifiScan, executed ... n 17/18`，但之後 `locationd` 從未收到 `com.apple.coreWLAN.notification.scanCache`，也從未執行 `WifiLoc, processScanResult`/`@WifiFlow`（初始為 `@WifiFlow aps in 0 ... usableAps 0 ... nofix`），重現上游 issue #77。上游 OPPO Pad Mini PR #13（macOS 27.3 / IO80211 26C5035r）發現 `airportd` 單獨處理 Apple80211 事件 15（`SCAN_CACHE_UPDATED`），並在成功掃描且 BSS 刷新後先送事件 10 再送事件 15、且只在完成時計入掃描覆蓋，從而修正 Maps/Weather。該修復已移植到 `tools/stage1-kc/native-wifi/X1EApple80211.cpp`，並把事件 15 延後 100 ms（`e6cbc57`）送出，確保 `airportd` 先讀完 `kScanResult` 更新 CoreWLAN 快取再通知 locationd。已部署 KC SHA-256 `8a923aeccde404cd482f116515cc419c4c7f0c37cf8186727fff45ae48cf35bf`、ADT `16271623be37b02f43d135699ec7eaa42c32a3f08ecbec78ba9852b6a63884f5`，trustcache 未變 `e670211cdafbc593be9abc9e0311c65620868ace4e8a432916eb85e6455135ac`；ESP/GPT 備份 `build/esp-backup/full-ESP-20261223-102819`、`gpt-20261223-102819.bin`、`UniXNU-20261223-102820`。**ASUS 2026-12-23 10:29 實測通過**：核心環出現 `a80211: event 15 (0 bytes) -> 0`；`airportd` 記錄 `_bsd_80211_event_callback: SCAN_CACHE_UPDATED/15 (en0)`；`locationd` 記錄 `WifiService, event ... scanCache, resultCount, 25`、`WifiLoc, processScanResult, aps, 25`、`@WifiFlow aps in 25 cleaned 25 usableAps 11 maxAge 20.1`、`compute 11 hacc 40.0 conf 80`、`@ClxWifi Fix 1 ... acc 40.00` 與 `outcome fix`；較早一次 `resultCount 1` 的通知也給出 `acc 60.00` fix。本次開機沒有新的 `locationd` 崩潰。使用者已於 2026-12-23 確認天氣 App 介面與定位權限正常；使用者已恢復自動加入，重開機後已自動連上 B0514。
- **開機時 Wi-Fi 自動加入競態（2026-12-23 分析）**：02:47 開機時 `X1EWifi` 已掛載 `en0` 並在 02:47:57 達到 stage=4，但 airportd 在 02:48:01/10/13 的自動加入嘗試均以 `error=(37 'driver not available'), reason=DriverUnavailable` 中止；02:49:01 的 60 秒背景掃描成功（41–49 個結果）卻未重新觸發加入，02:58:21 的螢幕關閉重試也以 `DriverUnavailable` 中止。較早的 02:34 與 02:41 開機在 airportd 啟動約 8–9 秒後成功自動加入 B0514，因此這是首次開機時自動加入/驅動就緒的時序競爭。此外 `/Library/Preferences/com.apple.wifi.known-networks.plist` 目前為 B0514 儲存了 `AutoJoinDisabled => true`（airportd 於 09:05:57 記錄 `Auto-join disabled state changed`），因此在 Wi-Fi 設定中重新開啟「自動加入」之前，B0514 不會自動連線。
- **登入後 GPU 搶占逾時自癒（2026-12-23）**：登入視窗階段的開機檢查為 `X1EGpuResets=0`；主控台登入並啟動 Photos、Safari、Codex 後發生 1 次 GPU 搶占逾時（`X1EGpuPreempt dead=1 tmo=1`），自癒後為 `X1EGpuResets=1`、`X1EGpuRecoveryFailures=0`、`X1EGpuPoisoned=No`；WindowServer 繼續繪製，`X1EPresentLatch timeouts=0`、`X1EDpuUnderrunCount=0`，之後重設計數保持 1。這與上游 Yoga 曾出現的已自癒搶占逾時屬於同類現象；持續觀察重建後的 Metal bundle 是否復發。

## 後續優先順序

1. 完成 USB-C×2、USB-A×2、TF 與 DP 回歸，並移植 ASUS EC/風扇遙測。
2. 排查關機卡住問題，並建立 `swap_wait` 與 ASUS 效能/流暢度基準。
3. 實作 `IONVRAMController`，補齊跨開機 NVRAM 持久化（含電池健康）。
4. 使用者已於 2026-12-23 確認天氣 App 介面與定位、Photos 圖庫介面與縮圖正常；執行 ASUS Metal 跑分；單獨驗證 FaceTime，並追蹤上游 CoreLocation issue #77。
5. 保留本機 MobileActivation 橋接（`x1e-absentd`）；軟體 SecureToken / AppleKeyStore 已修正並實測（系統設定修改密碼與尋找我的 Mac 關閉/開啟認證）；依賴 SEP/OIC 的 BAA/證明、進階啟用鎖仍不完整，App Store 可能存在的顯示類問題也待排查。
