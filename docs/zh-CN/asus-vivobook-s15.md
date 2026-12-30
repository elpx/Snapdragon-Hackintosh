# ASUS Vivobook S 15 移植与 Linux-only 工作流

**简体中文** · [繁體中文](../zh-TW/asus-vivobook-s15.md) · [English](../en/asus-vivobook-s15.md)

状态日期：2026-12-23。目标机：**ASUS Vivobook S 15 S5507QAD / X1E-78-100 / 32 GB / 2880×1620 OLED / 无触摸屏 / 主动散热**。

本分支的核心优化点是：**从系统盘构造到用户态构建都不依赖额外的 Apple Silicon Mac**。本页只把在 ASUS 或 Linux 宿主上验证过的结果标为“实测”，把“已构建/宿主模拟通过”和“未移植”明确区分开。

## 1. 当前结论

<p align="center">
  <img src="../../.images/info.png" alt="ASUS Vivobook S 15 实机运行 macOS 27 的关于本机与系统信息截图" width="100%">
</p>

<p align="center">
  <sub>ASUS Vivobook S 15 实机运行 macOS 27：产品名与 Qualcomm CPU 已显示；兼容性“名称”字段暂时保留 MacBook Pro。</sub>
</p>

| 项目 | 证据等级 | 当前结论 |
| --- | :---: | --- |
| GPU Native 进桌面 | ASUS 实测 | 默认第 1 项已进入桌面，图形加速工作 |
| 32 GB 内存 | ASUS 实测 | 系统信息识别 32 GB |
| 2880×1620 OLED 与显示模式 | ASUS 实测 | 物理面板 2880×1620@120；仅保留两个模式：默认 1440×810 精确 2× HiDPI（2880×1620 backing、120 Hz）与原生 2880×1620 1×（不缩放，可能需在「系统设置 > 显示器 > 高级…」勾选「显示所有分辨率」）；非整数 1.8× 缩放 1600×900 会导致字体/字形失真，已移除，非原生 1366×768/1280×720/2560×1440/2732×1536 及此前 1920×1080/2K/4K 档位同样已移除；LaunchAgent 默认值为 `--ensure 1440 810` |
| 可见设备名称与 CPU 品牌 | ASUS 实测 | “关于本机”大标题与系统信息“芯片”已显示 ASUS Vivobook S 15 / Qualcomm Snapdragon X Elite X1E-78-100；兼容性机型为无刘海的 MacBookPro17,1 |
| 内部 NVMe p19/p20 启动 | ASUS 实测 | p19 APFS 根盘、p20 iSC；p1–p18 未移动 |
| 键盘与指针 | ASUS 实测 | GENI I²C 流修复后基础键盘与指针可用；触控板手势已手动验证正常；Fn 亮度/音量键与键盘背光已手动验证正常 |
| TimeSync / clocksyncd | ASUS 实测 | WindowServer/TimeSync 正常初始化；联网后系统时间、时区与状态栏时间正确。冷启动通过 PMK8350 `RTC_RW` 计数 + UEFI `RTCInfo` 偏移只读获取时间（缺失/非法时回退 2026-12-02 UTC 固定基准） |
| 电池健康 | ASUS 实测 | `system_profiler SPPowerDataType` 显示 `Condition: Normal`、`Maximum Capacity: 84%`、循环 54；`powerd` 可无写入错误地把 `02:battery-health` 写入易失 CHRP NVRAM 代理。跨启动持久化仍需 `IONVRAMController` |
| Wi-Fi | ASUS 实测 | 可扫描并关联 5 GHz 网络；首次启动偶有 `en0`/radio 竞态，重启后恢复。LQM 发布路径现报告 `LinkQuality : 100` |
| 音频 | ASUS 实测 | 单 WSA 总线、2× WSA884x、GPIO12 复位与 2 声道已生效；CoreAudio 默认输入/输出可见（2 通道、48 kHz），扬声器实机有声；WCD9385 MIC BIAS3 已驱动内置 DMIC 对，启动自检返回非零采样（`pk=577`，`nz=58367`） |
| 摄像头 | ASUS 实测 | OV02C10 → CSIPHY4 → CSID0 → IFE0 实机取流正常；传感器 HFLIP/VFLIP 将画面校正 180°，本地预览正向；X1E Camera CMIO 扩展已批准（`[activated enabled]`），`system_profiler SPCameraDataType` 列出 `X1E FaceTime HD Camera`（OV02C10），Photo Booth / AVFoundation 预览已于 2026-12-21 手动验证正常，`x1e-camsnap` 直采约 4 秒 ~60 帧（~15 fps，AE 正常）；FaceTime 本身尚未单独测试 |
| Photos / 壁纸设置 | ASUS 实测 | Photos Color XR GPU bundle 已从合并后的 NativeMetal/Mesa 源码带重新生成的 Photos XR 补丁重建（cdhash `06095ac6cbd0e662831dfd2cf20f1cae5351aeab`），并安装到 p19 `/Library/GPUBundles/NativeAdrenoMetalV2.bundle`；trustcache 已更新，保留旧模块并仅加入新 CDHash；WindowServer 已在 `26B8125` 加载新 bundle 且 GPU 重置为 0，用户已于 2026-12-23 确认已登录会话中的 Photos 图库界面与缩略图正常 |
| USB-C×2 / USB-A×2 / TF | 已构建 | ASUS DWC3 拓扑已实现；完整外设回归未完成。上游 USB4/雷电 4 第二阶段（隧道 NVMe、ThunderboltIP、EDID DP 交接）已合并并适配到 ASUS 两个 USB-C 口（SoC Port 0/1，`kBoardPortMask=0x3`）；`X1E_USB4=1` 可在 legacy 27.2 构建，驱动默认惰性加载（`com.x1e.driver.Usb4`，mask 0）。可选 `macos-usb4` 菜单项（`x1e-usb4=3`）以及真实 USB4 存储/DP/雷电设备尚未实机验证 |
| ASUS 风扇/EC | 未移植 | 已禁用 Yoga EC 访问，未读取 ASUS 风扇 |
| 隐私管理、定位、录屏权限 | ASUS 实测 | 移除对 `/usr/libexec/dasd` 的错误禁用后，隐私与安全性页面可直接打开，定位/录屏等权限项可管理。2026-12-23 locationd 日志显示系统级定位服务被关闭；备份 `/tmp/locationd-backup-093123` 后，向 `/var/db/locationd/Library/Preferences/ByHost/com.apple.locationd.<locationd-UUID>.plist` 写入 `LocationServicesEnabled=true` 并重启 locationd，天气从 `denied` 变为 `notDetermined` 并弹出定位授权提示。2026-12-23 10:29 已部署并验证 Apple80211 事件 15 扫描缓存修复：locationd 记录 `scanCache resultCount 25` 和 `@ClxWifi Fix ... acc 40.00`（此前为 `usableAps=0`/`nofix`）；用户已于 2026-12-23 确认天气 App 界面与定位权限正常 |
| WorkBuddy、天气等 App | 部分处理 | Photos 可启动并保持运行，用户已于 2026-12-23 确认其图库界面与缩略图正常；天气的 VFX 深度 mip 崩溃已由 TILE6_3 深度/模板 mip GPU bundle 修复，天气可启动并保持运行（探针 5 级 mip 全部通过）；天气定位方面，已开启系统级定位服务，天气现弹出 `notDetermined` 定位授权提示；Apple80211 事件 15 扫描缓存修复已构建、部署并验证（locationd 记录 `scanCache resultCount 25`、`usableAps 11`、`@ClxWifi Fix ... acc 40.00`）；用户已于 2026-12-23 确认天气 App 界面与定位权限正常；本 ASUS 镜像未安装 WorkBuddy |
| Apple Account / App Store 登录 | ASUS 实测 | 2026-12-22 交互式 Apple Account 登录成功（`LinkQuality : 100`，`apsd` 收到 APNs 推送，`akd`/`accountsd` 保存账户），并在本机启用了查找我的 Mac（`findmydeviced` 保存 FMM 账户与 token，`CP_IsActivationLockAllowed = 1`）。`k27-deny-exec` 保留已签名的本地桥接 `/usr/local/libexec/x1e-absentd` 提供 MobileActivation 状态并返回干净的本地 `com.apple.MobileActivation.ErrorDomain` 错误；这不是 SEP 绕过，App Store 登录也已验证（可能存在界面显示类 bug，待排查），依赖 SEP/OIC 的 BAA/激活锁证明仍不完整 |
| 蓝牙 | ASUS 实测 | 安装 `x1e-bluetool` 替代 `com.apple.BlueTool` 并禁用 stock `BlueTool` 后，控制器报告 `State: On` 和有效地址；`bluetoothd` 已打开 `/dev/cu.BLTH`，BLE/Classic 扫描可发现附近设备。内核固件加载和 `/dev/cu.BLTH` 在用户态修复前已正常；Broadcom 多广播 VSC `0xFD4A`/`0xFD4B`/`0xFD4D` 已转换为标准 LE 广播 HCI，`bluetoothd` 广播启动成功 |
| 睡眠/唤醒 | ASUS 实测 | 2026-12-22 已实测 s2idle：合盖进入 s2idle，开盖或 30 秒定时器可唤醒回桌面；`machdep.x1e_sleep` 达到 `count=35 aborts=0 last_reason=lid(3)`（实测 `last_ms=6302`，定时唤醒 `30010 ms`）。默认参数启用 `x1e-sleep=1` 与 `idle-psci=0`；外设唤醒尚未覆盖；2026-12-24 19:12 复测合盖 lid 休眠/唤醒 `count=2 aborts=0 last_reason=lid(3) last_ms=7052`（Bluetooth 修复后无 30 秒 ack 超时）；2026-12-27 26C60 根治复验 `count=6 aborts=0`，含一次 307.460 秒真实 Idle Sleep 由键盘唤醒，p20 进出睡眠日志干净 |
| iPhone 镜像 | 不可用 | 需要 Apple silicon 或 T2/SEP 硬件证明；软件 KeyStore 只提供 keybag/FileVault/SecureToken，不提供 SEP 签名密钥、远程会话与 Apple attestation。2026-12-24 应用通过支持性/资格/iCloud/Wi-Fi 检查（`OS_ELIGIBILITY_DOMAIN_IRON = 4`）后停在 `noCompatiblePhone`（“无法连接 iPhone”）；`sharingd` 的 `SDAKSGenerateLocalLTK` 失败，`identityservicesd`/`akd` 报 `SecKeyCreateRandomKey_ios -26275`（`CryptoTokenKit Code=-3 <sepk>`）与 `BAA failed`。开源方案要么只实现 Watch 解锁（HAO selector 57），要么需要第二台越狱 iPhone bridge、Intel x86_64 主机与关闭 SIP（Mirra） |
| 启动速度 / 失败恢复 | ASUS 实测 | 2026-12-22：`cs-native4k-skip=1` 将 p20 中 `map_and_slide_2_np pid=1` 从 27.72 s 提前到 3.28 s，launchd boot-mode 距内核 `boottime` 约 2.4 s，SSH 约在 `boottime` 后 20 s 可达；`x1e-boot-wdog=300` 武装软件 watchdog 与 SBSA GWDT，`x1e-display-ready` 在 WindowServer 稳定后解除；hold 测试（`x1e-boot-wdog=60 x1e-boot-wdog-hold=1`）经 PSCI reset 自动回到 Ubuntu。默认 `macos` 参数 997/1000 字节 |
| 外接显示 | 待验证 | USB-C DP 输出回归仍待完成 |

> [!NOTE]
> `radio request failed: -19` 是系统第一次请求开启无线电时 `en0` 还没注册的启动竞态。驱动之后仍会打印 `radio on applied` 并进入 stage 4；它不是 Wi‑Fi 硬件已损坏的证据。

**每机专属时间参数（`x1e-rtc-offset`）**：`tools/uefi-rtc-offset.py` 从本机 UEFI 变量 `RTCInfo-882f8c2b-9646-435f-8de5-f208ff80c1bd` 读取 `offset_gps`，再加 GPS→Unix 纪元常量 `315964800`；内核用 PMK8350 `RTC_RW` 计数加该偏移得到 UTC。模板里的 `1785720245` 只是第一台 ASUS（`offset_gps=1469755445`）的示例值，不能跨机器复用（另一台 ASUS 实测与其相差约 58 天）。`tools/deploy-esp.sh` 和 `tools/install-nvme-esp.sh` 安装时会自动替换为本机值（可手动运行 `python3 tools/uefi-rtc-offset.py` 查看，或传 `--rtc-offset` 覆盖）；`tools/update.py esp` 更新时保留已安装的本机值。`x1e-wifi-aj=0` 让 macOS `airportd` 管理网络；只有仅依赖 `join.txt` 的无头/实验室机器才用 `x1e-wifi-aj=2`（保留板级连接并忽略 `airportd` 的 leave 请求）。

2026-12-19 的关键启动修复：`timesync_local=0` 已让 `IOTimeSyncClockManager` 完成注册，但 `MacBookPro17,1` 的 `target-type=J293` 会被 Apple `IOgPTPPlugin` 映射到不存在的 `PMU tdev7` HID 温度传感器，导致 `IOTimeSyncgPTPManager::start` 中止。构建时清空该机型的 `TemperatureSensor` 映射后，gPTP/clocksyncd 正常注册并进入桌面；联网后 macOS 会校正日期、时区与状态栏时间。

2026-12-21 的 RTC、电池健康与文字控制台修复：`ArmDTPlatform::getGMTTimeOfDay()` 现在通过只读 PMK8350 `RTC_RW` 计数 + `x1e-rtc-offset=` 指定的 UEFI `RTCInfo` 偏移获取时间（p20 实测：APID 51，count + 1785720245 得到正确 UTC；缺失或非法时回退 2026-12-02 UTC 固定基准）。电池健康改用 `ArmDTPlatform::excludeList() = "('options')"`，让 `IODeviceTree:/options` 唯一解析为 `IODTNVRAM` 而不再被 `IOPlatformDevice` 遮蔽；`AppleSmartBatteryPack` 在同步注册前发布完整 `BatteryData`（`FullyCharged`、`Temperature`/`VirtualTemperature`、`StateOfCharge`、`FullChargeCapacity`、`AppleRawCurrentCapacity`、`InstantAmperage`、`AvgTimeToEmpty`）并设置 `BankCount=0`。ASUS 实测（KC SHA-256 `9c8cab161f1f13d0a919bb7679e23f4ce284abd9c1866d9cad191df0c4fd1e26`）：`system_profiler SPPowerDataType` 显示 `Condition: Normal`、`Maximum Capacity: 84%`（循环 54），`powerd` 可无错误写入易失 CHRP NVRAM 代理中的 `battery-health`；跨启动持久化仍需要 `IONVRAMController`。另外，XNU 补丁 `0049-x1e-vc-no-paint.patch` 与 `vc-no-paint=1` 保留 p20 日志环但跳过 framebuffer 文字绘制，避免 verbose 控制台绘制卡死；同时移除了在关中断上下文运行的 XHCI 寄存器钩子中的调试 `IOLog`。

