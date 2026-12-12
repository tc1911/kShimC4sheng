# 架构

[English](architecture.md) | **简体中文**

```text
ABL
 └─ boot_a: kShimC shim（MBKP 打包，保留原厂 boot 头）
     ├─ Android 条目：恢复原厂内核头，直接跳转
     │   ABL 继续提供 dtbo_a / init_boot_a / vendor_boot_a
     └─ Linux 条目：跳转 manifest 内的 Image + DTB（+ 可选 initrd）
         cmdline 写入 /chosen/bootargs，root=PARTLABEL=linux
```

## 镜像布局

`make-boot.sh` 把原厂内核和 Linux 载荷放进同一个 `boot_a`：

- 原厂 `boot_a` 的 kernel 作为 **BaseImage**，ABL 的 DT/ramdisk 继续有效；
- Linux `Image`、DTB、可选 initrd 作为普通 manifest 条目；
- shim 自身 4 MiB，manifest 在镜像尾部；
- 总大小必须小于 `boot_a` 分区（sheng 为 192 MiB）。

manifest 由 MultiBootKernelPatcher 生成；`packer/manifest.py` 可在不启动设备
的情况下回读校验条目、DTB bootargs 和 initrd 索引。

## initrd 压缩

带 initrd 时，`make-boot.sh` 默认把它存成 KSHMLZ41 流：32 字节头加多个独立
LZ4 block，头里记录 magic、原始大小、block 大小/数量、原始 CRC32、流大小和
头 CRC32。打包器把 initrd 条目按 64 KiB 对齐，保证原地解码不会跨流读写。

启动时 runtime 先从 DT 解析 initrd 条目，再把它解压到 packed payload 之后的
临时窗口。分配器避开 `0xA7000000` 起的 16 MiB boot 区域，原始镜像上限
256 MiB、单 block 上限 8 MiB，并校验头、block 和整图 CRC。解压失败会退回
按声明的原始大小扫描；`--no-compress-initrd` 可完全跳过该格式。

## 壁纸

`--wallpaper` 会把一张 baseline JPEG 作为名为 `wallpaper` 的 manifest Blob
附上；重复该参数会存成 `wallpaper`、`wallpaper-2`……，runtime 每次启动用
系统计数器随机挑一张。打开菜单前 runtime 遍历 manifest 找到这些条目，把选中
的指针交给 LVGL；Atlas UI 在显示 scratch 区把它解码成 ARGB8888。manifest 含
Shim 最多 50 个条目，因此最多 46 张壁纸（带 initrd 时 45 张）；打包器在调用
原生打包器前就会拒绝超出上限的配置。解码器不缩放，图片尺寸需要提前
处理好。壁纸只在 `CONFIG_KSHIM_UI_ATLAS` 下编译；没有该条目时菜单继续使用
程序化渐变。scratch 区默认映射为 write-back，除非被 no-map 保留区覆盖。

## 为什么放在 boot_a

sheng 是 A/B 设备，ABL 按当前槽位加载 `boot_x`、`init_boot_x`、
`vendor_boot_x`、`dtbo_x`。shim 固定在 `boot_a`、设备停在 A 槽：

- Android 的 ramdisk/DTBO 与 `system_a` 对齐，不需要伪造 `slot_suffix`；
- 选 Android 时不需要二次 bootloader、不写 `misc`/BCB；
- 选 Linux 时不需要电脑、root 或 WoaManager。

代价是 Android OTA 会覆盖 `boot_a`，升级后需要重新刷菜单镜像。

## 显示

sheng 的 SDE 是 10 SSPP legacy 布局，CrDK 的 `CrSplashRead()` 原本只接受
≤8 路，解码失败。当前使用 `CONFIG_KSHIM_SPLASH_FALLBACK`：直接复用 ABL 留下
的 `cont_splash_region`（0xB8000000，stride 12192，XRGB8888）作为扫描缓冲。
SDE 路由解码本身尚未修，属于已知限制。

## 输入与高级启动

- 音量键映射 PREV/NEXT，电源键映射 ENTER；触屏未适配。
- Recovery/Fastboot/EDL 走 `qcom_reboot`：sheng 的 SPMI 仲裁器是 **v7**，
  已放宽到 CrDK 支持的 5/7/8/8.5；EDL 未实测。

## 设置与上次启动

选中条目成功交接后，把条目索引、语言、开机延迟持久化到 PMIC SDAM：

- 上次启动项使用 4 字节快捷槽（偏移 `0x70`），写在加载时找到的 SDAM base；
- 语言和开机延迟使用偏移 `0x50` 的 `KSET` v2 记录（CRC32），`0x8500`
  base 作为回退；
- `KSET` 记录损坏时独立读取快捷槽，保留上次启动索引，语言/延迟回退默认值；
- 两者都无效时才回退 manifest 默认，不阻止手动选择。

最初的实现会把 16 字节记录写到每个候选槽、写后回读校验，并且每读写 4 字节
都重新执行一次 `SpmiLibInit()`。在 sheng 上这会让交接多等 30–40 秒。现在的
路径是：记录只读一次并缓存、复用 SPMI 控制器、只写发生变化的条目，选择没变
时完全跳过写入。

sheng 实测从菜单确认到系统：Android 约 13 秒，Linux 约 11 秒；切换到不同
条目会多约 6 秒的 SDAM 写；再次启动同一系统不会。

## 关键限制

- 只写 `boot_a`；不碰 `super`、`userdata`、`linux`。
- splash 保留区或 ABL 行为变化可能导致黑屏。
- `fastboot boot` 与正常开机的 bootconfig/vendor_boot 路径不完全等价。
