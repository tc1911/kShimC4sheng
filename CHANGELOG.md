# Changelog

**English** | [简体中文](CHANGELOG.zh-CN.md)

## 0.0.7 — 2026-12-12

### Version
- Bumped to `0.0.7`.

### Initrd
- `make-boot.sh` now stores an optional initrd as a KSHMLZ41 stream by default:
  32-byte header, 1 MiB LZ4 blocks and CRC32 for the header, each block and the
  full raw image.
- The runtime decompresses it into a temporary RAM window after the packed payload,
  excluding the `0xA7000000` 16 MiB boot region; raw images are capped at
  256 MiB and blocks at 8 MiB. A failed decode falls back to scanning the
  declared raw size.
- The packer aligns the initrd entry to 64 KiB. `--no-compress-initrd` keeps
  the old raw behavior.

### Wallpaper
- Added `--wallpaper`, which appends a baseline JPEG as a manifest Blob named
  `wallpaper`; the Atlas menu decodes it to ARGB8888 in the display scratch
  area and keeps the procedural gradient when no image is present.
- `--wallpaper` is repeatable: extra images are stored as `wallpaper-2`, ...,
  and the runtime picks one at random on each boot. The packer caps this at
  46 images (45 with an initrd) to stay within the 50-entry manifest limit and
  reports a clear error beyond that.
- Added `tools/gen_atlas_wallpaper.py` to crop, resize, vignette and encode a
  2400×1600 baseline JPEG.
- The UI scratch area now uses its real cacheability instead of always being
  mapped non-cacheable.

### Tests and docs
- Added packer tests for single/multiple wallpaper entries and non-JPEG
  rejection.
- Documented the initrd container, wallpaper path and new build flags.

## 0.0.6 — 2026-11-09

### Version
- Bumped to `0.0.6`.

### Fixes
- The Atlas home page now resolves "Last boot" from the saved index instead of always showing `—`.
- If the full SDAM record is corrupt, the quick slot is read on its own, so the
  last-boot index survives; language and delay fall back to defaults.
- The Atlas environment is synced after the NVM load, so the first menu build
  already shows the saved entry.

### Performance
- Cut the menu-to-OS handoff from 30–40 s to about 13 s (Android) and 11 s
  (Linux) on sheng. The fix caches the PMIC SDAM record and the SPMI
  controller, writes the last-entry index to a 4-byte quick slot at `0x70`,
  writes the full `KSET` record only when language/delay change, skips
  unchanged writes and drops the write-back verification.
- Switching to a different entry still costs about 6 s for the SDAM write;
  booting the same entry again does not.

## 0.0.5 — 2026-11-07

0.0.5 is the first release built around the Atlas UI. The old single-column
menu is replaced by six focused pages — Boot environment, Advanced boot,
Settings, Language, Boot delay and Device info — with a fixed left navigation,
line icons and a footer that tracks the countdown. The menu now falls back to
English when no language has been saved, an explicit choice still wins, and
every version string is taken from the build instead of being hard-coded.

### Version
- Bumped to `0.0.5`; the menu/device subtitle now comes from `KSHIM_BUILD_VERSION`
  instead of a hard-coded string, and the charger bitmap shows `kShimC v0.0.5`.

### Menu
- Refactored into the six-page Atlas layout: Boot environment, Advanced boot,
  Settings, Language, Boot delay, Device info.
- Fixed left navigation with a blue focus bar; cards/grids on the right; the
  old STAR_CHART and gold decorations were removed.
- Added 56×56 A8 line icons (Android/Linux/Advanced/Settings/Info/Restart/Power
  and more).
- The footer shows the countdown, cancelled auto-boot state and device name;
  Device info is now a two-column field grid.
- Fixed language/device-info hangs: `info_values` pointer cast and a dangling
  countdown label.
- Font subset grew to 741 glyphs for the new strings.

### Language and documentation
- The menu now falls back to English when no language has been saved; an
  explicit choice from the Language page still wins.
- English is the default documentation language on GitHub; Simplified Chinese
  versions live at `*.zh-CN.md` with a language switch on every page.
- Added English UI previews (`docs/ui-preview/pages-overview-en.png`,
  `docs/ui-preview/pages-en/`, `docs/images/menu-*-en.png`); the English
  README uses them.

## 0.0.4 — 2026-10-29

### Menu
- Added a device line under the left title:
  `Xiaomi Pad 6S Pro · sheng · v0.0.4`.
- Reworked the right side into the Atlas layout: overline, 48 px title,
  28 px description, gold tag pills; removed the large illustration/feather
  logo.
- Removed the two gold title underlines and the bottom wave/mountain
  decorations.
- Grew the menu font to 732 glyphs and fixed a device-info crash caused by an
  oversized LVGL font cache.

### Charger screen
- Built-in charger screen is bilingual and follows the menu language.
- Bottom line shows `kShimC v0.0.4`; Chinese text uses embedded LXGW bitmaps
  and does not depend on the menu font.
- Holding power for 2 seconds still opens the normal menu.

## 0.0.3 — 2026-10-27

### Built-in charger mode
- When powered off and plugged in, detect ABL's `androidboot.mode=charger` and
  skip the menu to show the built-in charger screen.
- Detection covers `/chosen/bootargs`, Android bootconfig / initrd tail
  parameters, and a PMIC boot-reason fallback.
- The charger screen is two English lines: `CHARGER CONNECTED` /
  `HOLD POWER TO BOOT`; hold power for 2 seconds to open the normal menu.
- No dependency on Debian, systemd or any distro userspace; only the bare-metal
  framebuffer and keys.
- Note: there is no battery driver in bare metal, so no percentage is shown;
  panel backlight is controlled by KTZ8866 and is not turned off by the shim.

### Settings persistence
- SDAM records upgraded to v2, storing last boot entry, menu language and boot
  delay in one record.
- Settings gained a "Boot delay" submenu with the same interaction as language:
  `No auto-boot / 3 s / 5 s / 8 s / 10 s / 15 s / 30 s`.
- Language and delay survive reboot and power-off; `0` is shown as
  "No auto-boot".
- Device info keeps read-only fields only; the boot diagnostic row was removed.

### Fixes and polish
- Fixed bootconfig trailer size being read in host byte order (arm64 is
  little-endian); it previously reported `bc=-15`.
- Fixed charger-screen init order: create the PON key descriptor before
  `menu_build` to avoid `c=-11`.
- Grew the menu font to 721 glyphs for the new settings strings and removed
  missing-glyph boxes.
- Removed the unused ADC battery experiment; kept the simplified charger screen.

## 0.0.2 — 2026-10-24

- The menu remembers the last booted system (PMIC SDAM `KSET` record + CRC32,
  with a backup copy).
- Shows "Starting, please wait" after selection to avoid a false hang.
- Settings simplified: device is fixed to sheng; device selection and the
  default-boot entry were removed.
- Version, credits and boot hints updated; menu font grew to 708 glyphs.
- Windows one-click build: pure-Python FDT editing, bundled
  `MultiBootKernelPatcher.exe`, no dtc/fdtput needed.

## 0.0.1 — 2026-10-23

- First sheng port: a `boot_a` boot menu replacing `fastboot set_active` /
  WoaManager flash-based switching.
- SM8550 display uses the `cont_splash_region` fallback; keys, device info and
  Advanced boot (Fastboot/Recovery/EDL) work.
- Packs Debian/distro boot.img; Android + Debian dual boot verified on hardware.