2026-12-21 的热重启启动修复：Ubuntu 通过一次性 `BootNext` 热重启进入 macOS 时，DWC_usb3 控制器 `usb-host-tf` 偶发卡在 `AppleUSBXHCI::start`。`X1EUsbXhci` 现在在移交前执行 halt + HCRST（校验 HCRST 与 USBSTS.CNR 清零），对 `GSNPSID` 为 `0x5533` 的 DWC_usb3 核心补做 `GCTL` core soft reset，并修复轮询中断在 AppleUSBXHCI 反注册/重注册窗口提前清掉 `IMAN.IP` 的竞态；若 `start` 超时，看门狗会把控制器寄存器状态写入 p20 日志环。该构建（KC SHA-256 `3a4ad67f83aab487486369938eb53ee6869be8b2ab6725dd4fe28be2f22cf20b`）已在 ASUS 实测：Ubuntu 热重启后进入 macOS 桌面并可 SSH 登录。

2026-12-23 上游 USB4 第二阶段同步与 ASUS 适配：合并上游 `f8f8f0b`（下游 USB4 Router 发现、隧道 NVMe 块设备、ThunderboltIP E2E/2032 字节分片、EDID 驱动 DP 训练与交接、USB 存储占位）、`a8c95a6`（Wi-Fi 恢复保护）和 `fb2a5dc` 文档。ASUS DT 显示两个 USB-C 口正好对应 X1E80100 的 USB4 Port 0/1（PS8830 `0xB8C000`/`0xB9C000`、QMP `0xFD5000`/`0xFDA000`、DP0/DP1）；Port 2（`usb@a000000`、Router `0x15500000`）在 ASUS 上禁用。ASUS 的 `QcUsb4Filter8380.sys` 通过上游固件提取校验（40816 字节，SHA-256 `cd4f5929...`）。适配新增 `X1EUsb4Board.h`（`kBoardPortMask=0x3` 与板级设备名），把掩码校验限制到板级端口，允许 ASUS legacy 27.2 选择性构建，并在菜单新增 `macos-usb4` 项（`x1e-usb4=3`，955/1000 字节；默认仍为 `macos`）。`X1E_USB4=1` 构建成功（108 个 fileset 成员 / 13 个 native kext，`verify_fileset_layout PASS`）；默认与 ASUS 宏下的宿主测试均通过。已部署 KC SHA-256 `d37d86bccd19e0e81b762071b1e0997daa992bd2ed91f507829df645513293f5`、ADT `f70b0113c12cc1ce7acaad94518de05af2750054ff2b2faa477a4a5a35b1749f`、addon `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`；备份 `build/esp-backup/full-ESP-20261223-105841`、`gpt-20261223-105841.bin`、`UniXNU-20261223-105841`。默认启动验证：`com.x1e.driver.Usb4` 已加载，`X1EUsb4RawMask=0`/`AllowedMask=0`，`debug.x1e_usb4_status boot_mask=0x0`，GPU 重置 0，显示/SSH/Wi-Fi 正常；`macos-usb4` 与真实 USB4 NVMe/DP/雷电硬件仍需设备验证。NPU 方面，上游 NPU 提交在 `c0d3d98` 已全部包含且之后无新提交；ASUS CDSP 硬件/固件一致（`qccdsp8380.mbn`/`cdsp_dtbs.elf` 及 Windows `CDSP/` dsp 文件），固件路径已适配到板级目录，但运行时仍限定 27.3/26C60，当前 27.2 未启用。

2026-12-21 的上游同步：将 `sqlsec/Snapdragon-Hackintosh` 的 `c0d3d98`（新增 35 个提交）合并到本地 `dev`；据此构建的 KC SHA-256 为 `a266af62e630f558046d726c4768f0f3dff123a12ed693c97d45c829885ae1b0`，已在 ASUS 实机启动验证。本次同步带来可选的 3 端口 USB4/Thunderbolt 4 驱动（`X1E_USB4=1`，启动参数 `x1e-usb4=7`）、圆角工具，以及上游 Metal AIR 编译器 pool/pack cache/A740 blit 改动；USB4 尚未在 ASUS 实机验证。新的上游用户态 Metal 前端功能随后已从合并后的 NativeMetal/Mesa 源码重建到 ASUS Linux GPU bundle，并在 ASUS 上由 WindowServer 加载（见下方 2026-12-23 Metal bundle 记录）。

2026-12-22 s2idle 睡眠/唤醒：`0050-x1e-root-powerchangedone-override.patch` 对 `IOPMrootDomain` 强制设置 `fPCDFunctionOverride=true`，因为 `OSMemberFunctionCast` 虚函数 override 探测在 clang arm64e/ptrauth 下会折叠成相等；此前它导致 `powerChangeDone()` 与 `sleepKernel()` 从未被调用。`0051-x1e-s2idle-wake-and-parking-fixes.patch` 修复 12 CPU 越界循环（`cpu_datap()` 断言）、为停靠线程增加迁移重试与原始 SPI IPI/SEV、在轮询循环期间屏蔽并清除全部 GIC SPI 且唤醒后恢复，并在进入睡眠和唤醒时刷新 p20 日志环。默认启动参数新增 `idle-psci=0`（让 secondary CPU 以 WFI 空闲并可被 IPI 唤醒）和 `x1e-sleep=1`（999/1000 字节；CPU 安全回退项保持不启用睡眠）。ASUS 2026-12-22 实测：`machdep.x1e_sleep` 达到 `count=35 aborts=0 last_reason=lid(3) last_ms=6302 total_ms=978373 last_irq=1023`；`pmset` 与内核日志显示多次 30 秒定时器唤醒（`30010 ms`）和开盖唤醒（`6302 ms`），唤醒后 `en0` 保持在线。最终清理构建（KC SHA-256 `702c94489434fbfed03faa8a07bf07847fac0691cee904475d2a741a3cfa8e6f`）默认启用 `x1e-sleep=1` 启动，并完成一次 9.403 s 的 s2idle 循环（`count=1 aborts=0 last_reason=keyboard(4)`）。当前唤醒源为轮询的合盖开关、电源键、内置键盘/触控板以及可选的定时器（`debug.x1e_sleep_max`）；s2idle 期间 SPI 被屏蔽，因此外接 USB/DP 唤醒及外接显示回归仍待完成。开盖后立即要求解锁属于本机 Lock Screen 设置；Wi-Fi 菜单/`networksetup` 可能在 `en0` 地址正常时仍报告未关联 SSID（Apple80211 关联状态上报限制）。

2026-12-22 启动速度与失败恢复修复：`0053-x1e-cs-native4k-threads-and-skip.patch`、`0054-x1e-cs-native4k-skip-published-only.patch`（来自 UniXNU-piano k27 0067/0070）新增 `cs-native4k-skip=1`，并且只标记由该跳过路径发布的签名。p20 实测：`map_and_slide_2_np pid=1 files=83 mappings=104 enter` 从 `t=27.72 s` 提前到 `t=3.28 s`；launchd boot-mode 为 05:04:13.438，内核 `boottime` 为 21:04:11（约 2.4 s），SSH 约在 `boottime` 后 20 s 可达；p20 报告 `code-signature pre-hash skipped (cs-native4k-skip=1): 452 files, 7131 MiB not hashed (110194 4 KiB pages accepted without a hash so far)`。代价：这些文件的 4 KiB 页内容不再与 16 KiB 页签名哈希比对；code directory、cdhash 与 trust-cache 校验仍执行，移除 `cs-native4k-skip=1` 或改用 `cs-native4k-threads=6` 可恢复完整校验。为压进 997/1000 字节默认 `macos` 参数，移除了默认值已为 1 的 `x1e-wifi`、`x1e-wifi-irq`、`x1e-bt-irq`。`0052-x1e-boot-hardware-watchdog.patch` 让 `x1e-boot-wdog=<secs>` 在 `EARLY_BOOT` 同时武装原有 PSCI 定时器与 ARM SBSA GWDT（refresh `0x1C840000` / control `0x1C850000`，45 s offset），并每 5 秒由内核心跳续期；macOS 侧安装 `tools/stage1-kc/native-display/x1e-display-ready.sh` 与 `org.x1e.display-ready.plist` 到 `/usr/local/libexec` 和 `/Library/LaunchDaemons`，daemon 最多等待 30 秒让 `debug.x1e_boot_wdog` 就绪，要求 WindowServer/DPU flip 连续 5 次、每次间隔 5 秒稳定，再写 `debug.x1e_boot_wdog=0` 同时解除软件与硬件 watchdog。正常启动实测日志：`GWDT armed (offset=45 s, ...)`，随后 `GWDT disarmed` 与 `disarmed cleanly (was 300 s)`；失败测试使用 `x1e-boot-wdog=60 x1e-boot-wdog-hold=1`，日志记录 `[x1e-boot-wdog] TIMEOUT (60 s) without disarm -> flushing klog & PSCI SYSTEM_RESET`，随后自动回到 Ubuntu（`BootCurrent: 0002`、`BootOrder: 0002,0001`、无 `BootNext`）。最终干净 KC SHA-256：`7e943c7a3c46c1bd18403ea5812cbea25039d8c0c26a6b46ab619c316aee753b`。该机制覆盖 XNU `EARLY_BOOT` 之后的卡死（包括 dyld、launchd、WindowServer）；`EARLY_BOOT` 之前或固件/DarwinBoot 阶段的卡死仍依赖固件/硬件看门狗复位或回退启动项。

2026-12-22 PerfPowerServices 与快速启动音频自动拉起修复：ASUS 的 Data 卷缺少 `/Library/Preferences/com.apple.powerlogd.plist` 中的 `SMCMonitorCadence=0`，导致 `PerfPowerServices` 卡在 `PLSMCMetricsAgent getAllKeys -> SMCGetKeyFromIndex` 自旋（实测 99.6% CPU，30 秒观测时累计 CPU 时间约 12:43）。写入 `SMCMonitorCadence=0` 并重启该 job 后，30 秒平均 CPU 降至 0.067%；`tools/macos/x1e-powerlog.sh enable` 现在会对运行中的 job 执行 kickstart，`x1e-powerlog.sh guard 8 4` 实测平均 CPU 为 0.00%。快速启动时 LaunchDaemon 可能在 `X1EGopDisplay` 注册 `debug.x1e_adsp_pas` 之前运行，导致 `x1e-audio-auto.sh` 报 `unknown oid`；现在最多等待 30 秒，下一次启动已自动把音频拉到 `st=70 hal=1`（exit 0）。实测备注：尚无控制台用户登录时，`audiomxd` 可能以高 CPU 重试 `BTAudioRoutingRequest`（`No user logged in`）；自动登录/控制台会话注册后，它与 `audioaccessoryd` 同步，并在 10 秒观测窗口内降到 0% CPU，`configd` 与 `PerfPowerServices` 同期也为 0%。

2026-12-22 Apple Account 与查找我的 Mac：ASUS macOS 27.2 上交互式 Apple Account 登录成功（实测 `LinkQuality : 100`、`apsd` 收到 APNs 推送、`akd`/`accountsd` 保存账户）。`k27-deny-exec=/usr/libexec/mobileactivationd,...` 将 `mobileactivationd` 映射到已签名的本地桥接 `/usr/local/libexec/x1e-absentd`（`launchctl print system/com.apple.mobileactivationd` 显示 `state = running`、`runs = 1`、`last exit code = (never exited)`）；桥接对 `issueClientCertificateWithReferenceKey:options:completion:`、`issueDCRT`/`issueUCRT` 与证明请求返回干净的本地 `com.apple.MobileActivation.ErrorDomain` `-1` 错误，避免 NSXPC 丢弃回复。这只是本地 MobileActivation 状态桥接，不是 SEP/激活绕过；由于缺少 SEP/BAA，高级激活锁/丢失模式抹除证明仍可能不完整，查找我的 Mac 不应作为唯一防盗手段。查找我的 Mac 于 22:52:16 启用：`findmydeviced` 记录 `Enabling Find My Mac`，保存 FMM 账户与 token，并报告 `FMMCanBeEnabled returning TRUE` / `CP_IsActivationLockAllowed = 1`；之后没有禁用或移除账户记录。此前本地 `ODRecordVerifyPassword` 失败属于本机 Mac 账户认证检查，未阻止启用查找我的 Mac，也不是 Apple 服务器认证导致。App Store 登录也已验证；是否存在界面显示类 bug 仍待排查。`tools/macos/x1e-apple-account-check.command` 用于收集用户侧验证所需状态和日志。

2026-12-23 启动画面清理：`patches/efi/darwinboot-quiet-handoff.patch` 避免 DarwinBoot 正常路径的 `Print`/`DEBUG` 文本出现在 UEFI 控制台（启动参数 `x1e-dboot-log=1` 可恢复），并从 `Entry.S` 移除交接绿色条；XNU `0055-x1e-quiet-early-boot-screen.patch` 默认关闭早期 framebuffer 进度条（`x1e-early-fb-progress=1` 可开启 C 侧进度条）并保留早期崩溃画面；`X1EGopDisplay` 将启动 framebuffer 清屏从深蓝色改为黑色。ASUS 实测（DarwinBoot SHA-256 `d731b329b0180032454b8a1efe0197671f101c28872000e3ba9354e526f06658`，KC SHA-256 `ee1e66261a7263596fdd951e1898f374a9b833ff23b1b47e231611a95dc92f0d`）：启动顺序为 UniXNU 菜单 → 黑屏 → Apple 启动页，不再出现交接文字、彩色色带、蓝屏或绿色条。这是画面清理，不是启动提速（从重启到 SSH 实测约 22–26 秒，含 UniXNU 8 秒菜单超时）。保留 macOS 登录时自动恢复应用窗口时，登录过程中仍可能短暂闪出一个被恢复的应用窗口；关闭登录自动恢复可消除该闪现，本次按要求未修改。

