# Prebuilt runtime

**English** | [简体中文](README.zh-CN.md)

`sheng-runtime.bin` is the 4 MiB kShimC runtime for the Xiaomi Pad 6S Pro
(sheng), built from `config/sheng_defconfig`.

- size: 4,194,304 B
- sha256: `fd6533a91f3b9cbf55112a778df63f20a9405c52689f12c796e43b89a463c89e`
- source: `vendor/kshim` plus local patches (see `vendor/README.md`)
- toolchain: aarch64-linux-gnu-gcc 16.2.0
- includes KSHMLZ41 initrd decompression and Atlas wallpaper decoding with
  per-boot random selection

You only need to rebuild it when the menu, the initrd/wallpaper code, or its configuration changes.
Merging a different Android boot image or Linux kernel does **not** require a
cross compiler — `scripts/make-boot.sh` reuses this file.
