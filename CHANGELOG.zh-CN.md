# Changelog

[English](CHANGELOG.md) | **简体中文**

## 0.0.7 — 2026-12-12

### 版本
- 版本号提升到 `0.0.7`。

### initrd
- 有 initrd 时，`make-boot.sh` 默认存成 KSHMLZ41 流：32 字节头、1 MiB LZ4
  block，并同时校验头、每个 block 和整图 CRC32。
- runtime 在 packed payload 之后分配临时窗口解压，避开 `0xA7000000` 起的
  16 MiB boot 区域；原始镜像上限 256 MiB、单 block 上限 8 MiB。解压失败会
  退回按声明的原始大小扫描。
- 打包器把 initrd 条目按 64 KiB 对齐；`--no-compress-initrd` 保留旧的原始
  存放方式。

### 壁纸
- 新增 `--wallpaper`，把 baseline JPEG 作为名为 `wallpaper` 的 manifest Blob
  附加；Atlas 菜单在显示 scratch 区解码成 ARGB8888，没有该条目时继续使用
  程序化渐变。
- `--wallpaper` 可重复：多出的图片存成 `wallpaper-2`……，runtime 每次启动
  随机挑一张。打包器最多接受 46 张（带 initrd 时 45 张），以不超过 manifest
  的 50 条目上限；超出时给出明确报错。
- 新增 `tools/gen_atlas_wallpaper.py`，用于裁剪、缩放、暗角并编码
  2400×1600 baseline JPEG。
- UI scratch 区改为按实际 cacheability 映射，不再一律 non-cacheable。

### 测试与文档
- 增加单张/多张壁纸条目和非 JPEG 拒绝的打包器测试。
- 补充 initrd 容器、壁纸路径和新构建参数的文档。

## 0.0.6 — 2026-11-09

### 版本
- 版本号提升到 `0.0.6`。

### 修复
- Atlas 主页的“上次启动”改为按已保存索引解析，不再一直显示 `—`。
- 完整 SDAM 记录损坏时独立读取快捷槽，保留上次启动索引；语言与延迟回退默认值。
- Atlas 在 NVM 加载完成后同步环境，首屏即可显示上次启动项。

### 性能
- sheng 上从菜单确认到系统的交接时间从 30–40 秒降到 Android 约 13 秒、
  Linux 约 11 秒。做法是缓存 PMIC SDAM 记录与 SPMI 控制器、把上次启动项写
  到偏移 `0x70` 的 4 字节快捷槽、只在语言/延迟变化时写完整 `KSET` 记录、
  选择未变时跳过写入，并去掉写后回读校验。
- 切换到不同条目仍会多约 6 秒的 SDAM 写；再次启动同一系统不会。

## 0.0.5 — 2026-11-07

0.0.5 是第一个基于 Atlas UI 的版本。旧版单列菜单被替换为六个页面——启动环境、
高级启动、设置、语言、开机延迟、设备信息——左侧固定导航、线性图标，底部实时
显示倒计时。未保存过语言时菜单默认英文，已保存的选择仍然优先；所有版本号改为
从构建信息读取，不再硬编码。

### 版本
- 版本号提升到 `0.0.5`；菜单/设备副标题改用 `KSHIM_BUILD_VERSION`，不再硬编码，
  充电界面位图同步为 `kShimC v0.0.5`。

### 菜单
- 重构为 Atlas 六页布局：启动环境、高级启动、设置、语言、开机延迟、设备信息。
- 左侧固定导航 + 蓝色焦点条，右侧卡片/网格；移除旧 STAR_CHART 与金色装饰。
- 新增 56×56 A8 线性图标（Android/Linux/高级/设置/信息/重启/关机等）。
- 底部状态显示倒计时、已取消自动启动、设备名；信息页改为两列字段网格。
- 修复语言页/设备信息页卡死：`info_values` 指针强转、悬空倒计时 label。
- 字库扩到 741 字，覆盖新增文案。