2026-12-23 ASUS 内置 DMIC 采集修复：此前 VA macro 只采到纯零，因为 WCD9385 MIC BIAS3 供电和 SoundWire CSR 接口从未启用。`X1EAudioEngine.h` 现在会投票 `bobb1`（`vreg_bob1`）3.6 V HPM 电源，配置 LPI TX/RX SoundWire 引脚（gpio0-5），通过 `lpasscc` TX CGCR 复位（`0x06EA0000 + 0xC010`）拉起 TX macro `0x06AE0000` 与 `swr2` `0x06D30000`，在 TLMM GPIO191 上给 WCD938x 复位脉冲，执行 WCD938x `io_init` 和 1.8 V MIC BIAS3 使能序列，并补上缺失的采集 MFC（`0x6031`）模块/配置以及 VA-SWR 分频/复位和 DMIC 时钟/PGA 顺序。ASUS 2026-12-23 实测（KC SHA-256 `b38aaee9b7ecc67fd1478f1015074dc1eb3b37123cecf481461aa628e4bc171f`，ADT `552e18f857844fba8c8fd5ee26ae347bfb6b0c748978757ad277ee6730652463`）：`wcd(dev=1,id=0x1170223,err=0,bias=1,swr=0x4)`、`gs=0x3ff`、`rail=0xf`，启动自检 `mic(ok=1,rd=65/61,pk=577,mn=71,nz=58367)`，实时 `debug.x1e_audio_ctrl=2` 探测 `mic(ok=1,rd=128/120,pk=345,mn=51,nz=56372)`，`periodErr=0`，GPR 读超时为 0。

2026-12-23 上游 Metal 前端 bundle：已刷新并重建 NativeMetal `f884d7e` + 当前 `NativeMetal-x1e-v59.patch`（补齐末尾缺失的 hunk 上下文）+ `NativeMetal-x1e-compat.patch`，以及 Mesa `85fda3b` + 当前 `mesa-85fda3b-x1e-ir3.patch`。`build-bundle-linux.py` 现在在 Linux 上重新生成 AIR/PM4/frontend 源码，编译 AIR 编译池、pack cache、动态 threadgroup 特化和 A740 blit 改动并链接 bundle；Photos XR 补丁已针对新生成的前端重新生成（SHA-256 `77510bcda14448f3c557326f7edcacb9fe80399c02d910f88646f695d4d2c08d`）。已安装 Photos XR bundle cdhash `06095ac6cbd0e662831dfd2cf20f1cae5351aeab`（二进制 SHA-256 `cecf488d1f0ffa00981ffd1b61a5d85f2c45c3e13476baf824d53e96582cc294`），trustcache SHA-256 `e670211cdafbc593be9abc9e0311c65620868ace4e8a432916eb85e6455135ac`（保留旧模块并新增 CDHash）；非 XR 构建 cdhash `0f80311dafd44e07ffb8bdfaaf24b3ecde73fd9c`。ASUS `26B8125` 启动验证：WindowServer 已加载新 bundle，日志出现 `CA_FORCE_TRIPLE_BUFFERED_LATENCY set`、`nmv2-cache-init mode=dir`、`nmv2-air-cache ... cold=30`、`nmv2-pass-emit submits=1536`，且 `X1EGpuResets=0`、`X1EGpuRecoveryFailures=0`、`X1EGpuPoisoned=No`、`X1EPresentLatch timeouts=0`、`X1EDpuUnderrunCount=0`；登录窗口阶段启动检查的 GPU 重置为 0；控制台登录并启动 Photos/Safari/Codex 后，WindowServer 继续正常渲染，观察到 1 次已自愈的 GPU 抢占超时（`X1EGpuResets=1`、`X1EGpuRecoveryFailures=0`、`X1EGpuPoisoned=No`、`X1EGpuPreempt dead=1 tmo=1`、`X1EPresentLatch timeouts=0`、`X1EDpuUnderrunCount=0`），随后数分钟无崩溃、无新增重置；已登录会话中的 Photos 图库界面与缩略图已由用户于 2026-12-23 确认正常；ASUS Metal 跑分尚未写入 benchmarks.md。

2026-12-23 天气深度/模板 mip 修复：Weather 创建 16x16 四级 mip 的 `Depth32Float_Stencil8` TILE6_3 纹理时崩溃（`newTextureWithDescriptor:` 返回 nil 并报 `tiled63_depth_mips_unsupported`，随后 VFX `TexturePool.swift:62` fatal error）。`NativeMetal-x1e-weather-depth-mips.patch` 增加 TILE6_3 深度/模板 mip 布局、D32F/S8 分平面视图和逐 mip 深度附件定位，并放宽 Rust 视图校验以接受子级 D32F/X32_Stencil8 分平面视图；`build-bundle-linux.py` 现在通过 Linux Rust 工具链从源码重建 `native-metal-v2-ffi`。重新生成的 Photos XR 补丁固定前端 SHA-256 `77510bcda14448f3c557326f7edcacb9fe80399c02d910f88646f695d4d2c08d`。已部署 bundle cdhash `06095ac6cbd0e662831dfd2cf20f1cae5351aeab`（二进制 SHA-256 `cecf488d1f0ffa00981ffd1b61a5d85f2c45c3e13476baf824d53e96582cc294`），trustcache SHA-256 `e670211cdafbc593be9abc9e0311c65620868ace4e8a432916eb85e6455135ac`。首个探针（bundle cdhash `c7b3bca9050c42db7a17a31298d85eb41f9b6fec`）已验证 16x16 D32S8 mip 纹理创建、D32F/X32_Stencil8 分平面视图及合并深度+模板 mip0 渲染通道，但 mip1 子视图仍被 Rust 校验拒绝。带 Rust 修复的构建与 `06095ac` bundle 已于 02:47 部署；之后重启主机失联，最终探针及 Weather 启动验证仍待完成。 下一次启动并登录控制台后（2026-12-23 09:07），对 bundle cdhash `06095ac` 的最终探针通过全部 5 级 mip（16x16、8x8、4x4、2x2、1x1；所有命令缓冲 `rc=0`），Weather 启动并持续运行超过 2 分钟，未产生新的 DiagnosticReports 崩溃报告。Weather 仍会记录非致命的 `MTLBinaryArchive is unsupported`（-5）/ renderbox precondition 故障，与上游 main 相同。

## 2. ASUS 与上游 Yoga 的硬件差异

| 子系统 | ASUS S5507QAD | 上游 Yoga Slim 7x |
| --- | --- | --- |
| 面板 | 2880×1620，340×190 mm，无刘海、无触控；仅提供默认 1440×810 精确 2× HiDPI 与原生 2880×1620 1×（原生模式可能需勾选「显示所有分辨率」） | 2944×1840，90 Hz，有触控与刘海 |
| 键盘 | GENI `0x00B94000`，地址 `0x3A`，0B05:4543，HID report `0x36/0x37` | GENI `0x00B80000`，048D:8987，`0x32/0x33` |
| 触控板 | GENI `0x00B80000`，地址 `0x15`，093A:3016，desc reg `0x01` | 同总线，地址 `0x2C`，desc reg `0x20` |
| 触摸屏 | 本 SKU 没有，ADT 不生成节点 | Goodix 27C6:0123 |
| USB | MP `0x0A400000`（右侧 A×2）、C0 `0x0A600000`、C1 `0x0A800000`、TF `0x0A200000` | 上游三控制器表 |
| 音频 | 单 WSA 总线 `0x06B10000`；WSA884x dev2=左、dev1=右；共用低有效复位 GPIO12；2 声道 mask `0x3` | 两条 WSA 总线、4 声道 |
| 摄像头 | OV02C10 经 CCI1/i2c1 `0x36` → CSIPHY4 → 完整 CSID0 → IFE0 RDI0；无快门 GPIO99/隐私灯 GPIO110 | CSID-lite0 → IFE-lite0，有快门/LED |
| 固件目录 | `qcom/x1e80100/ASUSTeK/vivobook-s15/` | `LENOVO/83ED/` |
| 散热 | 硬件有主动风扇，但 ASUS EC 协议未移植 | Yoga EC 读取已验证 |

ADT 的 ASUS 配置位于 `tools/stage1-kernel/build_x1e_adt.py` 的 `MACHINES["asus-vivobook-s15"]`；机型宏在 `tools/stage1-kc/X1EMachineDefs.h`；构建由 `X1E_MACHINE=asus-vivobook-s15` 选择。

## Linux-only 系统盘构造

上游依赖 Mac 的真正原因是“用 Apple 安装器生成带 iSC/Preboot/Data 的磁盘”。本分支把这一步拆成可审计的 Linux 操作。以下方法已在 27.2 组件上于 ASUS 实测启动到用户态；它不是依赖未经验证的一键脚本。

### 输入与边界

需要：

- 自备且已校验的 UniversalMac IPSW；
- DVM 的 `scripts/product.py inputs` 产物；
- `apfsprogs`、`linux-apfs-rw`、QEMU 与一个能运行 `linux-apfs-rw` 的 Linux 内核；
- 只能在未挂载的镜像文件或独立 APFS/iSC 分区上操作。

不要在 Ubuntu 宿主机直接 `mount -t apfs` 后同时挂载多个卷并写入；ASUS 上的实测构建改用 QEMU 内的 `linux-apfs-rw`，并且一次只挂一个卷。

### 1. 取组件和 trustcache

```bash
cd "$WORKSPACE/xnulinux-dvm"
python3 scripts/product.py inputs

cd "$WORKSPACE/Snapdragon-Hackintosh"
tools/build-trustcache.py --ipsw "$WORKSPACE/deps/ipsw/<your>.ipsw"
```

`artifacts/27.2/` 中至少要有 `os.raw`、解密后的 SystemOS DMG、AppOS DMG 和 root hash。trustcache 必须与最终系统盘版本一致。

### 2. 主 APFS 容器

以 OS 原始容器为起点，扩到 55 GiB，并加入与 System 同组的 Data 以及 Preboot、VM、Update：

```bash
cd "$WORKSPACE"
cp --sparse=always xnulinux-dvm/artifacts/27.2/os.raw deps/work/main.apfs
truncate -s 55G deps/work/main.apfs
python3 xnulinux-dvm/scripts/apfs-add-volumes.py add deps/work/main.apfs \
  --grow-to $((55 * 1024 * 1024 * 1024)) --group-with 0 \
  Data:D Preboot:B VM:V Update:E
```

Data 卷先复制 `System/Library/Templates/Data/`，保留数值属主 `0:0`/`0:80` 和权限。之后用户、调试设置和离线组件都由 QEMU APFS 工具继续写入。

### 3. 实测可启动的 cryptex 布局

只把 SystemOS 放在 `Preboot/<BOOT_UUID>/cryptex1/current/os.dmg` 的方案在 ASUS 上失败：

```text
shared cache not found: root = system volume, path = System/Library/dyld/
ignition boot failed: 19
```

当前 ASUS 可启动布局：

1. 把解密的 `Cryptex1,SystemOS` 内容合并到 `System` 卷，让 `/System/Library/dyld/` 在 ignition 前存在。
2. 在 Preboot 建立 `Cryptexes/OS -> /`。
3. 把 `Cryptex1,AppOS` 放到 `Preboot/Cryptexes/App`。
4. 建立 `Preboot/com.apple.security.cryptexd/Cryptexes`。
5. 把旧 `Preboot/<BOOT_UUID>/cryptex1` 改名为 `cryptex1.disabled`，保留回退证据。

完成后用 `apfsck` 确认主容器无错误。该布局是 ASUS 的实测结果；换 macOS 版本后要重新核对 ignition 行为。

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

iSC GPT 分区用 2 GiB：前 1536 MiB 是容器，剩余空间包含 p20 尾部 1 MiB 的内核日志环。`apfsck` 必须返回 0。

### 5. GPT 与写入

当前 ASUS 内盘保留 p1–p18 不变，只在空闲空间新增：

- p19：Apple APFS，253 GiB；
- p20：Apple Silicon boot/iSC，2 GiB。

`sgdisk -p`、备份和 `lsblk` 三者核对一致后再写入。实际写入使用：

```bash
sudo dd if="$IMAGE" of="$TARGET_PARTITION" bs=16M \
  iflag=fullblock oflag=direct conv=fsync status=progress
```

随后运行 `sudo tools/detect-disk-layout.py /dev/nvme0n1 --write`，让 KC 的白名单、日志环 LBA 与容器 UUID 匹配真实分区。

### 6. 离线修改与 QEMU 闭环

仓库内的 QEMU APFS 工具把目标分区当作未挂载块设备处理，不依赖宿主 APFS 实现：

- `tools/qemu-apfs-inspect.sh`：只读列出/提取文件；
- `tools/qemu-apfs-install-files.py`：复制文件并保留 mode/uid/gid；
- `tools/qemu-apfs-gpu-install.sh`：安装 GPU bundle；
- `tools/qemu-apfs-seed-user.py`：创建自动登录用户，`--password` 必须显式提供；
- `tools/qemu-apfs-seed-perfpower.sh`：写入 `/Library/Preferences/com.apple.powerlogd.plist` 的 `SMCMonitorCadence=0`，关闭无 SMC 机器上会空转的 PowerLog SMC 轮询；
- `tools/apfs-repair-cloneinfo.py --repair`：修复离线写后落后的 `cloneinfo_xid`。

**硬规则：** 每次通过 QEMU/linux-apfs-rw 写 p19 后，启动 macOS 前执行：

```bash
sudo tools/apfs-repair-cloneinfo.py /dev/nvme0n1p19 --repair
```

该问题曾在第一次离线写 GPU bundle 后让系统停在 `/sbin/launchd` 之前；修复 Data 卷超级块的 `cloneinfo_xid` 后恢复。

### 7. QEMU 能验证什么、不能验证什么

用 QEMU + AAVMF 以只读方式接入真实 ESP，可以验证：

- `UniXNU.efi` 读取菜单 TOML；
- `DarwinBoot.efi` 校验命令行并加载 KC/ADT/trustcache/addon；
- `ExitBootServices` 与 hand-off 到内核。

