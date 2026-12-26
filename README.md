# Honor MagicBook Art 14 Snapdragon (X1E80100) — Linux Support Toolkit

[![Platform](https://img.shields.io/badge/Platform-Qualcomm%20Snapdragon%20X%20Elite%20(X1E80100)-blue.svg)](#)
[![OS Tested](https://img.shields.io/badge/Tested%20on-Fedora%2045%2F46%20(Linux%207.2.11%20%26%207.4.0%20ARM64)-brightgreen.svg)](#)
[![Display](https://img.shields.io/badge/Display-Native%203.1K%20OLED%20%40%20120Hz-orange.svg)](#)
[![License](https://img.shields.io/badge/License-GPL--2.0%20%2F%20BSD-lightgrey.svg)](#)

> [!CAUTION]
> **Project status (November 2026): only the display implementation is recommended.**
>
> Of this project, **only the display implementation (`display/`: native 3.1K OLED at 120 Hz) should be adopted.**
> Everything else is, in essence, a failure and should not be used as a basis:
> - **Standby does not work.** `s2idle` draws about **4.8 W** (awake idle is about 6.2 W), because the SoC never
>   reaches CX collapse / DRIPS under EL1 (Gunyah). On a 53 Wh battery that is empty in roughly 11 hours, and nothing
>   wakes the system for a low-battery shutdown. **On the test unit this caused two deep discharges** after closing the
>   lid; the laptop only came back with one specific charger.
> - **The "0.00 W hibernation" below is not true.** Writing the image works, but resuming from a cold boot hangs.
>   Do **not** install `power/setup_suspend_hibernate.sh`, `power/lid.conf` or `power/hibernate.conf`.
> - The EL2/DRIPS research did not lead to a usable result. Audio, fingerprint and the other parts were only
>   ever tested on one unit and are not recommended for adoption either.
>
> The sections below are kept for reference only. Raw measurements and the investigation log are in `results/` and `docs/HANDOFF.md` on the branch `claude/peaceful-meitner-0wq9vl`.
>
> **December 2026 update (Linux `7.4.0`):**
> - The **3.1K 120 Hz OLED display patch** is now ported and validated on **mainline Linux `7.4.0-59.fc46.aarch64`**. Start here: [`display/README.md`](display/README.md), [`display/patch_honor_native_120hz_oled_v7.4.diff`](display/patch_honor_native_120hz_oled_v7.4.diff), and [`display/honor_74_mainline_edp_snippet.dts`](display/honor_74_mainline_edp_snippet.dts).
> - On `7.4.0`, native QSEECOM + hardware RTC (`/dev/rtc0`) and LPASS clock gating work out of the box, and `s2idle` improved to **~3.96 W** with `INT_MAX=0` (still too high for overnight standby; `cxsd`/`ddr`/`apss` remain `0` on EL1).
> - **Linux `7.4` regression:** commit `02d9f7b8` (`i2c-qcom-geni` 300 ms dynamic timeout) breaks keyboard (`1-003a`) and touchpad (`2-005d`) probing (~500 ms clock stretch on 1-byte reads). Workaround: [`input/honor-bind-i2c-hid.py`](input/honor-bind-i2c-hid.py).

> [!IMPORTANT]
> **Status / Disclaimer:**
> - These patches and configurations have currently been **validated on a single hardware unit** (*Honor MagicBook Art 14 Snapdragon*, Model `MRO-XXX`, Qualcomm Snapdragon X Elite X1E80100) and **exclusively tested under Fedora 45 Beta (Rawhide / Linux Kernel 7.2.11 ARM64)**.
> - As mainline Linux support for Snapdragon X Elite platforms is actively evolving, use at your own discretion.
> - Feedback, testing reports, and contributions for other distributions (*Ubuntu, Arch Linux, Debian*) and firmware revisions are warmly welcome!
>
> *(Deutsche Dokumentation: Eine deutsche Fassung dieser Anleitung findest du in [README_DE.md](README_DE.md).)*

---

## 🌟 Working Features

- **Display:** Flawless native 3.1K OLED ($3120 \times 2080$) at **120 Hz** refresh rate.
  - Full Adreno X1-85 GPU 3D acceleration.
  - Seamless Dual Layer Mixer scanout across split planes without tearing, line flickering, or duplicate mouse cursor artifacts.
- **Audio:** Complete internal 4-speaker array (**Quad Speakers:** 2x bottom Woofers + 2x top Tweeters via Qualcomm Aqstic WSA8845 smart amplifiers).
  - 3.5mm Headphone / Headset jack via Qualcomm WCD9385 codec.
  - 4x Internal digital microphones (`VA DMIC`).
- **Fingerprint Reader:** Biometric authentication for system login and `sudo` elevation via the integrated `10a5:9924` Fingerprint Cards (FPC) match-on-host sensor.
- **Wireless & Networking:** Qualcomm FastConnect 7800 Wi-Fi 7 (`ath12k_wifi7_pci`) and Bluetooth.
- **Input & Power:** Multitouch trackpad, keyboard backlight, battery status monitoring and charging management via `qcom-battmgr`.
- **Lid Sensor & Display Suspend:** Hardware Hall-effect lid switch (`gpio-keys` on TLMM GPIO 92) with 20 ms hardware debouncing automatically suspends the laptop when closed and resumes instantly upon opening.
- **Power Management & Suspend (`s2idle` / S4):** Comprehensive power optimizations:
  - PCIe Root Port interconnect bandwidth reduction during sleep (`bridge_d3 = 0` preventing DWC L2 timeout aborts).
  - Dynamic power domain sync for GCC and GPUCC clock controllers.
  - Interconnect sleep vote reduction to 0 MB/s.
  - Automated Wi-Fi safe suspend/resume and USB flapping filter.
- **0.00W Deep Hibernation (`suspend-then-hibernate`, Recommended):** Automated transition to disk hibernation (`suspend-then-hibernate`, 0.00W power draw) for overnight and multi-week shelf storage without battery drain.
- **EL2 Boot & True Hardware DRIPS Research:** Documentation and roadmap for bypassing the Qualcomm Gunyah hypervisor via `slbounce` to achieve native EL2 hardware sleep (`cxsd` / `ddr` collapse).
- **Windows 11 Dual-Boot:** Reliable UEFI GRUB chainloading configuration to dual-boot Windows 11 ARM64 alongside Linux.
- **Microphone Ghost Mute Fix:** Udev rule suppresses bogus `KEY_MICMUTE` repeat storms emitted by the touchscreen I2C firmware interface (`2808:5662 UNKNOWN`).
- **RTC Clock Persistence:** Automated fallback service preserves the system clock across reboots, preventing offline package update failures caused by future OpenPGP signature timestamps.

---

## 📁 Repository Structure

```text
.
├── README.md               # English Documentation & Quickstart
├── README_DE.md            # Deutsche Dokumentation
├── display/
│   ├── patch_honor_native_120hz_oled.diff  # Unified patch (EDO 0x4179 modeline + eDP widebus + dual mixer offset)
│   ├── honor_native_edp_fix.dtb            # Compiled Device Tree Binary for bootloader (includes lid switch)
│   ├── honor_native_edp_fix.dts            # Decompiled human-readable Device Tree source
│   ├── apply_kernel_patch.sh               # Helper script to apply patch to any Linux kernel tree
│   └── fedora45_modules/                   # Pre-compiled stripped modules for Fedora 45 (msm.ko, panel-edp.ko)
├── audio/
│   ├── X1E80100-HONOR-MagicBook-Art-14-Snapdragon-tplg.bin # AudioReach DSP topology binary
│   ├── 20-upmix.conf                       # PipeWire configuration for quad-speaker stereo upmixing
│   └── setup_audio.sh                      # One-click installation script for sound
├── fingerprint/
│   ├── 0001-fpcmoc-add-10a5-9924-experimental-support.patch # libfprint patch for FPC 10a5:9924
│   ├── setup_fingerprint.sh                # Automated build, install & PAM configuration script
│   ├── build-install.sh
│   └── apply-patch.sh
├── power/
│   ├── honor_deep_sleep_fix/       # Kernel module for safe runtime PM & sleep guards (sync_all_suppliers=0)
│   │   ├── honor_deep_sleep_fix.c
│   │   └── Makefile
│   ├── setup_deep_sleep.sh         # Installer for honor_deep_sleep_fix.ko & udev wakeup rules
│   ├── 92-snapdragon-wakeup.rules  # Udev rules suppressing flapping USB devices & touchpad wakes
│   ├── honor-sleep.conf            # /etc/modules-load.d/ autoload configuration
│   ├── snapdragon-power-saver.sh   # System-sleep hook for PCIe Wi-Fi safe suspend & runtime PM
│   ├── setup_suspend_hibernate.sh  # Recommended one-click installer for 0.00W disk hibernation + failsafe
│   ├── 10-runtime-pm.rules         # Persistent udev runtime power management rules
│   ├── hibernate.conf              # systemd-sleep policy (HibernateMode=shutdown)
│   ├── lid.conf                    # systemd-logind policy (hibernate on lid close)
│   └── setup_lid.sh                # Unmasks suspend targets and installs lid configuration
├── docs/
│   └── DEEP_SLEEP_BREAKTHROUGH.md  # Technical Post-Mortem: Why s2idle (<0.5W) fails in EL1 & EL2, UFS/SMMU traps & Hibernate fixes
├── input/
│   ├── 99-ignore-ghost-micmute.rules       # Udev rule to silence touchscreen mic-mute spam
│   └── setup_input.sh                      # One-click installation for input fix
├── system/
│   ├── save-restore-clock.sh               # Clock save/restore helper script
│   ├── save-restore-clock.service          # Early boot systemd clock restore service
│   ├── save-clock-periodic.service         # Periodic clock save service
│   ├── save-clock-periodic.timer           # Periodic clock save timer
│   └── setup_clock.sh                      # One-click installation for RTC clock fallback
└── boot/
    ├── cmdline.txt                         # Required kernel boot arguments
    └── grub.cfg.example                    # Sample GRUB 2 configuration (Linux + Windows 11 Dual-Boot)
```

---

## 🚀 Step-by-Step Installation

### 1. Bootloader & Kernel Parameters
Copy `display/honor_native_edp_fix.dtb` to your EFI partition (e.g., `/boot/efi/dtb/honor_native_edp_fix.dtb`).

Add the following kernel parameters to your bootloader (GRUB / systemd-boot):
```text
arm_smmu.disable_bypass=0 arm-smmu.disable_bypass=0 efi=noruntime efi=novamap arm64.nopauth softlockup_panic=0 panic=0
```
> [!NOTE]
> Do **not** use `clk_ignore_unused pd_ignore_unused regulator_ignore_unused` in daily use! Keeping unused power domains on prevents the Snapdragon SoC from clock-gating unused IP blocks and increases idle battery drain.

And instruct your bootloader to load the device tree:
```text
devicetree /dtb/honor_native_edp_fix.dtb
```
*(See `boot/grub.cfg.example` for a complete dual-boot GRUB configuration).*

---

### 2. Enable Native 120Hz 3.1K OLED Display

* **Method A (Apply patch to kernel source):**
  Apply the patch to your distribution kernel source tree:
  ```bash
  cd /path/to/linux-source
  patch -p1 < display/patch_honor_native_120hz_oled.diff
  ```
  Then recompile the DRM subsystem modules:
  ```bash
  make M=drivers/gpu/drm/msm modules
  make M=drivers/gpu/drm/panel modules
  ```

* **Method B (Fedora 45 Rawhide / Kernel 7.2.11):**
  Pre-compiled stripped modules are provided in `display/fedora45_modules/`. You can embed them directly into your `initramfs` or copy them to:
  ```bash
  sudo cp display/fedora45_modules/msm.ko /lib/modules/$(uname -r)/kernel/drivers/gpu/drm/msm/
  sudo cp display/fedora45_modules/panel-edp.ko /lib/modules/$(uname -r)/kernel/drivers/gpu/drm/panel/
  sudo depmod -a
  ```

---

### 3. Enable Audio (Quad Speakers & Jack)
Run the automated audio setup script:
```bash
cd audio
chmod +x setup_audio.sh
./setup_audio.sh
```

#### Achieving Full Laptop Volume & Rich Sound:
Under Linux, audio plays in studio-flat mode by default without proprietary DSP processing. To achieve punchy sound comparable to Windows or macOS:
1. Install **EasyEffects**:
   ```bash
   sudo dnf install -y easyeffects lsp-plugins   # Fedora
   # or: sudo apt install easyeffects            # Ubuntu / Debian
   ```
2. Enable **AutoGain**, **Bass Enhancer**, and **Limiter** inside EasyEffects.

---

### 4. Enable Fingerprint Reader (FPC `10a5:9924`)
Run the automated build and PAM configuration script:
```bash
cd fingerprint
chmod +x setup_fingerprint.sh build-install.sh apply-patch.sh
./setup_fingerprint.sh
```
Once installed, enroll your fingerprint:
```bash
fprintd-enroll
```
Or open **GNOME Settings → Users → Fingerprint Login** to add your prints.

---

### 5. Configure Suspend, Lid Switch & 0.00W Disk Hibernation

> [!WARNING]
> **Important Findings on `s2idle`, EL2 (`slbounce`), and Backpack Overheating (Read Before Configuring Sleep!):**
> Earlier reports claiming `< 0.4W` pure `s2idle` on the Honor MagicBook Art 14 (`MRO-XXX`) were **not reproducible** under systematic hardware verification. Specifically:
> 1. **Under EL1 (Qualcomm Gunyah Hypervisor):** Gunyah intercepts PSCI `0x0200c354` (`power-domain-system` / DRIPS) and prevents Linux from collapsing physical `VDD_CX` / `DDR` rails (`qcom_stats/{cxsd,ddr}` stay at `0`, drawing ~3–8W in `s2idle`).
> 2. **Under EL2 (`slbounce` / `tcblaunch.exe`):** While the laptop boots cleanly into EL2 with KVM enabled, forcing `cx` collapse in `dpm_suspend_noirq()` (`of_genpd_sync_state` on `100000.clock-controller` with `sync_all_suppliers=1`) while `iommu@15000000` (`arm,smmu-v3`) is active immediately **hard-locks the SoC bus**. Furthermore, entering PSCI `0x0200c354` or loading `qcom_adsp_pwr_lmts` under EL2 hangs the Honor TrustZone/AOP/ADSP firmware so that neither hardware timers (`CNTHP`/`CNTP`) nor PDC GPIO wakeups (`switch-lid` GPIO 92, keyboard `1-003a` GPIO 67) can wake the laptop.
> 3. **Do NOT set `spm_lvl = 3` on Micron UFS 4.0 (`1d84000.ufshc`):** Setting `spm_lvl = 3` causes `ufshcd_uic_hibern8_exit: hibern8 exit failed. ret = 5` on resume when UFS GDSCs power-cycle, killing the root filesystem and leaving the screen black. Keep the default `spm_lvl = 5` with `sync_all_suppliers = 0`.
> 4. **Why previous Hibernate configs overheated in backpacks:** `dracut -f` only updates `/boot/initramfs-...`, not `/boot/efi/initrd_native.img`. Without `systemd-hibernate-resume` in `initrd_native.img` and `/etc/tmpfiles.d/hibernate-resume.conf` setting `/sys/power/resume` (`8:9`), `/sys/power/resume` stays `0:0`, the kernel picks `/dev/zram0` (priority 100 > swapfile priority 10), aborts hibernation, and leaves the laptop running inside a closed bag.
>
> Full technical details are documented in [docs/DEEP_SLEEP_BREAKTHROUGH.md](docs/DEEP_SLEEP_BREAKTHROUGH.md).

For daily production use, **Option A (0.00W Disk Hibernation with `HibernateMode=shutdown` and `FailureAction=poweroff` failsafe) is strongly recommended**:

#### Option A: 0.00W Disk Hibernation + Backpack Failsafe (Recommended)
```bash
cd power
chmod +x setup_suspend_hibernate.sh
./setup_suspend_hibernate.sh
```
What this does:
1. Configures a 34GB Btrfs swapfile on `/swap/swapfile` and writes `MAJ:MIN` (`8:9`) and `resume_offset` to `/etc/tmpfiles.d/hibernate-resume.conf`.
2. Rebuilds `dracut` initramfs with the `resume` module **and copies it to `/boot/efi/initrd_native.img`**.
3. Configures `HibernateMode=shutdown` (physically powers off the mainboard after saving RAM to UFS -> **0.00W**).
4. Installs `FailureAction=poweroff` on `systemd-hibernate.service` and `systemd-suspend.service` so the laptop immediately powers off if sleep ever fails with the lid closed.

#### Option B: Standby Power-Saver Hooks & Lid Switch Only (`s2idle`)
```bash
cd power
chmod +x setup_lid.sh
./setup_lid.sh
```

#### Option C: Runtime Power-Management Kernel Module (`honor_deep_sleep_fix.ko`)
```bash
cd power
chmod +x setup_deep_sleep.sh
./setup_deep_sleep.sh
```
What this installs:
1. Compiles and installs `honor_deep_sleep_fix.ko` (`sync_all_suppliers=0`, `hold_usbc_ldos=1`) with:
   - PCIe Root Port `0004:00:00.0` `bridge_d3 = 0` fix (preventing DWC L2 timeout aborts).
   - Guards `power-domain-system` (`0x0200c354`, DRIPS) from triggering firmware hard-locks.
   - USB-C LDO hold for stability.
2. Autoloading `/etc/modules-load.d/honor-sleep.conf` and safe module options in `/etc/modprobe.d/honor-sleep.conf`.
3. Udev rules (`92-snapdragon-wakeup.rules`) disabling touchpad/USB spurious wakeups while keeping keyboard (`1-003a`) and lid (`gpio-keys`) wakeup enabled.
4. System-sleep power-saver hook (`snapdragon-power-saver.sh`) powering down Wi-Fi before sleep and reconnecting automatically upon wake.

---

### 6. Silence Touchscreen Ghost Mic-Mute Popups
On firmware versions where the touchscreen subdevice (`2808:5662 UNKNOWN`) floods the system with `KEY_MICMUTE` repeat events, install the udev inhibition rule:
```bash
cd input
chmod +x setup_input.sh
./setup_input.sh
```

---

### 7. Fix Offline Updates & RTC Clock Drift
Because Snapdragon X Elite laptops currently lack a persistent hardware RTC in upstream Linux, early boot defaults to a fallback timestamp. This causes offline package managers (like GNOME Software / DNF5) to reject updates because package OpenPGP signatures appear to come from the future.

Install the automated clock preservation service:
```bash
cd system
chmod +x setup_clock.sh save-restore-clock.sh
./setup_clock.sh
```
This saves the system clock on shutdown and every 10 minutes, restoring it in early boot before `system-update.target` runs.

---

### 8. Dual-Booting with Windows 11 ARM64
To dual-boot alongside factory Windows 11 without boot order collisions:
1. Keep the original Windows EFI boot files in `/EFI/Microsoft/Boot/bootmgfw.efi`.
2. Add the chainloader stanza to your `/boot/efi/EFI/Boot/grub.cfg` (see `boot/grub.cfg.example`):
   ```grub
   menuentry "Windows 11" --class windows --class os {
       insmod fat
       insmod part_gpt
       insmod chain
       search --no-floppy --file --set=root /EFI/Microsoft/Boot/bootmgfw.efi
       chainloader ($root)/EFI/Microsoft/Boot/bootmgfw.efi
   }
   ```

---

## ❓ FAQ & Technical Notes

### Why doesn't Linux drop down to 0.3W in regular Standby like Windows?
In Windows, Qualcomm ships a monolithic 4.7 MB driver (`qcpep8380.sys`) which directly programs the Resource Power Manager Hardened (RPMh) and Always-On Processor (AOP) via internal QMP/GLINK mailboxes. 

Under Linux, power management is decentralized across 40+ independent subsystem drivers (`genpd`, `rpmh-rsc`, `drm/msm`, `dwc3-qcom`). RPMh uses hardware voting aggregation ($\text{Rail} = \max(\text{Votes})$); if even one driver or the proprietary Honor Embedded Controller maintains a retention vote, the SoC cannot collapse the `VDD_CX` rail. Using **Suspend-Then-Hibernate** completely bypasses this limitation by cutting power to 0.00W after 15 minutes.

### What is the 73.4 MB `Persisted_Capsules.bin` file in the EFI partition?
If you inspect `/boot/efi/Persisted_Capsules.bin`, you may wonder if an unapplied BIOS update is pending. Hex analysis reveals that 73,400,306 bytes out of 73,400,320 bytes are zeroes (`0x00`). It is a pre-allocated EFI capsule reservation created during factory deployment so future UEFI capsule updates have contiguous disk space; it is **not** a pending update.

---

## 🤝 Upstream Contribution Goals
The long-term goal of this project is to submit these fixes (eDP Widebus support, DPU dual-mixer SSPP offset calculation, panel modeline, and device tree) upstream to the official Linux kernel mailing lists (`linux-arm-msm` and `dri-devel`) so that all future distributions support the Honor MagicBook Art 14 out of the box.

---

## 🙏 Credits & Acknowledgments

This project stands on the shoulders of giants in the Linux, Qualcomm, and open-source communities. We gratefully acknowledge:

- **Fingerprint Reader Support (`10a5:9924`):**
  - Special thanks to **[Terrydaktal](https://github.com/Terrydaktal)** for reverse-engineering the FPC sensor initialization sequence (`0x12` + `0x14` + `0x90`) and authoring the [libfprint-fpc-10a5-9924](https://github.com/Terrydaktal/libfprint-fpc-10a5-9924) patch.
  - The **[libfprint](https://gitlab.freedesktop.org/libfprint/libfprint)** upstream maintainers at freedesktop.org.
- **Audio & SoundWire Subsystem:**
  - **Srinivas Kandagatla** (Linaro / Qualcomm) and **Krzysztof Kozlowski** for developing the ASoC AudioReach (`q6apm`), SoundWire (`soundwire_qcom`), and WSA884x amplifier drivers in the mainline Linux kernel.
  - The **[ALSA Project](https://github.com/alsa-project/alsa-ucm-conf)** and **[linux-firmware](https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git)** maintainers for UCM2 profiles and AudioReach topology frameworks.
  - The **[PipeWire](https://gitlab.freedesktop.org/pipewire/pipewire)** team for low-latency audio and spatial quad-speaker upmixing support.
  - **[EasyEffects](https://github.com/wwmm/easyeffects)** and **[LSP Plugins](https://lsp-plug.in/)** for DSP equalization and laptop loudness management.
- **Qualcomm Snapdragon Display & Graphics:**
  - **Dmitry Baryshkov**, **Rob Clark**, and the Linux MSM DRM team for the Snapdragon Display Processing Unit (`msm/dpu`) and DisplayPort (`msm/dp`) drivers.
  - **Douglas Anderson** and upstream contributors for the generic `panel-edp` driver framework.
- **Device Tree & Community:**
  - The **Linaro Qualcomm Working Group** and the broader Snapdragon X Elite Linux community for ongoing reverse-engineering and bring-up work on ARM64 laptops.
- **Power Management & Deep Sleep Research:**
  - **[justririll](https://github.com/justririll)** for pioneering the [x1e-sleep](https://github.com/justririll/x1e-sleep) project on Snapdragon X Elite (`X1E80100`), uncovering the ADSP Modern Standby GLINK interface (`qcom_adsp_pwr_lmts`), and demonstrating hardware low-power states.
  - **[n1c0la84](https://github.com/n1c0la84)** for the in-depth [book4-edge-linux](https://github.com/n1c0la84/book4-edge-linux) power investigations comparing EL1/Gunyah vs. EL2/slbounce suspend architectures and LPASS macro runtime PM fixes.

---

## 📄 License
- Kernel patches and Device Trees are provided under **GPL-2.0** / **BSD-2-Clause**.
- Fingerprint patches are licensed under **LGPL-2.1** (matching upstream `libfprint`).
