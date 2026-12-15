# Drivers, GPU, And Hardware

Use this reference for Linux hardware inspection, `udev`, kernel modules, `sysctl`, and
troubleshooting NVIDIA, AMD, and Intel GPU drivers, Vulkan/VA-API, DKMS, Secure Boot,
and container GPU passthrough.

## Hardware, `udev`, Kernel Modules, And `sysctl`

- **Hardware and driver inventory:**
  - `lspci -nnk` lists PCI devices with numeric vendor:device IDs (`[10de:xxxx]`), active
    `Kernel driver in use`, and candidate `Kernel modules`.
  - `lsusb` lists USB topology and IDs; `lscpu` reports CPU features; `sudo smartctl -a`
    or `sudo nvme smart-log` checks drive health.
  - `dmesg -T --level=err,warn` (or `journalctl -k -b 0`) surfaces firmware load
    failures, PCIe/USB resets, thermal throttling, and NVMe/filesystem errors.
- **`udev` rule reloads:** Adding or editing `/etc/udev/rules.d/*.rules` does nothing
  until reloaded:

```sh
sudo udevadm control --reload-rules && sudo udevadm trigger
```

  Debug rule matching without guessing via `udevadm info -a -n /dev/<node>` and
  `udevadm test <syspath>`.
- **Kernel modules and initramfs:** Inspect loaded modules with `lsmod`; load/unload
  with `sudo modprobe <mod>` / `sudo modprobe -r <mod>`. Blacklists and module options
  go in `/etc/modprobe.d/*.conf`; for early-boot modules (GPU, storage, network),
  rebuild initramfs with `sudo update-initramfs -u` or the old module still loads before
  root mounts.
- **Persistent `sysctl`:** `sudo sysctl -w key=val` resets on reboot. Persist in
  `/etc/sysctl.d/99-<name>.conf` and apply cleanly with `sudo sysctl --system`.

## GPU Stack Triage

When graphics, Vulkan, hardware video decode, or GPU compute fail, verify the stack
bottom-up — kernel binding first, userspace second:

1. **Kernel driver binding:**

```sh
lspci -k | grep -A 3 -E 'VGA|3D|Display'
journalctl -k -b 0 -g 'nvidia|nouveau|amdgpu|i915|xe|drm|firmware' --no-pager
```

2. **Userspace API probes:**
   - `nvidia-smi` — NVIDIA kernel/userspace handshake, driver version, GPU memory,
     processes.
   - `glxinfo -B` (from `mesa-utils`) — OpenGL renderer; if it prints **`llvmpipe`**,
     OpenGL silently fell back to CPU software rendering (driver or firmware broken).
   - `vulkaninfo --summary` (from `vulkan-tools`) — active Vulkan ICDs and GPUs
     (watch for `llvmpipe` as the only device).
   - `vainfo` (from `vainfo`) — VA-API hardware video decode/encode profiles.

## DKMS, Kernel Headers, And Post-Upgrade Breakage

- **Why out-of-tree drivers break after a kernel update:** NVIDIA (and out-of-tree Wi-Fi
  or virtual-device drivers) compile kernel modules against the running kernel via DKMS.
  If `linux-headers-$(uname -r)` is missing or the DKMS build fails against a newer
  kernel ABI, the module never builds for the new kernel and `nvidia-smi` fails after
  reboot.
  - Check build state: `dkms status`.
  - Inspect failures: `/var/lib/dkms/<module>/<version>/build/make.log`.
  - Rebuild for the current kernel: `sudo apt-get install linux-headers-$(uname -r)`
    then `sudo dkms autoinstall`.
- **Driver/library version mismatch:** Upgrading the NVIDIA driver package while the
  previous kernel module is still loaded causes `nvidia-smi` (and CUDA apps) to fail
  with *"Failed to initialize NVML: Driver/library version mismatch"* until reboot (or
  cleanly stopping all GPU/display processes and reloading the `nvidia*` modules).

## Secure Boot And MOK Signing

With UEFI Secure Boot enabled (`mokutil --sb-state`), the kernel rejects unsigned
DKMS-compiled modules with `Key was rejected by service` or `Operation not permitted` in
`dmesg`, leaving `lsmod | grep nvidia` empty even though DKMS reports `installed`.

- Verify key enrollment with `mokutil --list-enrolled`.
- Either enroll the DKMS Machine Owner Key (MOK) via the blue MOKManager prompt on the
  next reboot (`sudo update-secureboot-policy --enroll-key` on Ubuntu-family setups),
  use distro-signed prebuilt kernel module packages (`linux-modules-nvidia-...`), or
  disable Secure Boot in UEFI.

## NVIDIA Specifics

- **Proprietary vs. open kernel modules:** Modern NVIDIA drivers ship both proprietary
  modules and `nvidia-open` (supported on Turing / RTX 20-series and newer; required on
  Blackwell+). Mixing packages from CUDA vendor repos and distro repos frequently causes
  unmet dependency or DKMS conflicts — stick to one source (`apt-cache policy`).
- **`nouveau` conflict:** If `lspci -k` shows `Kernel driver in use: nouveau`, the open
  driver grabbed the card before `nvidia`. Blacklist `nouveau` in
  `/etc/modprobe.d/blacklist-nouveau.conf` (`blacklist nouveau` + `options nouveau
  modeset=0`) and run `sudo update-initramfs -u`.
- **DRM modesetting:** Set `nvidia-drm.modeset=1` (kernel parameter or
  `/etc/modprobe.d/`) for Wayland compositors and tear-free PRIME offload; check live
  state via `cat /sys/module/nvidia_drm/parameters/modeset`.
- **`nvidia-smi` CUDA version misconception:** The `CUDA Version:` field in `nvidia-smi`
  is the **maximum CUDA runtime supported by the driver**, not the locally installed CUDA
  toolkit (`nvcc --version`). A newer driver supports older CUDA runtimes, not vice versa.
- **Hybrid / PRIME render offload (NVIDIA):**

```sh
__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia <command>
```

## AMD And Intel GPUs

- **In-tree drivers + Mesa + `linux-firmware`:** AMD (`amdgpu`) and Intel (`i915`, newer
  `xe`) live in the mainline kernel with userspace in Mesa — no DKMS is needed for
  ordinary graphics. When a newly released GPU falls back to `llvmpipe`, check `dmesg`
  for `Direct firmware load for ... failed` (stale `linux-firmware` or kernel too old
  for the PCI ID).
- **Hybrid offload (Mesa / AMD / Intel):** Prefix with `DRI_PRIME=1 <command>` (or
  `DRI_PRIME=pci-0000_01_00_0` when more than two GPUs exist).
- **Device permissions (`/dev/dri` and `/dev/kfd`):** Non-root access to
  `/dev/dri/renderD*` (Vulkan, VA-API, OpenCL) and `/dev/kfd` (AMD ROCm compute) requires
  `render` and `video` group membership (`sudo usermod -aG render,video <user>` + fresh
  login).

## Container GPU Passthrough

- **NVIDIA (`nvidia-container-toolkit`):** Configure runtime via `sudo nvidia-ctk runtime
  configure --runtime=docker` + `sudo systemctl restart docker`, then verify with
  `docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi` (or any
  local CUDA base image).
- **AMD / Intel:** Pass device nodes and groups explicitly — no proprietary runtime
  needed: `--device=/dev/dri` (plus `--device=/dev/kfd` for AMD ROCm) and
  `--group-add video --group-add render`.