QEMU `virt` 没有 ASUS 的 GIC/DWC3/SMMU/显示控制器，所以不能替代真机的 APFS、用户态、GPU、Wi‑Fi、音频和摄像头验证。

## Linux 编译链：为什么不需要 Mac

### DVM 与 XNU/KC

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

ASUS 的 aarch64 Ubuntu 使用 DVM 原生 `toolchains/linux-aarch64`；EDK2 `GenFw` 也按本机 aarch64 架构重建。

### GPU 插件

- `tools/build-xnucpu-metal-linux.py`：用 LLVM 21 与 cctools 构建 `XnuCpuMetal.bundle` 的 arm64/arm64e slice，并为 arm64e Objective-C 元数据生成链接桩。
- `tools/stage4-native-metal/build-bundle-linux.py`：从合并后的 NativeMetal 源码树重新生成 AIR/PM4/frontend 源码，通过 `deps/native-metal/tooling` 的 cargo + `llvm-objcopy` PAC 重命名重建 arm64e `native-metal-v2-ffi` Rust 静态库，用 Linux clang 编译 C/C++/ObjC++ 单元并通过 `link-bundle-linux.py` 链接 `NativeAdrenoMetalV2`。`--photos-xr` 时应用针对新前端（SHA-256 `77510bcda14448f3c557326f7edcacb9fe80399c02d910f88646f695d4d2c08d`）重新生成、适配 ASUS `&BGA/&RhA` 表面路径的 Photos Color XR 补丁，并在 `26B8125`/`26C60` 对系统照片和 WindowServer 启用 XR 表面。
- `tools/stage4-native-metal/link-bundle-linux.py`：用 cctools、Mesa 静态库和精确符号桩链接 `NativeAdrenoMetalV2.bundle`，再刷新 ad-hoc CodeDirectory。
- `tools/add-gpu-bundle-trustcache.py`：把 bundle 中所有 Mach-O slice 的 CDHash 加入 KC trustcache 的本地模块。

### 音频、Wi-Fi 与相机

- **上游同步基线**：`sqlsec/Snapdragon-Hackintosh` 的 `c0d3d98`（35 个新提交已合并到本地 `dev`；ASUS 启动验证 KC SHA-256 `a266af62e630f558046d726c4768f0f3dff123a12ed693c97d45c829885ae1b0`）。本 fork 沿用其 HID 锁序修复、Metal 前端提交/回调修复、Adreno CP 修复、电池/SMC 脚本、可选的 3 端口 USB4/Thunderbolt 4 驱动（`X1E_USB4=1`、启动参数 `x1e-usb4=7`）、圆角工具以及 Metal AIR 编译器 pool/pack cache/A740 blit 改动；USB4 尚未在 ASUS 实机验证；新的上游 Metal 前端功能已于 2026-12-23 重建进 ASUS GPU bundle 并由 WindowServer 加载（见下方 Metal bundle 条目）。音频、显示和相机则保留上游实现，同时把 ASUS 的硬件差异隔离在机器配置宏中，避免维护一份分叉协议栈。
- **已按 ASUS 适配并纳入 KC 的模块**：`X1ECamera` 使用 OV02C10、CSIPHY4、完整 CSID0→IFE0 路径、单个 2.8 V 供电轨，并移除 Yoga 的机械快门/LED 假设；ASUS 模组相对 Yoga 旋转 180°，驱动在传感器内同时启用 HFLIP/VFLIP（`XWin=2/YWin=2/0x3820=0xB0`），因此预览、CMIO 与 AVFoundation 共用正确方向且 Bayer 相位不变。宿主测试在 Yoga 与 ASUS 配置下均为 `30/30 passed`。相机作为最后一个 native fileset；地址由确定性槽位分配器决定，不再要求与历史构建逐地址一致。默认 GPU 启动项启用 `x1e-camera=3`，CPU 回退项不启用相机，保留安全恢复入口。
- **已移植的 Photos/壁纸兼容层**：上游 Photos Color XR 补丁已针对合并后源码生成的 ASUS 前端重新生成，并在 Linux 重建为独立 GPU bundle（Photos XR cdhash `06095ac6cbd0e662831dfd2cf20f1cae5351aeab`），安装到 p19 `/Library/GPUBundles/NativeAdrenoMetalV2.bundle`；trustcache 已更新，保留旧模块并仅加入新 CDHash。当前 `26B8125` 与上游 `26C60` 都会启用受限 XR 路径，其他系统构建自动回退原路径。WindowServer 已在启动时加载该 bundle 且 GPU 重置为 0；用户已于 2026-12-23 确认已登录会话中的 Photos 图库界面与缩略图正常。
- **暂缓引入的上游项 / 27.3 构建状态**：Hexagon NPU/CDSP 运行时仍仅适用于上游 `26C60`/27.3（`X1ECdspService.cpp` 校验 26C60 内核 banner/IOSurfaceRoot 布局，脚本要求 build 26C60），因此未在当前 27.2 `26B8125` KC 中启用。2026-12-23 已在 Ubuntu 上用已校验的 `27.3 26C60` vma2 kernelcache 与 trust cache 离线构建 ASUS 27.3 配置（`X1E_KC_PROFILE=26C60 X1E_USB4=1 X1E_MACOS_BUILD=custom`）：`verify_26c60.py --usb4-u1` 通过，108 个 fileset 成员 / 13 个 native kext，包含 `com.x1e.driver.CdspNpu` 与 `com.x1e.driver.Usb4`，NPU 宿主测试通过。构建产物（尚未上机启动）：KC SHA-256 `af000668e0cbc3222775fef7bc645aaf620b0cad4426a22640458ba0bb99b773`，ADT `4d93a2c9f005ffcec9dfed0af7a5c905bfd66071824cde57fac634cdc12ff11d`，addon `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache `07dc863a7772b4d6ece412f40fc90fd337ae45de2f862316f1e588839846e0ee`（4 模块；原始 Apple 3 模块 SHA-256 `469a677af33f5b970768fa6e09a3da27a6eb81e2ab502268deefbf34c8afd971`）；`X1E_MACOS_BUILD=custom` 跳过仅适用于 Yoga 的 `kc-x1e-26C60-menubar.trustcache` 负载。合入上游 `febb885` 到 `dev`（`7416870`，后续 `2c9d023`）后以相同参数重新构建，`verify_26c60.py --usb4-u1` 再次通过（108 个 fileset 成员 / 13 个 native kext；包含 `CdspNpu`/`Usb4`；`osrelease=27.3.0`、KPI `27.3.0`、94 个 Apple UUID 一致），CDSP/proxy、`test_typec_dp`（默认与 ASUS）、电池策略、CPU 拓扑、memlat、USB poll/RX、Wi-Fi quality、free-wakeup、P0 orientation（默认与 ASUS）、USB4 off/handback/R1/R3/lab、ASM NVMe 和 `test_update.py` 宿主测试全部通过。更新后的产物：KC SHA-256 `dcc04ecf5b5641bc7c0bd340392ab3a073bff52ce03edad44aa7693a269f48fa`，ADT `53da9dc2d738db754c80c3d94596f2e333887788c51901fea25a62089a200aa8`，addon `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache `07dc863a7772b4d6ece412f40fc90fd337ae45de2f862316f1e588839846e0ee`。27.3 实际启动、27.3 系统盘重建、NPU 运行时/固件部署及 ASUS CDSP `dsp/` 文件仍待完成；`archive/27.2-26B8125` 未改动。`kDspSearchDirs` 中相邻字符串字面量已加括号以满足 Clang 21 `-Wstring-concatenation`。26C60 实验内核配置和只适用于 Yoga 面板的 Dynamic Island/90 Hz 代码也暂缓。上游 `0047-dev-no-assertions` 在 ASUS 上两次进入 launchd 阶段后停滞，补丁保留在仓库中但默认不启用，需单独回归后再决定。
- `tools/stage5-wifi/build-supplicant-macos.sh`：在 Linux 交叉编译 macOS arm64 `wpa_supplicant`，并随 addon 提供离线安装脚本。
- `tools/stage1-kc/native-audio/hal/build-hal-linux.sh`：在 Linux 构建 universal `arm64 + arm64e` 的 `X1EAudio.driver`，并生成带 `Info.plist`/`CodeResources` 专用槽的 ad-hoc CodeDirectory。
- `tools/stage5-camera/build-macos.sh` 与 `cmio/build.sh`：在 Linux 交叉编译相机工具、查看器和 CMIO 扩展。
- 目标 macOS 内的 `codesign` 仅用于本机 ad-hoc 签名和系统扩展激活；不需要第二台 Mac。

音频 HAL 的 Linux 交叉构建已补上 `arm64e` slice，并修正了尾页哈希规则：XNU 与 Apple `codesign` 对最后一个不足一页的页只校验 `codeLimit` 以内的实际字节，不会先补零。实机已确认扬声器、内置麦克风非零采集、摄像头本地取流和 180° 方向校正；重建后的 Photos XR bundle 已在 `26B8125` 由 WindowServer 加载，用户已于 2026-12-23 确认已登录会话中的 Photos 图库界面与缩略图正常。

## KC 布局与结构校验

macOS 不要求 `com.x1e.driver.*` 固定在某一组历史地址。firmware、XNU fileset
加载器和 `OSKext` 都读取每个 `LC_FILESET_ENTRY`、子 Mach-O 与 `kmod_info`
中的实际地址；旧地址只能作为启动快照指纹，不能作为源码约束。

无 Mac 构建链使用 `tools/stage1-kc/kc_build_x1e.py` 中的确定性槽位分配：

- `__TEXT_EXEC` 使用 256 KiB 粒度槽位，供代码体积变化使用；
- `__TEXT` 使用 16 KiB 粒度槽位；数据段按实际大小装入剩余空洞；
- 同一槽位内的编译变化不会推动后续 native kext；跨越槽位边界时由打包器自动重排；
- 源码中的布局 NOP、填充数组和靠日志字符串凑长度的做法不应再引入。

每次构建都会自动运行 `tools/stage1-kc/verify_fileset_layout.py`，并强制核对：

1. 顶层段与所有 fileset 子段不重叠、文件映射一致且位于可承载的顶层段内；
2. 每个 `LC_FILESET_ENTRY` 的 VA/file offset、Mach-O 类型与声明一致；
3. `kmod_info.address/size`、预链接加载地址及 native `start/stop` 指针有效；
4. 所有 chained fixup 目标位于真实 fileset 段，`__DATA`/`__DATA_CONST` 中没有未重绑定的集合内绝对地址；
5. 产物通过校验后才允许替换 ESP。

2026-12-19 的回归对照实际改动了两轮 `X1EGopDisplay` 代码体积：诊断探针使其
`__TEXT` 从 `0xf3c0` 增至 `0xf3e0`，恢复完整 R1 诊断后进一步增长到 `0xf5a0`，
`__TEXT_EXEC` 增长到 `0x848f0`；每次其余 11 个 native kext 的入口地址都保持不变，
没有新增 NOP、填充数组或调整日志长度。

仍应在写入前保留最后一份可进入 GPU Native 桌面的 KC/ADT/trustcache，并把备份放在
Linux 文件系统；这用于故障恢复，不是要求新旧构建地址逐字节相同。

## 安全边界与备份

| 范围 | 规则 |
| --- | --- |
| p1–p18 | Windows、Ubuntu、保留分区和原 ESP：不移动、不改写 |
| p19 | 仅 macOS APFS；写前确认 `detect-disk-layout.py` 区间 |
| p20 | 仅 iSC/日志环；尾部 512 KiB 为内核日志环 |
| ESP | 只新增/更新 `EFI/UniXNU/`；不覆盖 `EFI/ubuntu`、`EFI/Microsoft` |
| UEFI | 保留现有启动项；测试通过一次性 `BootNext` 启动 |
| 固件分区 | 永不写入 |
| `config/machine.env` | 不入库、不外传 |

备份放 Linux 文件系统，不要塞进空间紧张的 ESP。离线写 APFS 后，备份 Data 卷超级块和关键块，再执行 `cloneinfo` 修复。

## ASUS 本机 Ubuntu 工作流

### 分工

| 阶段 | 执行位置 |
| --- | --- |
| 开发与原生构建 | ASUS Ubuntu：aarch64 原生工具链、KC/ADT/bootloader、用户态组件和 QEMU 离线检查 |
| 磁盘与部署 | ASUS Ubuntu：ESP/p19/p20 写入、备份、回退和一次性 `BootNext` |
| 真机验证 | ASUS macOS：桌面功能、显示/输入/Wi‑Fi/音频/相机以及系统日志与崩溃报告 |
| 日志分析 | ASUS Ubuntu：p20 日志环与离线 APFS 文件的检查和修复 |

所有工作都在同一台 ASUS 的 Ubuntu 与 macOS 之间切换完成，不需要第二台 Linux 或 Mac 主机。

### 推荐闭环

1. 直接在 ASUS Ubuntu 的本地 fork 工作区修改和检查源码。
2. 在 ASUS Ubuntu 执行 aarch64 原生构建、相关宿主测试和 QEMU 离线装载链验证。
3. 写盘前把 ESP、KC/ADT/trustcache 和关键块备份到 Ubuntu 文件系统；只更新 `EFI/UniXNU/` 并设置一次性 `BootNext`。
4. 重启 ASUS 进入 macOS，完成桌面和硬件验证。
5. 重启回 ASUS Ubuntu，从 p20 提取上一轮内核日志环，再从 APFS 提取 DiagnosticReports 和系统偏好，继续分析。
6. 每个实验至少记录：提交、启动项、KC/ADT/trustcache SHA-256、p20 日志摘要、复现步骤和回退版本。

### 可复现性

仓库中的代码、文档、提交历史和脱敏日志摘要构成可复现的权威状态。每台机器都在自己的 Ubuntu 中生成 `config/machine.env`，不要提交或传播密码、私钥、IP、`machine.env`、固件或 IPSW。