### 语言与文档
- 未保存过语言时，菜单默认英文；在语言页显式保存过的选择仍然优先。
- GitHub 默认展示英文文档；简体中文版保留为 `*.zh-CN.md`，每页顶部都有语言切换。
- 新增英文界面预览（`docs/ui-preview/pages-overview-en.png`、
  `docs/ui-preview/pages-en/`、`docs/images/menu-*-en.png`），英文 README
  已改用英文预览。

## 0.0.4 — 2026-10-29

### 菜单
- 左侧标题下增加设备信息行：`Xiaomi Pad 6S Pro · sheng · v0.0.4`。
- 右侧改为 Atlas 布局：小标题、48px 大标题、28px 描述、金色标签胶囊；移除大插画/羽毛 logo。
- 删除原版标题下的两条金色短线，以及底部左右两组波浪山形装饰。
- 菜单字库扩到 732 字，覆盖新增文案；修复设备信息页因 LVGL 字体缓存过大导致的崩溃。

### 充电界面
- 内置充电界面支持中英双语，语言跟随菜单里的语言项。
- 充电界面底部显示 `kShimC v0.0.4`；中文文案使用内嵌 LXGW 位图，不依赖菜单字库。
- 长按电源键 2 秒进入正常菜单的逻辑不变。

## 0.0.3 — 2026-10-27

### 内置充电模式
- 关机插电开机时，识别 ABL 的 `androidboot.mode=charger`，跳过菜单直接显示内置充电界面。
- 识别同时覆盖 `/chosen/bootargs`、Android bootconfig / initrd 尾部参数，以及 PMIC 启动原因兜底。
- 充电界面为两行英文：`CHARGER CONNECTED` / `HOLD POWER TO BOOT`；长按电源键 2 秒进入正常菜单。
- 不依赖 Debian、systemd 或任何发行版 userspace；只使用裸机 framebuffer 和按键。
- 说明：裸机没有电池驱动，不显示电量百分比；面板背光由 KTZ8866 控制，shim 暂不关背光。

### 设置持久化
- SDAM 记录升级到 v2，同一条记录保存：上次启动项、菜单语言、开机延迟。
- 设置页新增“开机延迟”子菜单，与语言选择同一交互：
  `不自动启动 / 3 秒 / 5 秒 / 8 秒 / 10 秒 / 15 秒 / 30 秒`。
- 语言和延迟重启、关机后保留；`0` 显示为“不自动启动”。
- 设备信息页只保留只读字段，删除启动诊断行。

### 修复与打磨
- 修复 bootconfig trailer 大小按本机字节序读取（arm64 小端），此前会误报 `bc=-15`。
- 修复充电界面初始化顺序：在 `menu_build` 前建立 PON 按键描述符，避免 `c=-11`。
- 菜单字库扩到 721 字，覆盖设置页新增文案，消除方块字。
- 删除未采用的 ADC 电量读取实验代码，保留精简充电界面。

## 0.0.2 — 2026-10-24

- 菜单记住上次启动的系统（PMIC SDAM `KSET` 记录 + CRC32、双份回退）。
- 选中条目后显示“正在启动，请稍候”，避免误判卡死。
- 设置页精简：设备固定为 sheng，移除设备选择与默认启动项。
- 版本号、署名和启动提示更新；菜单字库扩到 708 字。
- Windows 一键构建：纯 Python FDT 编辑，自带 `MultiBootKernelPatcher.exe`，无需 dtc/fdtput。

## 0.0.1 — 2026-10-23

- 首个 sheng 适配版本：boot_a 开机菜单，替代 `fastboot set_active` / WoaManager 刷写式切换。
- SM8550 显示走 `cont_splash_region` 回退；按键、设备信息、高级启动（Fastboot/Recovery/EDL）可用。
- 支持打包 Debian/发行版 boot.img，双系统 Android + Debian 真机验证通过。
