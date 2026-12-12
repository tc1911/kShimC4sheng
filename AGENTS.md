# AGENTS.md

Boot-menu shim for the Xiaomi Pad 6S Pro (`sheng`, SM8550). It replaces
`boot_a` with a 4 MiB kShimC runtime that either jumps to the stock Android
kernel or boots a Linux `Image` + DTB from the same boot image.

## Commands

```sh
make packer        # build build/packer/MultiBootKernelPatcher (C, BUILD_SHIMS=OFF)
make test          # all Python tests; auto-builds the packer
make runtime       # rebuild the 4 MiB runtime (needs cross compiler + deps)
```

- Run one test file: `python3 -m unittest discover -s tests -p test_pack.py -v`.
  `tests/` has no `__init__.py`, so `python3 -m unittest tests.test_pack` fails.
- Tests need `dtc`/`fdtget` (device-tree-compiler) for DTB fixtures. They are
  synthetic; no device or root needed. `make test` takes under a second.
- Build the flashable image from a stock boot image + distro image:
  `scripts/make-boot.sh --stock-boot stock.img --distro-boot debian.img --out out/boot_a.img`.
  Kernel outputs also work via `--linux-image Image --dtb sheng.dtb [--initrd ...]`.
- One-shot test without writing flash: `scripts/test_boot.sh --image out/boot_a.img`.
  Actual flash: `scripts/flash.sh --image out/boot_a.img` (writes `boot_a` only).

## What needs rebuilding

- Merging a different Android boot image or Linux kernel/rootfs needs **no**
  cross compiler. `scripts/make-boot.sh` reuses `out/runtime.bin` if present,
  otherwise `prebuilt/sheng-runtime.bin`.
- Rebuild the runtime only after changing the menu or `config/sheng_defconfig`:
  `scripts/fetch_toolchain.sh`, `scripts/fetch_deps.sh`,
  `scripts/build_runtime.sh config/sheng_defconfig out/runtime`.
  Requires `cmake`, `ninja`, `aarch64-linux-gnu-gcc` and kconfiglib `genconfig`.
  `fetch_toolchain.sh` only works on Arch/CachyOS (pacman); elsewhere install
  the cross compiler yourself or set `KSHIM_TOOLCHAIN_PREFIX`. The runtime must
  be exactly 4,194,304 bytes; `build_runtime.sh` copies it to `out/runtime.bin`,
  which `make-boot.sh` then prefers over the prebuilt.
- Pinned dependency revisions are in `docs/provenance.md` and
  `scripts/fetch_deps.sh`; set `GHPROXY=` to override the download mirror.

## Layout

- `packer/` is the **live** Python implementation: boot v0–v4 parse/build,
  payload extraction, pure-Python FDT editing, manifest verification, and
  `packer/make_boot.py`, which orchestrates everything and writes a
  `<image>.json` report. Use this, not the vendored C sources, for image logic.
- `vendor/packer/` is upstream MultiBootKernelPatcher C source; only the built
  `build/packer/MultiBootKernelPatcher` is called by the Python packer.
- `vendor/kshim/` is a vendored kShimC runtime snapshot from a Y700 tree (its
  README/config names such as `tb322fc_*` are not this device). This repo's
  profiles are `config/sheng_defconfig` (alternates: `sheng_diag_*`,
  `sheng_forcefb_*`, `sheng_paint_*`). Local sheng patches are recorded in
  `patches/README.md` and `vendor/README.md`; do not revert them as upstream drift.
- Image entry order is fixed: stock kernel (BaseImage), Linux Image, DTB,
  optional initrd, optional wallpaper(s), 4 MiB Shim. `packer/make_boot.py` verifies the manifest,
  DTB `/chosen/bootargs`, `kshim,initrd-entry`, and entry order; tests assert
  the exact names, so layout changes break `test_pack.py`.
- The manifest cap is 50 entries including the Shim, defined once in
  `vendor/kshim/src/include/manifest.h` (`MANIFEST_MAX_ENTRIES`); the packer
  parses that header at startup, so change the header rather than a copy. It
  leaves room for 46 wallpapers (45 with an initrd). Extra wallpapers are named
  `wallpaper-2`, ... and the runtime picks one per boot in `select_image` from
  CNTPCT.
- `docs/architecture.md`, `docs/troubleshooting.md`, and
  `docs/provenance.md` are the useful deep-dive docs.

## Constraints and gotchas

- `boot_a`/`boot_b` are 192 MiB (201,326,592 B) with a 64 KiB AVB reserve; the
  output image must fit under `partition_size - 65536`. The runtime is always a
  fixed 4 MiB slot.
- The shim is pinned to slot A. Never flash `boot_b`, change slots, or write
  `misc`/`super`/`userdata`/`linux`. An Android OTA overwrites `boot_a` and the
  menu must be reflashed.
- The stock kernel must come from a GKI v3/v4 boot image and be a raw ARM64
  Image whose header words at `0x20/0x28/0x30` are zero. Gzip is accepted for
  the Linux `Image`, not for the stock kernel.
- `packer/make_boot.py` says "run packer/build_packer.sh" when the packer is
  missing, but that script does not exist; run `make packer` (or let
  `scripts/make-boot.sh` auto-build it).
- Root-level `boot_a.img`, `boot_b.img`, `dtbo_a.img`, `init_boot_a.img` are
  untracked local device/partition images, not build outputs. `*.img`, `out/`,
  `build/`, `tools/*` (except the two tracked generators), and `*.bin` (except
  `prebuilt/*.bin`) are gitignored.
  Do not commit or delete these local images.
- Hardware operations are real: `test_boot.sh` still requires an unlocked
  bootloader and connected device. Do not flash, wipe, or run EDL scripts
  unless the user explicitly asks.

## Docs and releases

- Every doc has an English file and a `.zh-CN.md` twin (`README`, `CHANGELOG`,
  `LICENSES`, `docs/*`, `windows/*`). Update both.
- Version lives in `vendor/kshim/CMakeLists.txt:54` (`KSHIMC_VERSION`,
  currently `0.0.7`). A release bump also touches both changelogs, the hardcoded
  `v0.0.7` strings in `docs/ui-preview/render.py`, and — if the runtime is
  rebuilt — the sha256 in `prebuilt/README.md` and `docs/provenance.md`.
- Regenerating UI previews: `docs/ui-preview/render.py` needs Pillow and
  `PREVIEW_FONT` set to an LXGW WenKai TTF. `tools/gen_atlas_icons.py` writes to
  a hardcoded absolute path under `vendor/kshim/src/ui/atlas_icons.h`.
- Windows builds use `prebuilt/windows/MultiBootKernelPatcher.exe` and pure
  Python, so no `dtc`/cross compiler; see `windows/README.md`.
- Git history uses conventional prefixes such as `fix(ui):`, `docs:`,
  `release:`; follow that style.
