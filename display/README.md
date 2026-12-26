# Honor MagicBook Art 14 (`MRO-XXX`, `X1E80100`) — Native 3.1K 120 Hz OLED Display

Standalone reference and patches for driving the internal **EDO `0x4179` 3120×2080 @ 120 Hz OLED** panel natively under mainline Linux (`msm` + `panel-edp`) on the **Honor MagicBook Art 14 Snapdragon** (`X1E80100`).

> **Validated on:**
> - Fedora 45 (`7.2.11-300.fc45.aarch64`) — `display/patch_honor_native_120hz_oled.diff`
> - Fedora 46 Rawhide / Mainline **Linux `7.4.0-59.fc46.aarch64`** — `display/patch_honor_native_120hz_oled_v7.4.diff`
> - Single hardware unit (`HONOR MRO-XXX`, BIOS `1.16`).

---

## What Works

- Native **3120×2080 @ 120 Hz** (preferred) and **60 Hz** uncompressed 8 bpc RGB output over 4-lane HBR3 eDP
- Full Adreno X1-85 GPU 3D acceleration (`msm` DRM driver)
- Backlight control via `dp_aux_backlight`
- Clean dual layer-mixer scanout (no solid gray screen, no flickering, no split or duplicate mouse cursor)

---

## Why Mainline Shows a Gray/Black Screen (and What Each Hunk Fixes)

1. **`drivers/gpu/drm/msm/dp/dp_ctrl.c`**
   Clears `DP_DSC_ENABLE` (`DPCD 0x160 = 0x00`) during link training. UEFI leaves the panel TCON in DSC decompression mode (`0x01`), so without clearing `0x160` the panel renders a solid gray screen when fed an uncompressed stream.
2. **`drivers/gpu/drm/msm/dp/dp_panel.c` & `dp_display.c`**
   Caps link bpp to `24` (8 bpc) so `3120×2080@120Hz` fits uncompressed within 4-lane HBR3 bandwidth, and enables wide-bus handling (`msm_dp_wide_bus_available()`).
3. **`drivers/gpu/drm/msm/disp/dpu1/{dpu_crtc.c,dpu_plane.c,dpu_hw_intf.c,dpu_kms.c}`**
   Fixes dual layer-mixer split-plane assignment and per-mixer blendstage pipe routing, sets `active_data_hctl = active_hctl` on DP interfaces, and registers cursor-capable SSPPs as `DRM_PLANE_TYPE_OVERLAY` to avoid broken split-plane cursor artifacts.
4. **`drivers/gpu/drm/panel/panel-edp.c`**
   Adds `EDP_PANEL_ENTRY('E', 'D', 'O', 0x4179, &delay_200_500_e50, "EDO-146-3K-OLED")`, supplies fixed `3120×2080` 120 Hz / 60 Hz modelines (`clock = 900864`, 8 bpc), and reads the base EDID block first with fallback to `drm_edid_read_ddc()`.

---

## How to Apply

### 1. Kernel patch

- **For Linux `v7.4` (clean, no trace-header changes):**
  ```bash
  cd /path/to/linux-7.4
  patch -p1 < display/patch_honor_native_120hz_oled_v7.4.diff
  ```
- **For Linux `7.2.x`:**
  ```bash
  cd /path/to/linux-7.2
  patch -p1 < display/patch_honor_native_120hz_oled.diff
  ```

> **Out-of-tree `M=drivers/gpu/drm/msm` builds:**
> Change `#define TRACE_INCLUDE_PATH ../../drivers/gpu/drm/msm` to `#define TRACE_INCLUDE_PATH .` in `drivers/gpu/drm/msm/msm_atomic_trace.h` and `drivers/gpu/drm/msm/msm_gpu_trace.h`. (This is omitted from `patch_honor_native_120hz_oled_v7.4.diff` so it applies cleanly to in-tree builds.)

### 2. Device Tree (`v7.4` mainline)

Mainline `arch/arm64/boot/dts/qcom/x1e80100-honor-magicbook-art-14.dts` leaves `mdss_dp3` (`aea0000`) and `mdss_dp3_phy` (`aec5a00`) disabled. Apply the overrides from [`honor_74_mainline_edp_snippet.dts`](honor_74_mainline_edp_snippet.dts) to enable the panel, PHY supplies (`vreg_l3j_0p8`, `vreg_l2j_1p2`), and backlight enable pin (`pmc8380_3_gpios` GPIO 4).

> **Safety note:** Never remove `regulator-always-on;` from `vreg_misc_3p3` (`regulator-misc-3p3`).

---

## Linux `7.4` Side Notes (for Developers)

What changed compared to `7.2.11` on `HONOR MRO-XXX`:

- **Fixed / improved in `7.4.0`:**
  - `qcom_qseecom` allowlist + hardware RTC (`/dev/rtc0`, `rtc-pm8xxx`) work natively.
  - LPASS macro clocks (`LPASS_HW_MACRO`, `LPASS_HW_DCODEC`) drop to `enable_count=0` when idle.
  - `s2idle` draw with `honor_deep_sleep_fix` (`drips_mode=1`, `pcie_bridge_d3=-1`) + `force_sync_state.sh apply-icc` (`INT_MAX: 25 -> 0`) dropped from `~4.73 W` (`INT_MAX=25`) to **`~3.96 W`** (`205 s`, `apss 6->6`, `cxsd/aosd/ddr = 0`). Still not usable as overnight standby on EL1.
  - `usb@a200000` (magnetic webcam) triggers a `dwc3_qcom_suspend` NULL dereference on runtime suspend unless disabled (`status = "disabled"`).
- **Regression in Linux `7.4` (`02d9f7b8` `i2c-qcom-geni`):**
  Commit `02d9f7b8` (`i2c: qcom-geni: Add dynamic transfer timeout`) lowered the timeout for bare 1-byte I2C reads from `HZ` (`1000 ms`) to `I2C_TIMEOUT_MIN_USEC = 300000` (`300 ms`). On this laptop, the keyboard (`1-003a`, `049F:5343`) and touchpad (`2-005d`, `35CC:0104`) clock-stretch `i2c_smbus_read_byte()` in `i2c_hid_probe_address()` for ~`500 ms` (verified with `qcom_geni_i2c` ftrace: timeout at `+308 ms`, RX FIFO byte arrives at `+496 ms`), so both fail with `-ETIMEDOUT` → `-ENXIO`.
  Workaround: [`../input/honor-bind-i2c-hid.py`](../input/honor-bind-i2c-hid.py) sets `I2C_TIMEOUT = 100` (`1000 ms`) via `ioctl` on `/dev/i2c-1` and `/dev/i2c-2` before binding `1-003a` and `2-005d` to `i2c_hid_of`.