2026-12-24 软件 SecureToken / AppleKeyStore 与本地认证修复：原生 `com.x1e.driver.KeyStore`（`tools/stage1-kc/native-keystore/X1EKeyStoreStandIn.cpp`，BSD-2-Clause-Patent，移植自 `yzddmr6/onepluspad-2pro-macos`）替换 `com.apple.driver.AppleVPKeyStore`，提供软件 `AppleKeyStore`、设备/用户 keybag、`aks_fv_*` 与 SecureToken；KC 保留 `com.apple.driver.AppleVPCredentialManager`（`acm_fastsim=1`），ADT `/defaults` 增加 `no-effaceable-storage = 1`，`com.apple.keystore.filevault` 能力移除 root 限制以便 `coreautha` 调用 `aks_fv_*`。修复了 selector 75 `fvVerify` 的 ACM `PasscodeValidated2`（type 10）凭据注册：内核传输库 `ACMKernContextAddCredentialWithScope` 的调用者掩码 `0x02000000` 被 `Cred_VerifyCallerPermissions` 拒绝（type 10 要求 bits 40..63），改为调用 `AppleCredentialManager::ACMSecContextAddCredential`（`_AddCredential` 使用 bit 59 掩码 `0x0800000000000000`），凭据 flags `0x14`（base 4 + machine-owner 0x10），属性 `0x1f5`/`0x1f6`/`0x1f7` 为 16 字节 user/token/zero keybag UUID。实测（ASUS 2026-12-24，KC 构建 `verify_fileset_layout PASS`，108 成员 / 14 原生 kext，部署备份 `build/esp-backup/full-ESP-20261224-125847`、`UniXNU-20261224-125847`、`gpt-20261224-125847.bin`）：启动时 `addCredentialToSet: Added kACMCredentialTypePasscodeValidated2(10)`，`coreauthd` `BootPolicy (satisfied: 1)` / `state: 2`；`sysadminctl -secureTokenStatus dengxl` 为 `Secure token is ENABLED`；用户确认系统设置修改密码成功、关闭查找我的 Mac 时不再出现第二次密码错误弹窗，13:00:35 日志 `FindMyMac state set as disabled, error: (null)`，13:00:38/56/58 均 `state reported as disabled`，无 `Cred_VerifyCallerPermissions denied`/`Machine ownership is required`；之后重新开启时 13:01:03 仍为 `BootPolicy (satisfied: 1)`，当前偏好保留 `FMMEnabled = 1`。早先通过直接改写 `AppleVPCredentialManager` `transportContext` bit0 的尝试启动时会卡在 Apple logo，已弃用。限制不变：无 SEP/BAA，`findmydeviced` UCRT/identity pre-check 仍经本地 `x1e-absentd` MobileActivation 桥接返回 `com.apple.MobileActivation.ErrorDomain -1`，高级激活锁/丢失模式抹除证明不完整；旧 keychain 条目可能因 keybag provider 更换丢失，保存的密码可能需重新录入。

2026-12-24 麦克风/TCC 授权弹窗修复：此前启动参数含 `amfi_get_out_of_my_way=1`，Apple AMFI 识别后会将所有二进制标记为 platform binary，而第三方应用并非 Apple 签名，`tccd` 记录 `CS_PLATFORM_BINARY set but not AppleSigned; prompt policy is Deny` 并静默拒绝麦克风/相机/屏幕录制等授权（实测微信、网易云音乐与 `iCloudNotificationAgent` 均中招），系统设置中没有对应授权行。修复方式：XNU `0017-x1e-macos27-syscalls-and-amfi-bypass.patch` 的自定义绕过参数改为独立 `x1e-amfi-bypass`，所有 `config/unixnu*.toml` 改为传 `x1e-amfi-bypass=1`，不再向 Apple AMFI 暴露原生关闭参数；本项目 XNU 层的 library-validation/mmap/exec MAC 绕过保持不变。实测（ASUS 2026-12-24，KC SHA-256 `5e9032255e56891b0b505212ff1cdfa5a1e17bee3495f6e8ed7bf1708e4172b6`，ADT `5fed1a097a989e2db959b999dc08666d0d288df35bddf8863d9076eefc45664a`，备份 `build/esp-backup/full-ESP-20261224-132222`、`UniXNU-20261224-132223`、`gpt-20261224-132222.bin`）：启动参数为 `x1e-amfi-bypass=1`，14 个 native kext 与 WindowServer/NativeMetal 正常启动；打开微信的 `tccd` 流日志中 `CS_PLATFORM_BINARY` 计数为 0，`SecStaticCodeCheckValidity` 对非 Apple 应用返回正常 `-67050`；触发 `kTCCServiceMicrophone` 请求出现 `AUTHREQ_PROMPTING` / `display_prompt: called`，无 `Policy disallows prompt`，确认麦克风权限弹窗链路恢复（日志证据，待用户在微信语音/系统设置中实测实际开关）。

2026-12-24 开机 locationd 启动 PAC 崩溃修复：此前每次开机后约 3 秒 locationd 在 `Cohort:0` 工作线程的 `_dispatch_lane_serial_drain` 中执行 `autda x16, x17` 时触发 `EXC_ARM_PAC_FAIL`（实测 2026-12-24 01:02、02:48、12:44、13:22 四次启动均产生 `locationd-*.ips`，随后 launchd 重新拉起 locationd，Wi-Fi 不受影响）。这是 iOS 27/macOS 27 的 CoreLocation 自动 cohort 启动竞态（上游公开复现与规避见 Lakr233/vphone-cli `locationd_27_0_1_startup_race`：关闭 `CoreLocation/CLAutoCohort` 可避免 PAC 失败与队列挂起）。系统卷受 SIP 保护，改用本地覆盖 `/Library/Preferences/FeatureFlags/Domain/CoreLocation.plist`：复制系统 `CoreLocation.plist` 并把 `CLAutoCohort` 设为仅 `Enabled = false`；注意不能同时保留 `Enabled` 与 `DevelopmentPhase`，否则 `init_featureflags` 报 `A flag cannot have both Enabled and DevelopmentPhase keys` 并忽略整个域文件。安装/检查/恢复由 `tools/macos/x1e-corelocation-cohorts.sh`（`disable`/`enable`/`status`）完成，修改后必须重启，因为共享内存 flag 表由 `init_featureflags` 在启动时生成（实测 root 调用 `shm_unlink` 也返回 EPERM，无法运行时热重载）。实测（ASUS 2026-12-24 15:12 启动）：`_os_feature_enabled_impl("CoreLocation","CLAutoCohort")` 返回 `0`（对照 `CLAutoPrompt` 仍为 `1`），locationd 日志记录 `#Cohorting Process intended to sign up for auto cohorting but CoreLocation/CLAutoCohort=off`，所有 silo 的 `CohortId` 均为空字符串；locationd PID 146 持续运行超过 1 分钟且没有新的 `locationd-*.ips` 崩溃报告。本次仅验证守护进程启动稳定与无崩溃，定位权限/Weather 定位结果 UI 未重新做人工确认。

2026-12-24 GPU DCVS 与 XNU PM 关机/睡眠守卫修复：cherry-pick 上游 `36ca554`（`gpu: reset DCVS downCount only when clamping to floor (Refs #82)`，修改 `X1EAdrenoGmu.cpp`/`X1EGpuDcvsPolicy.h`/`test_gpu_route2.cpp`），修复持续换页时 `downCount` 被无条件清零导致 GPU 无法从高 OPP 回落；宿主测试 `test_gpu_route2: ALL_PASSED`。按上游 PR #92 改写 `0050-x1e-root-powerchangedone-override.patch` 并新增 `0057-x1e-pm-ptrauth-and-clamshell-guards.patch`：`IOService::PMinit` 在无 `__builtin_load_member_function_pointer` 且启用 ptrauth member-function discrimination 时直接设置 `fPCDFunctionOverride = true`，`notifySystemShutdown` 不再因 thunk 比较跳过驱动的 `systemWillShutdown()` 回调，`evaluatePolicy` 在合盖已重新打开后跳过滞后的 `kIOPMSleepReasonClamshell` 请求；`prepare-tree.sh` 55 个补丁应用成功并编译通过。2026-12-24 17:29 构建、17:34 部署验证：KC SHA-256 `6b621c4c4ff26dbdb3e3a567e3e427d2ca00a5fda4ac18a409fe6657764523f4`，ADT `367039e2fe876180c32cc10f191e06fe3e57f1fbfca98eeafb33f150e8b3c8c1`，addon `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache `88adffbf47505a41d697586fd488c5b4005894887fac9fe90445223ddbe85209`；`verify_fileset_layout PASS`（108 members / 14 native kexts / 476201 chained pointers），27.3/26C60 校验通过（osrelease 27.3.0、KPI 27.3.0、APFS 3288.60.11、IOSurface 403.1.3、444 segments、93 Apple kext UUIDs match）。备份 `build/esp-backup/full-ESP-20261224-173349`、`UniXNU-20261224-173350`、`gpt-20261224-173349.bin`、`efibootmgr-20261224-173349.txt`，部署日志 `build/26C60/deploy-20261224-173349.log`；仅设置一次性 `BootNext=0003`，`BootOrder` 保持 `0002,0003,0001`。17:34/17:37 两次 ASUS 启动均加载 14 个 native kext、无新崩溃报告，locationd 仍 `CLAutoCohort=off`。遗留：17:35 关机仍生成 `shutdown_stall_2026-12-24-173535_MacBook-Pro.shutdownStall`（launchd `system_override` 等待栈与旧版一致），需继续定位；GPU 降频/功耗与睡眠唤醒效果待用户实测。

2026-12-24 NativeMetal `targetDeviceArchitecture` / OpenGL mipmap GPU bundle 修复：在 64e7 前端与 Photos XR 补丁之后对生成前端应用 `NativeMetal-x1e-gl-mipmap-targetinfo.patch`，重建 `NativeAdrenoMetalV2.bundle`（cdhash `a95e4169dc64a413cff9187e91daccefdebb2b18`，二进制 SHA-256 `3cc9253195991eafa562af7e134dff22dca231b130242e6389cb1e135f3e9649`，17679632 bytes；已确认包含 `targetDeviceArchitecture`/`nm_v2_target_device_architecture`，OpenGL `canGenerateMipmapLevels` 改走 blit encoder）。Trustcache 由 4 模块 451772 bytes 增至 5 模块 451824 bytes（仅新增 owner module 1 个 CDHash，旧模块保留），SHA-256 `e5b187c6f53a8c901e14ac58f93925692d878fbf6db27c63e567018ba76239ef`。安装前导出旧 bundle 备份到 `build/efi/apfs-backups/20261224-183924/NativeAdrenoMetalV2.bundle.before-glmipmap.tar`（sha256 `0ef30cea855aae55c549285d9a485d284474e544cded8a928fc0fb53f109e2a0`），通过 `qemu-apfs-gpu-install.sh --image /dev/nvme0n1p19` 安装到 Data 卷并运行 `apfs-repair-cloneinfo.py --repair`（superblock 备份 `build/efi/apfs-backups/20261224-183958/p1-data-vsb-block14393365.bin`），然后 `deploy-esp.sh --kc-profile 26C60` 更新 ESP（自动备份 `UniXNU-20261224-184014`，BootNext=0003，BootOrder 仍 `0002,0003,0001`）。2026-12-24 18:41 ASUS 启动验证：14 个 native kext、安装文件 SHA-256/cdhash 一致，WindowServer 日志加载新 bundle（`nmv2-cache-init`/`nmv2-air-cache`/`nmv2-pass-emit`），无新 `MTLAssetUpgraderD`/crash report，`X1EPresentLatch timeouts=0`、`X1ESurfFence hits=1149 misses=3`、`X1EGpuResets=0`。同日 18:36 睡眠唤醒实测新 KC：`machdep.x1e_sleep` 为 `enable=1 count=1 aborts=0 last_reason=keyboard(4) last_ms=3351034 total_ms=3351034 last_irq=1023`，约 56 分钟后键盘唤醒正常且无新崩溃；合盖 lid 唤醒已于 19:12 实测（见下方 Bluetooth/盒盖音频条目），GPU 降频/续航与重启耗时待用户回归。

2026-12-24 盒盖后约 30 秒无声与 Bluetooth stock BlueTool 抢占修复：用户报告合盖再开盖后暂时无声，之后自行恢复。实测原因并非音频通路：原版 `/usr/sbin/BlueTool`（`com.apple.BlueTool`）与 `org.x1e.bluetool` 同时运行，原版抢占了 `com.apple.BlueTool` Mach 服务，`x1e-bluetool` 记录 `listener failed to activate: xpc_error=[1: Operation not permitted]`；原版 BlueTool 找不到平台/芯片固件组合返回 `result 10`，蓝牙停在 `State: Off` / `Address: NULL` / `Firmware: v0`。`audioaccessoryd` 主线程阻塞在 `IOBluetoothCoreBluetoothCoordinator` 初始化信号量，无法在 30 秒内确认睡眠通知（`pmset`: `Kernel Client Acks ... [audioaccessoryd timed out(30000 ms)] [audioaccessoryd timed out(30000 ms)]`），内核 `PMRD` 需等 30 秒超时才能完成睡眠取消/唤醒，导致 `coreaudiod` 在开盖后一直处于 `DarkWakeSilenceBuffers`，约 28-30 秒后才恢复 FullWake。修复：执行 `launchctl disable system/com.apple.BlueTool` 并 bootout 原版 BlueTool，重启 `org.x1e.bluetool` 与 `system/com.apple.bluetoothd`；`tools/update.py` 在真实 Darwin `/` 安装/选中 bluetool 组件时已自动执行这些步骤。19:00-19:12 实测：`x1e-bluetool` 的 boot/init 脚本 `result=0`；蓝牙 `State: On`、`Address: 8E:AA:B4:ED:00:03`、`Firmware Version: v252 c0`，识别到 AirPods Pro；`audioaccessoryd` 主线程恢复正常 runloop；19:12:04 `Clamshell Sleep` 进入睡眠，`PM Client Acks` 只有 `com.apple.bluetooth.sleep is slow(1524 ms)`，无 `audioaccessoryd timed out`；19:12:12 由 `x1e.lid` 唤醒（`WakeTime: 0.008 sec`），`coreaudiod` 在 19:12:12.967 回到 `FullWake`，`machdep.x1e_sleep` 为 `enable=1 count=2 aborts=0 last_reason=lid(3) last_ms=7052 total_ms=120191`；19:12:20 NeteaseMusic `AudioDeviceStart (err 0)`，用户确认开盖后声音恢复。持久化已写入 `/var/db/com.apple.xpc.launchd/disabled.plist`（`com.apple.BlueTool => true`、`org.x1e.bluetool => false`）；重启后蓝牙保持 On 已确认（见下方 20:24 重启复验），多次合盖/开盖及使用 AirPods 播放待回归。

2026-12-24 27.3/26C60 `X1ECamera` 漏编与微信视频通话相机修复：在 X1E Camera 扩展启用并弹出相机权限后，微信仍无法打开摄像头；CMIO 扩展日志 `debug.x1e_camera_next unavailable: No such file or directory`，微信 `CMIODeviceStartStream Error: 2`，且 `kmutil showloaded` 只有 14 个 native kext、没有 `com.x1e.driver.Camera`，`debug.x1e_camera*` sysctl 缺失。根因是当前 27.3/26C60 KC 重建时未设置 `X1E_CAMERA_LINUX`，`build-kc-x1e.sh` 因此跳过了 `X1ECamera` 的 OV02C10/CSIPHY 规格生成、编译与 fileset 嵌入。修复：在 Ubuntu 上以 `X1E_CAMERA_LINUX=/home/dengxl/workspace/linux-v7.3.8 X1E_KC_PROFILE=26C60 X1E_USB4=1 X1E_MACOS_BUILD=custom JOBS=12 bash tools/stage1-kc/build-kc-x1e.sh` 重建（日志 `build/26C60/build-26C60-camera.log`），`verify_fileset_layout PASS` 109 members / 15 native kexts / 476588 chained pointers；KC SHA-256 `8bdc94075f5fe9f739f7042bd49c83f608e7c61e92defc2918aa81c7c3f9bb5a`，ADT `92a6cfc08b430639eb85d91071b05fc4ceb352c400ff235db59f8b68b0dd5568`，gpuaddon 仍 `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache 仍 `e5b187c6f53a8c901e14ac58f93925692d878fbf6db27c63e567018ba76239ef`。部署前备份 `build/esp-backup/full-ESP-20261224-202347`、`UniXNU-20261224-202348`、`gpt-20261224-202347.bin`、`efibootmgr-20261224-202347.txt`，`deploy-esp.sh --kc-profile 26C60 --esp /boot/efi`（日志 `build/26C60/deploy-20261224-202348.log`），一次性 `BootNext=0003`，`BootOrder` 保持 `0002,0003,0001`。2026-12-24 20:24-20:28 启动验证：15 个 native kext 含 `com.x1e.driver.Camera`，`debug.x1e_camera_status` 为 `allowed=3 level=4 result=0 opts=0 stream=0/0 seq=175`，X1E Camera 扩展 `activated enabled` 且设备列出；微信获批相机权限后视频通话可正常打开摄像头（用户确认）。内核流日志 `kernel fps=15.05`、扩展 `76 frames in 5 s`、`late=0 rearm=0 gap=69 ms`；用户反馈画面略卡，列为后续帧率/ISP/CMIO 管线优化项。同次重启也确认 Bluetooth/BlueTool 修复持久化：`State: On`、`Address: 8E:AA:B4:ED:00:03`、`Firmware: v252 c0`，`x1e-bluetool` boot/init `result=0`，stock `com.apple.BlueTool` 仍 disabled。
2026-12-24 锁屏唤醒 Wi-Fi 自动加入延迟修复：空闲睡眠后约 22:29:44 键盘唤醒，锁屏状态约 12 秒内 Wi-Fi 仍未连接，直到 22:29:56 解锁后约 4 秒才自动关联 B0514。唤醒时 `airportd` 立即发出 `power set 1` 并排队自动加入扫描，而同一时刻 `X1EWifi` 固件恢复（`CRASH_FLUSH`）尚未完成；首次 WMI 扫描返回 `-108 (ESHUTDOWN)` 并触发 mac80211 `Hardware restart`。恢复完成时屏幕已经解锁，macOS 取消唤醒自动加入（`Wake triggers after screen is unlocked` / `DeviceAlreadyUnlocked`），改由后续 `power_on` 自动加入。修复：`tools/stage1-kc/native-wifi/X1EApple80211.cpp` 在 `kPower(on)` 时调用 `nw_wifi_defer_scan(1200)`；`nw_mainline.c`（新增 `patches/drivers/Ath12kWifi-wake-scan-settle.patch`，由 `tools/stage5-wifi/prepare-ath12k.sh` 在 overlay 后应用）在 `ui_defer_scan_until_ms` 窗口内保留待发 `NW_CONTROL_SCAN_REQUEST`，并通过 `nw_mainline_next_wait_ms()` 在窗口结束时唤醒 worker。全量重编 Ath12kWifi 对象 `compiled 128/128 units, 0 failed`；KC 构建日志 `build/26C60/build-26C60-wifi-wake2.log`（`verify_fileset_layout PASS`，109 members / 15 native kexts / 476588 chained pointers）：KC SHA-256 `085c78d29dceb625973d0b62689dcf3215eb062730f135a42ff05d25d40732c0`，ADT `f1843f5dda49ddf85fcd818e7d702344e80bb2ec3ef697592f45a80189348acf`，gpuaddon 仍 `3a0b69d50ae15d6df7e642a446c9d801f34e6b7e89390186bc636ae271a6942b`，trustcache 仍 `e5b187c6f53a8c901e14ac58f93925692d878fbf6db27c63e567018ba76239ef`。备份 `build/esp-backup/full-ESP-20261224-225507`、`UniXNU-20261224-225508`、`gpt-20261224-225507.bin`、`efibootmgr-20261224-225507.txt`，部署日志 `build/26C60/deploy-20261224-225507.log`；仅设置一次性 `BootNext=0003`，`BootOrder` 保持 `0002,0003,0001`。2026-12-24 实测：`a80211: power set 1` 22:58:11.246 → `SCAN_REQUEST` 22:58:12.446（+1.200 s），23:01:24.633 → 23:01:25.834（+1.201 s）；锁屏状态（`CGSSessionScreenIsLocked=Yes`）下 B0514 于 23:01:27.198 关联完成、23:01:27.222 取得 IPv4，且无 `failed to start hw scan: -108` 或 `Hardware restart`。macOS → Ubuntu → macOS 往返重启也验证了启动自动加入（23:18:34.435 power on → 23:18:36.068 scan request → 23:18:44.698 join request → 23:18:46.885 connect done 0，15 个 native kext，Wi-Fi active）。多次 `pmset sleepnow`/Idle Sleep 尝试被既有 `machdep.x1e_sleep` park/freeze 超时中止（`last_reason=aborted(1)`），因此长睡固件重载完整路径仍需空闲/合盖真实睡眠唤醒复验。

2026-12-24 iPhone 镜像标记为不可用（SEP/T2 硬件要求）：ASUS macOS 27.3/26C60 上应用可启动，并通过 Mac 支持性、资格（`OS_ELIGIBILITY_DOMAIN_IRON = 4`）、配置描述文件、iCloud、Wi-Fi 和连续互通功能开启检查，随后立即以 `noCompatiblePhone` 结束会话，界面提示“无法连接 iPhone”。`replicatord` 无已配对设备，`sharingd` 的 `SDAKSGenerateLocalLTK` 失败（`Getting session handle failed`、`Local key generation failed`），`identityservicesd`/`akd` 创建密钥失败 `SecKeyCreateRandomKey_ios -26275`（`CryptoTokenKit Code=-3 <sepk:...>`）及 `BAA failed`，原因是本平台没有 Apple silicon/T2 Secure Enclave，`X1EKeyStoreStandIn` 仅模拟 keybag/FileVault/SecureToken，不提供 SEP 签名密钥、远程会话与 Apple 硬件 attestation。参考核对：OpenCore Legacy Patcher 明确标记 iPhone 镜像不支持（需要 T2 attestation）；UniXNU AppleKeyStoreState 与 pectin 同样不模拟 SEP；HAO-X299 的 selector 57 修复只实现了 Apple Watch 解锁；Mirra 是唯一已工作的开源 Hackintosh 路线，但要求 Intel x86_64 主机、SIP 关闭或部分关闭，并需要额外一台已越狱且 SEP 正常的 iOS 15+ iPhone 作为 bridge，无法直接用于本 arm64e Qualcomm 主机，需大幅移植。除非后续引入第二台越狱 iPhone bridge 并做系统级移植，否则按硬件限制标记为不可用；随航、接力仍单独保持待验证。

2026-12-25 ASUS 安装/更新流程纳入 PowerLog 与 AppleSMC 桩：针对 Data 卷新装/重建后重复出现的两处缺失——`/Library/Preferences/com.apple.powerlogd.plist` 缺少 `SMCMonitorCadence=0` 导致 `PerfPowerServices` 在 `PLSMCMetricsAgent getAllKeys -> SMCGetKeyFromIndex` 自旋，以及缺少 `com.x1e.smc-enable.plist` 导致 `debug.x1e_smc=0`、`powerd` 无法下发 80/75 限充——`tools/update.py macos` 新增 `smc-boot`、`smc-enable-plist`、`powerlog-script` 组件，并在真实 Darwin `/` 执行后自动加载 `com.x1e.smc-enable`、写入 `SMCMonitorCadence=0` 且重启运行中的 `PerfPowerServices`；三语 `install.md` 补充离线安装需运行 `qemu-apfs-seed-perfpower.sh` 并安装两个 SMC 文件。验证：`tools/test_update.py` 新增 PowerLog/SMC helper 与组件安装/回滚测试，Linux Python 3.12 容器完整运行 `test_update: PASS`；第二台 ASUS `asus2-macos`（192.168.10.131，macOS 27.3/26C60）实测同样缺少 `SMCMonitorCadence`，修复前 `PerfPowerServices` 约 99.9% CPU，写入 0 并 `kickstart -k` 后降至 0.0%（47s 累计 1.00s CPU），`debug.x1e_tsens max=52.1C`；该机 `debug.x1e_smc=1` 已由 `com.x1e.smc-enable` 生效，但 `/usr/bin/python3` 仅为需安装 CommandLineTools 的桩，未能直接运行 `tools/update.py`。

2026-12-27 Safari 刷新页面/登录窗口灰色段条根因与修复：NativeMetal Track A 的 `T2 (0x02)` 将 WindowServer 1x 单 MRT 颜色 CLEAR pass 从 A2D clear 替换为 `DONT_CARE` + 全屏 3D RB clear draw。通过 `/Library/GPUBundles/x1e_ws_trackA_flags` 单变量运行期 A/B 实测：`63`（T2 开）复现灰条；`61`（`0x3D`，仅关闭 T2，T1/T3/T4/T5/T6 保持开启）后 Safari 刷新灰条与登录窗口同类短条均消失；`31`（仅关 T6）灰条仍在，`29`/`21`（T2 关）灰条消失，确认问题在 T2 而非 T4/T6、surface_fence 或 DPU 扫描同步（`X1EGpuResets=0`、`X1EPresentLatch timeouts=0`、`X1EDpuUnderrunCount=0`、`X1EDpuFlipFallbacks=0`）。修复：将 `tools/stage4-native-metal/patches/NativeMetal-x1e-v59.patch` 中 `g_x1e_trackA_flags` 的默认值及文件缺失回退值由 `63u` 改为 `61u`；在 Linux 重建 `NativeAdrenoMetalV2.bundle`（cdhash `551876576017268d0a33f64f1f487a5c95a6fda3`，二进制 SHA-256 `c403a075c987a44d8a0533d7c99331e2895b4d69e9ccc23c569471af019e133d`，17679632 bytes）并安装到 `/Library/GPUBundles/`，安装前备份旧 bundle、ESP 全量 tar、GPT 首尾各 1 MiB 与旧 trustcache（`$HOME/x1e-backups/20261227-t2fix`）。新 trustcache 已生成（`800968ab448322b42e10fdda0799990530490fc9aa9c538db5a0e4d97f4bdbb4`，6 模块 / 451876 bytes，保留全部旧模块），但运行中的 macOS 无法写 ESP（`/dev/rdisk0s1` 与 fskit 均返回只读/EIO），故 ESP 仍为旧 trustcache `e5b187c6f53a8c901e14ac58f93925692d878fbf6db27c63e567018ba76239ef`；新 bundle 在 `x1e-amfi-bypass=1` 下已正常加载（2026-12-27 15:45 启动日志 `NativeAdrenoMetalV2` 与 `nmv2-cache-init ... err=0`），重启后 `X1EGpuResets=0`、`X1EPresentLatch timeouts=0 late=0`、`X1EDpuUnderrunCount=0`、`X1EDpuFlipFallbacks=0`。已删除临时热切文件 `x1e_ws_trackA_flags` 与 `x1e_ws_gmem_mode`，使 bundle 默认 `61/9` 生效；用户确认灰条已消失。新 trustcache 暂存待下次 Ubuntu/离线 ESP 更新写入。2026-12-27 另行观察：测试期间及最终重启后偶发 Safari 视频绿屏（重新打开同一视频即恢复），与 T2 无稳定单变量对应；重启后用户报告开机时闪一下、单击后亮度变化一次，日志见自动亮度将背光从 `592/2047`（144.5 nits）升至 `682/2047`（166.6 nits）及 `loginwindow LoginTransition fadeOutSnapshotWindows`，无 GPU 重置或显示 underrun；两者均列为独立待确认项。

2026-12-27 asus2 空闲睡眠 s2idle 中止 / Wi-Fi 断开 / 疑似忘记密码根治：在 asus2（macOS 27.3/26C60，启动参数 `x1e-wifi-aj=2`、`x1e-sleep=1`、`idle-psci=0`）实测到两个独立根因。(1) XNU s2idle CPU 停靠：每次 Idle Sleep 都在进入硬件睡眠前中止；修复前 p20 日志为 `[x1e-sleep] suspend 40..47 ABORTED: cpus=0x10 (park timeout)`、`scheduler: thread x1e-sleep-park ... triggered fail-safe by spinning for at least 1000000us at fixed priority`、`PMRD: requestUserActive ... x1e.aborted`，`machdep.x1e_sleep count=47 aborts=47 last_reason=aborted(1) last_ms=0 total_ms=0`。CPU4 的 park 线程创建时 `cpu_to_processor(4)` 仍为 `PROCESSOR_NULL`，`thread_bind()` 未绑定成功，线程永远没有停靠到 CPU4。修复：新增 `patches/xnu-x1e/0058-x1e-s2idle-parking-handshake.patch` 并加入 `patches/xnu-x1e/series`：增加 `x1e_park_ready`；仅在目标 processor 已存在时创建 park 线程；park 线程等待 processor、绑定后显式 `thread_block()` 迁移，并最多以 1 ms 有界重试检查 `cpu_number()==cpu`，迁移失败绝不置 ready；进入 suspend 时先最多等 500 ms 让全部在线 secondary CPU ready（每 25 ms 唤醒/重试），再等最多 500 ms 完成停靠握手；中止路径释放并排空状态。(2) 已保存凭据与 board join 重试预算：该次启动的 airportd 记录 `EmptyKnownNetworksList` 与 `No configured known networks`，`/Library/Preferences/com.apple.wifi.known-networks.plist` 和 `System.keychain` 均无 B0514，连接只能依赖板级 `join.txt`（`x1e-wifi-aj=2`）。13:26 通过 Wi-Fi 菜单手动加入后创建了 `System.keychain` 项（`AirPort`/`B0514`，`cdat`/`mdat` 2026-12-27 05:26:09Z）及已知网络 `B0514`（`AddedAt` 2026-12-27 05:26:15Z，`AddReason WiFi Menu`）。此外 `tools/stage1-kc/native-wifi/X1EApple80211.cpp` 在 board join 仍生效且用户未接管时于 `kPower(on)` 调用 `x1e_wifi_board_join_resume()`；`tools/stage1-kc/native-wifi/X1EWifi.cpp` 增加按上电会话计数的 epoch，在电台重新上电后重置 `joinRounds`/`nextJoin`，并在站点达到 `NW_STA_UP` 时重置 `joinRounds`。因此反复睡眠/唤醒的上电循环不会再耗尽仅有 `join.txt` 机器的 6 轮 board join 预算（代码路径保证；本次实测走已保存网络路径），同时保留 `nw_wifi_defer_scan(1200)`。构建/部署：Ubuntu 执行 `X1E_CAMERA_LINUX=$HOME/workspace/linux-v7.3.8 X1E_KC_PROFILE=26C60 X1E_USB4=1 X1E_MACOS_BUILD=custom JOBS=12 bash tools/stage1-kc/build-kc-x1e.sh`（日志 `build/26C60/build-20261227-rootfix.log`）通过：`verify_fileset_layout PASS`（109 members、15 native kexts、476588 chained pointers），KC SHA-256 `9654b9cb223aec7f8cccc341308614afdfd07300b3615e744458412316fe915c`，ADT `b29535793ef8aeb9ec3a366bf1d178f92f562e5cdcfaadd6c90b66ee7edfd5b6`，trustcache 未变 `db954a440fb679b391a2d49fd6778de236b4bd48e1f80354b4ec8b94aa138852`，gpuaddon 未变 `3fea33ded5d8c849cc59f67021caf726d09b056af51b931fadca8850a20fab6b`。备份 `build/esp-backup/full-ESP-20261227-150226`、`UniXNU-20261227-150234`、`gpt-20261227-150226.dump`/`gpt-primary-20261227-150226.bin`/`gpt-backup-20261227-150226.bin`、`efibootmgr-before-20261227-150226.txt`；部署日志 `build/26C60/deploy-20261227-rootfix.log`；仅一次性 `BootNext=0003`，`BootOrder` 保持 `0000,0001`。宿主测试 `test_wifi_scan_cache_notify`、`test_wifi_driver_availability`、`test_wifi_quality` 与 `python3 tools/test_update.py` 全部通过。asus2 15:03:07 启动后实测：15 个 native kext；5 轮强制 s2idle（8、5、5、5、15 秒）加 1 次真实 `Idle Sleep`（`debug.x1e_sleep_max=0`，307.460 秒，`pmset` 为 `Entering Sleep state due to 'Idle Sleep'`，由 `x1e.keyboard` 唤醒）；最终 `machdep.x1e_sleep enable=1 count=6 aborts=0 last_reason=keyboard(4) last_ms=307460 total_ms=345470 max_s=0`。p20 采集 `build/logs/xnu-klog-20261227-rootfix-verify.txt` 含 6 对干净 `suspend ... enter`/`woke`，零 `ABORTED`/`park thread`/`fail-safe`；无新崩溃报告；`X1EGpuResets=0`、`X1EGpuPoisoned=No`；电池/蓝牙/显示正常。每次短睡眠唤醒均在 `CGSSessionScreenIsLocked=Yes` 下用已保存凭据自动加入（`a80211: power set 1` → `join request ... B0514 ... key length 11` → `event 9` → link up）。15:13:23 真实长睡唤醒时，`Hardware restart was requested` 出现在 15:13:24.498，自动加入于 15:13:23.761 开始；airportd 于 15:13:46.494 加入 B0514，15:13:46.915 `connect done: 0`，15:13:46.975 IPv4 就绪；密码解锁完成于 15:13:50.901。因此 Wi-Fi 在解锁前 4.2 秒已用保存凭据自动恢复且没有密码提示；这次长睡后的 23 秒等待来自 Wi-Fi 固件重载，而不是 XNU 停靠中止或凭据丢失。

## TurnipMetal v2（x1e-native-metal=2）ASUS 适配（2026-12-31 更新）

- **来源与用户态**：将 `iicto/Snapdragon-Hackintosh`（Yoga Slim 7x 83ED）的 TurnipMetal v2 4 环内核适配移植到 ASUS Vivobook S 15，并同步 `iicto/TurnipMetal-X1E` 2026-12-30 的 `kernel/`（`GpuDevice`/`GpuResidency`/`GpuScheduler`/`GpuSpace`/`ArmSmmu4K`，`gpu_abi.h` v2 未变）与 `X1EAdrenoRings.h`；保留 ASUS 分支的 `X1ECpuMetal` 调试日志与 `X1EAdrenoProbe` 热重启/SMR 行为。`TurnipMetal.bundle` 由 `iicto/TurnipMetal-X1E` 提交 `e4c4fac`（v1.1.0 + 2026-12-30 修复）使用 macOS 26.1 SDK 构建，并应用 `tools/turnip-metal-asus-linear-surface.patch`（`driver/Texture.mm`，SHA-256 `55c090b7493e0c6937176a1a75c122d79a1b8959f3105fd6def1f0752b591df3`）：`TurnipMetal` SHA-256 `8bb8b1171c72cb618b305f82efd73a98bc6cd86cea2be77b0c2ad82aa8823d24`，`libAdrenoCompiler.dylib` SHA-256 `3c7bcc95055775df6288e22d0d081c7b8a6cf2c9bb8d4fa847b8b05130b01748`；由 `tools/install-macos-turnip.sh` 安装到 `/Library/GPUBundles/TurnipMetal.bundle` 与 `/System/Library/Caches/TurnipMetal/libAdrenoCompiler.dylib`，与 mode 1 的 `NativeAdrenoMetalV2.bundle` 共存。旧 `1f2d396` bundle（`7343800e90d1757057f8abc25ba9249d788e5da0fc22a837d67eac3e4a4ca28d`）已弃用。
- **启动项**：`config/unixnu-asus-vivobook-s15-nvme.toml` 与 `...s15.toml` 新增 `macos-turnip`（`x1e-native-metal=2 x1e-gpu-slumber=0`，987/1000 字节；默认仍为 `macos` mode 1）。Turnip 模式显式禁用 GPU slumber（与上游 Yoga 配置一致）；slumber=1 实测出现抢占超时 recovery，slumber=0 不再出现（`debug.x1e_gpu_slumber_stats mode=0 entries=0`）。
- **ASUS 内核适配与修复**：
  1. `TurnipHwState` / `GmuBringupState` 由大块静态对象改为惰性 `new`，因为 ASUS KC 还包含 `X1ECamera`/`X1EUsb4`/`X1EKeyStore`，`__DATA` 空隙不足以容纳；同时修复首版 `IOMallocZero` 漏掉 `GpuDevice::asked_last_`/`next_id_` 与 `GpuScheduler` 三个链表尾指针导致 mode 2 首次启动卡死/过热的问题。
  2. `kc_build_x1e.py` 改为 best-fit `__DATA` 分配；`build-kc-x1e.sh` 按 `__DATA` 大小降序排列 `--native` 链接顺序，并保持 `X1ENVMeBlock` 位于 `X1EWifi` 之前（提供 `_x1e_klog_flush_now`）。
  3. 4 环 Turnip 抢占修复（ASUS 实测复现 `CP_CONTEXT_SWITCH_CNTL.STOP` 卡住导致超时/恢复；最终阈值 5 s 见第 7 条）：源环空闲时在写 STOP 前先入队 `CP_THREAD_CONTROL BOTH -> CP_SET_MARKER IFPC on -> CP_CONTEXT_SWITCH_YIELD` 并 flush（`submit` 在 armed 时对当前源环返回 `kIOReturnBusy`，STOP 置位期间不再刷新新 wptr）；触发前等待 `GPU_GMU_CX_GMU_RPMH_POWER_STATE` 为 ACTIVE；完成一次切换后下一次切换延后到后续 `look()`（200 µs watchdog），并避开未清除的 `CP_SW` 状态；100 ms 仍未完成时重写 STOP（CNTL `0 -> 0x341`）；恢复时清零 `CP_CONTEXT_SWITCH_CNTL`/`PRIV_NON_SECURE` 避免残留 STOP 级联；另修复 SMMU CB0 FSR 只把 fault 位（`0xC00001FE`）视为故障、忽略 FORMAT=2（`0x400`），消除大量假 page fault 与假 FAR。
  4. 实现 `X1ERingsOps.armWatchdog` 线程调用，并暴露 `X1ETurnipStats` / `X1ETurnipRings` IORegistry 只读遥测。
  5. **整屏花屏根因与修复（用户态）**：TurnipMetal 的 `SurfacePixels.h`/`pixelsOf()` 把带 `compressionType` 的 WindowServer `&BGA` 合成表面按 UBWC 5.0 压缩布局写入，而 ASUS `XnuDisplay` 只按线性 BGRA 读取 `&BGA`/`&b38`（`losslessBgraView()`/`losslessLinearRowBytes()`，Turnip 模式下不做 UBWC 解码；原生 mode 1 也通过 `patch-bga-linear.py` 将 `&BGA` 视为线性），旧逻辑还会把桌面 `&BGA` 误当压缩布局。`tools/turnip-metal-asus-linear-surface.patch` 在 `driver/Texture.mm::pixelsOf()` 对 `&BGA`/`&b38` plane 0 强制 `compressionType=0` 并用 `bpr/16` 归一化行距，与内核 `losslessBgraView()` 一致；新 bundle 同时包含上游 `0ca651e`（revert `5a74bac` 的 10-bit 合成器帧），匹配 ASUS 默认 `x1e-dpu-10bit=0` 的 8-bit scanout。替换旧 bundle 后整屏花屏消失（人工确认）。
  6. **窗口缩放闪烁根因与修复（内核显示同步）**：Turnip 模式下 `X1EGpuLastFence` 返回 0、`X1EGpuWaitFence` 直接成功、`X1EGpuSurfaceFence` 返回空，`XnuDisplay` 的 copy/flip 线程会在 GPU 尚未写完当前帧时就扫描/拷贝表面，实时缩放/动画出现撕裂闪烁。新增 `X1EGpuWaitSurface` platform function（`X1EAdrenoService`）→ `x1eTurnipWaitSurfaceTimeout()` → Turnip `GpuDevice::waitSurface()`，按 IOSurface 最新写入 job 的 `GpuMoment` 等待（沿用原帧预算）；`XnuDisplay::copyLoop()` 与 `captureSurfacePhase1()` 在翻转/拷贝前等待，实测窗口缩放不再闪烁（人工确认）。
  7. **长 dispatch 抢占超时**：单次不可抢占的 2 秒 dispatch（`commands.a-dispatch-of-two-seconds`）期间若有桌面帧等待，1 s `kPreemptSwitchTimeoutUs` 会触发 recovery 并跳过该命令缓冲；将 `X1EAdrenoRings.h` 的 `kPreemptSwitchTimeoutUs` 提高到 5 s（与 `GpuScheduler::tick` 的 5 s 挂起检测对齐）后该用例通过且无 reset。
- **构建与部署（asus2 Ubuntu，26C60）**：命令 `X1E_CAMERA_LINUX=$HOME/workspace/linux-v7.3.8 X1E_KC_PROFILE=26C60 X1E_USB4=1 X1E_MACOS_BUILD=custom JOBS=12 bash tools/stage1-kc/build-kc-x1e.sh`，日志 `build/26C60/build-20261231-turnip15.log`；`verify_fileset_layout: PASS (109 members, 15 native kexts, 477413 chained pointers)`。最终 KC SHA-256 `8fb16efd980abdfb5d94133b0b08f8be19e48f04b194bcd7279dfd3892404c3f`，ADT `68e405fcd11bb88f73dcd52355e5666f5e66162a7d46d7112f7a09facdaa5097`，trustcache 未变 `db954a440fb679b391a2d49fd6778de236b4bd48e1f80354b4ec8b94aa138852`，gpuaddon 未变 `3fea33ded5d8c849cc59f67021caf726d09b056af51b931fadca8850a20fab6b`。部署前有完整 ESP/GPT 备份（`build/esp-backup/full-ESP-20261231-004734`、`gpt-20261231-004734.dump`、`efibootmgr-20261231-004734.txt`、`UniXNU-20261231-004735`），部署日志 `build/26C60/deploy-20261231-004734.log`；只用一次性 `BootNext=0002`，`BootOrder` 保持 `0000,0001`。
- **实测结果（asus2，`x1e-native-metal=2 x1e-gpu-slumber=0`）**：用户人工确认整屏花屏消失、窗口缩放/拖动正常无闪烁。`metal-conformance` 363/364：仅上游 1.1.0 新增 `commands.presented-handler-after-the-commit` 少报约 0.5–1% presented 回调（实测 987–993/1000，不涉及 GPU reset/fault），`commands.a-dispatch-of-two-seconds` 通过；`metal-conformance`+`metal-bench`+`metal-rays` 三进程并发无 bench/rays 失败、`X1EGpuResets=0`、`X1ETurnipStats faults=0`、`X1EPresentLatch timeouts=0`。Geekbench 7 最终 KC：CPU 单核 2220 / 多核 16146，Metal 16004，OpenCL 11385（`X1EGpuResets=0`，无 recovery）。
- **回归与回退**：最终 KC 以默认 `macos`（`x1e-native-metal=1`，slumber 开启）冷启动正常：`X1EGpuResets=0`、`X1EGpuPreempt mode=3 active=1 dead=0 ... trig=4 comp=4 tmo=0`、`X1EPresentLatch done=126 timeouts=0`、WindowServer/Dock/Finder 正常、`pmset sleep 0` 与 `caffeinate` 运行；ESP 默认已恢复 `macos`，asus2 留在 macOS mode 1。注：用上游 1.1.0 新测例跑 mode 1 的 >1 s 单次 dispatch（`commands.a-dispatch-of-two-seconds`）会触发既有 2 环 1 s 抢占超时/`cp-watchdog` 恢复（`X1EGpuResets` 增加并 `dead=1`），旧 1.0.0 命令套件无此测例；本轮聚焦 Turnip 显示修复，未改 mode 1 2 环抢占。宿主测试 `test_gpu_adaptive_caps/app_pacing/dcvs_wave3/preempt_a6/ring_deps/route2/slumber/wait_telemetry/watchdog`、`test_iomfb_swap_compat`、`test_update.py`、`test_uefi_rtc_offset.py`、`check-bootargs-len.py`、`check-asus-env.sh` 全部通过。回退到 mode 1 只需保持 `default = "macos"`；移除 Turnip 用户态运行 `sudo tools/install-macos-turnip.sh --uninstall`（不会动 mode 1 bundle）；恢复旧 KC 使用 `build/esp-backup/` 中的 `full-ESP-*`/`UniXNU-*` 备份。

## 已知未修问题（更新于 2026-12-27）

- **开机时屏幕闪烁及单击后亮度变化（2026-12-27 用户报告，待确认）**：2026-12-27 重启后用户报告开机时会闪一下，且单击后屏幕亮度会变化一次。日志实测：`X1EBacklight` 启动发布 `raw=1024/2047`，15:45:25 首次应用 `raw=592/2047`（144.5 nits），随后在自动亮度（`DisplayBrightnessAuto=1`）下升至 15:46:14 的 `raw=682/2047`（166.6 nits）；`loginwindow` 于 15:46:06 记录 `LoginTransition fadeOutSnapshotWindows`；`X1EGpuResets=0`、`X1EPresentLatch timeouts=0 late=0`、`X1EDpuUnderrunCount=0`。需确认发生的具体阶段（Apple logo/登录窗口/锁屏/桌面）、闪屏颜色类型及单击后亮度变亮还是变暗，以判断是否属于正常登录切换/自动亮度行为或独立回归。

- **长空闲睡眠唤醒后 Wi-Fi 等待约 23 秒（2026-12-27 实测，后续优化）**：0058 CPU 停靠与 board join epoch 修复已消除 Idle Sleep 中止循环，并可从已保存凭据自动加入无需密码；但 307.460 秒真实 Idle Sleep 后 `X1EWifi` 仍需在唤醒时重载固件（唤醒后 0.77 秒出现 `Hardware restart was requested`，到扫描完成约 20 秒），B0514 在键盘唤醒约 23 秒后关联，当时仍处于锁屏（解锁前 4.2 秒），用户会在这段窗口看到 Wi-Fi 未连接。`nw_wifi_defer_scan(1200)` 的 1.2 秒窗口无法覆盖约 20 秒的固件重载。后续：在修改代码前先评估正确的 mac80211/ath12k suspend/resume（或避免重载）方案，并做宿主测试与真实空闲/合盖睡眠复验。
- **微信视频通话摄像头画面偏卡（2026-12-24 用户反馈，后续优化）**：摄像头已可正常打开；当前测得 OV02C10 流约 `15.05 fps`（5 秒 76 帧）、1280x720 BGRA、`late=0 rearm=0 gap=69 ms`，无丢帧错误。后续评估 30 fps sensor 模式、分辨率/格式转换和 CMIO/微信呈现开销。

- **iCloud 登录后部分内容加载异常（2026-12-24 用户报告，待补充具体表现）**：用户尚未指明具体 App/页面；已采集 2026-12-23 23:05 `bird` 两次崩溃（`PQLConnection _fullSync`/`BRCAccountSession` 抛 NSException 后 SIGABRT，随后新进程 `_dispatch_workloop_invoke` PAC_FAIL）与 `accountsd` Notes/CoreData 合并 `objc_msgSend` PAC_FAIL 报告；2026-12-24 启动日志中 `bird` 有 FileProvider `FP -2001/-2014`、`BRCloudDocsErrorDomain Code=10`，`brctl status` 返回 Code=141 Access denied。
- **Metal 二进制归档 / IconServices 诊断噪声**：2026-12-23 23:24–2026-12-24 00:38 共 6 份 `MTLAssetUpgraderD` SIGABRT 报告（`MTLLoader sliceIDForDevice:legacyDriverVersion:airntDriverVersion:`，与上游 issue #38 同栈），非前台应用崩溃；上游根因是 NativeMetal 未实现 `-[MTLDevice targetDeviceArchitecture]`，PR #56 的 `NativeMetal-x1e-gl-mipmap-targetinfo.patch`（含 `canGenerateMipmapLevels` 返回 NO 以修复 OpenGL mipmap abort）已收录到 `tools/stage4-native-metal/patches/`，并已接入 `build-bundle-linux.py` 在 Photos XR 前端补丁之后对生成文件应用，已于 2026-12-24 18:38-18:41 重建部署到 p19/ESP 并启动验证；`nsattributedstringagent` 的重复 `ExcUserFault` 报告为 IconServices XPC 沙箱拒绝触发的非致命诊断报告；当前启动均未复现。
- **登录时闪一下已恢复的应用窗口**：保留 macOS 应用窗口自动恢复时，登录会恢复上次运行的 13 个应用（`~/Library/Group Containers/group.com.apple.loginwindow.persistent-apps/persistantApps`），某个已恢复窗口（例如网易云音乐）可能被提前置前约 1.5 秒，随后才被 `WindowManager` 移回桌面后面。GPU 重置为 0，这是 macOS 登录/TAL 恢复顺序行为，不是启动画面补丁导致。用户选择保留应用恢复，因此问题保持未修；可选方案（隐藏启动已恢复应用或关闭登录自动恢复）均未采用。
- **调度中心小组件闪烁与液态玻璃残留**：三指上滑进入调度中心时，桌面左侧三个小组件（日历、天气、照片回忆）会一闪一闪；下滑退出后仍停留在半透明液态玻璃状态，轻点桌面触发重绘后才恢复正常。ASUS 2026-12-23 实测：GPU 重置 0、`X1EGpuPoisoned = No`、NotificationCenter/GPU 无报错；怀疑是退出 Exposé 后 `WindowManager`/SkyLight 的 backdrop 或重绘状态问题，仍待修复。
- **App Store 界面显示问题（待补充）**：ASUS 上 App Store 已验证可以登录，但可能还存在界面显示类 bug；目前缺少截图/复现描述，待进一步定位。
- **微信最小化/恢复时 Dock 动画先显示半窗（2026-12-24 用户报告，待复现/补充细节）**：用户报告微信按 `command+m` 最小化及点击 Dock 图标恢复时，“神奇/缩放”动画会先只显示微信窗口的一半，随后才显示完整动画；尚未确认“一半”指水平/垂直裁切还是半尺寸，也未确认 Dock 动画设置（神奇或缩放）及其他 App 是否复现。当前 ASUS 启动参数启用 `x1e-dpu-flip=2`、`x1e-surface-fence=1`，WindowServer 主帧经 `X1EGopDisplay` 的 `copyLoop()`/`dpuDirectFlip()` 零拷贝直翻，并在翻转前按 `X1ESurfaceFence.h` 等待表面 GPU fence；正常全屏显示表面不进入 VIG0/VIG1 缩放路径。静态判断更可能是动画首帧的窗口快照/合成帧未完整就绪（macOS 27 上其他 App 亦有 Genie 恢复残影或窗口边缘闪烁的公开报告，改 Scale 可规避），而非 OLED/DPU 硬件故障，但尚无本机日志证明具体漏等点。待录屏并确认半窗方向、Dock 设置及其他 App 对照，采集 `WindowServer`/`Dock`/`QuartzCore`/`NativeAdrenoMetalV2` 日志与 X1E GPU/显示计数，必要时对比 Apple Silicon 参考机或切换 `x1e-dpu-flip`/`x1e-surface-fence`；改动显示/GPU 路径后需按 `benchmarks.md` 记录前后测并跑 `pixel_regression` 21/21。
- **天气深度/模板 mip 修复、定位与权限（2026-12-23）**：Weather 的 VFX 崩溃（`tiled63_depth_mips_unsupported` -> `TexturePool.swift:62`）已由 `NativeMetal-x1e-weather-depth-mips.patch` 和 bundle `06095ac` 修复；无头探针全部 5 级 mip 通过（`rc=0`），Weather 启动并持续运行超过 2 分钟且无新崩溃报告。Weather 仍记录非致命的 `MTLBinaryArchive is unsupported` / renderbox precondition 故障。定位服务此前被系统级关闭（locationd 拒绝可执行文件）；备份 `/tmp/locationd-backup-093123` 后，向 `/var/db/locationd/Library/Preferences/ByHost/com.apple.locationd.<locationd-UUID>.plist` 写入 `LocationServicesEnabled=true` 并重启 locationd，Weather 从 `denied` 变为 `notDetermined`，现已弹出定位授权提示。更深的实测原因：`airportd` 的实时扫描以 `error=0` 完成并更新自身扫描缓存，`locationd` 也记录 `WifiScan, executed ... n 17/18`，但之后 `locationd` 从未收到 `com.apple.coreWLAN.notification.scanCache`，也从未执行 `WifiLoc, processScanResult`/`@WifiFlow`（初始为 `@WifiFlow aps in 0 ... usableAps 0 ... nofix`），复现上游 issue #77。上游 OPPO Pad Mini PR #13（macOS 27.3 / IO80211 26C5035r）发现 `airportd` 单独处理 Apple80211 事件 15（`SCAN_CACHE_UPDATED`），并在成功扫描且 BSS 刷新后先发事件 10 再发事件 15、且只在完成时计入扫描覆盖，从而修复 Maps/Weather。该修复已移植到 `tools/stage1-kc/native-wifi/X1EApple80211.cpp`，并把事件 15 延后 100 ms（`e6cbc57`）发送，确保 `airportd` 先读完 `kScanResult` 刷新 CoreWLAN 缓存再通知 locationd。已部署 KC SHA-256 `8a923aeccde404cd482f116515cc419c4c7f0c37cf8186727fff45ae48cf35bf`、ADT `16271623be37b02f43d135699ec7eaa42c32a3f08ecbec78ba9852b6a63884f5`，trustcache 未变 `e670211cdafbc593be9abc9e0311c65620868ace4e8a432916eb85e6455135ac`；ESP/GPT 备份 `build/esp-backup/full-ESP-20261223-102819`、`gpt-20261223-102819.bin`、`UniXNU-20261223-102820`。**ASUS 2026-12-23 10:29 实测通过**：内核环出现 `a80211: event 15 (0 bytes) -> 0`；`airportd` 记录 `_bsd_80211_event_callback: SCAN_CACHE_UPDATED/15 (en0)`；`locationd` 记录 `WifiService, event ... scanCache, resultCount, 25`、`WifiLoc, processScanResult, aps, 25`、`@WifiFlow aps in 25 cleaned 25 usableAps 11 maxAge 20.1`、`compute 11 hacc 40.0 conf 80`、`@ClxWifi Fix 1 ... acc 40.00` 和 `outcome fix`；更早一次 `resultCount 1` 的通知也给出了 `acc 60.00` fix。本次启动没有新的 `locationd` 崩溃。用户已于 2026-12-23 确认天气 App 界面与定位权限正常；用户已恢复自动加入，重启后已自动连上 B0514。
- **启动时 Wi-Fi 自动加入竞态（2026-12-23 分析）**：02:47 启动时 `X1EWifi` 已挂载 `en0` 并在 02:47:57 达到 stage=4，但 airportd 在 02:48:01/10/13 的自动加入尝试均以 `error=(37 'driver not available'), reason=DriverUnavailable` 中止；02:49:01 的 60 秒后台扫描成功（41–49 个结果）却未重新触发加入，02:58:21 的息屏重试也以 `DriverUnavailable` 中止。更早的 02:34 和 02:41 启动在 airportd 启动约 8–9 秒后成功自动加入 B0514，因此这是首次启动时自动加入/驱动就绪的时序竞争。此外 `/Library/Preferences/com.apple.wifi.known-networks.plist` 当前为 B0514 保存了 `AutoJoinDisabled => true`（airportd 在 09:05:57 记录 `Auto-join disabled state changed`），因此在 Wi-Fi 设置中重新开启“自动加入”之前，B0514 不会自动连接。
- **登录后 GPU 抢占超时自愈（2026-12-23）**：登录窗口阶段的启动检查为 `X1EGpuResets=0`；控制台登录并启动 Photos、Safari、Codex 后发生 1 次 GPU 抢占超时（`X1EGpuPreempt dead=1 tmo=1`），自愈后为 `X1EGpuResets=1`、`X1EGpuRecoveryFailures=0`、`X1EGpuPoisoned=No`；WindowServer 继续渲染，`X1EPresentLatch timeouts=0`、`X1EDpuUnderrunCount=0`，之后重置计数保持 1。这与上游 Yoga 曾出现的已自愈抢占超时属于同类现象；继续观察重建后的 Metal bundle 是否复发。

## 下一步优先级

1. 完成 USB-C×2、USB-A×2、TF 与 DP 回归，并移植 ASUS EC/风扇遥测。
2. 排查关机卡住问题，并建立 `swap_wait` 与 ASUS 性能/流畅度基线。
3. 实现 `IONVRAMController`，补齐跨启动 NVRAM 持久化（含电池健康）。
4. 用户已于 2026-12-23 确认天气 App 界面与定位、Photos 图库界面与缩略图正常；运行 ASUS Metal 跑分；单独验证 FaceTime，并跟踪上游 CoreLocation issue #77。
5. 保留本地 MobileActivation 桥接（`x1e-absentd`）；软件 SecureToken / AppleKeyStore 已修复并实测（系统设置修改密码与查找我的 Mac 关闭/开启认证）；依赖 SEP/OIC 的 BAA/证明、高级激活锁仍不完整，App Store 可能存在的显示类问题也待排查。
