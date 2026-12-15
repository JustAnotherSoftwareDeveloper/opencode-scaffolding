---
name: linux-cli-conventions
description: "Use as passive reference when Linux CLI, shell, GNU tool, permissions, apt/Flatpak, systemd, GPU/driver, networking, or container semantics materially affect correctness."
selection:
  role: reference
  tags:
    topics:
      - Linux CLI pitfalls
      - Bash and pipeline semantics
      - GNU CLI tools and transfers
      - Linux permissions and mounts
      - APT and Flatpak packages
      - systemd and scheduling
      - Linux drivers and GPUs
      - Linux networking and SSH
    environments: [GNU/Linux, Debian/Ubuntu, Bash]
    constraints: [passive reference, no execution authority]
  use_when:
    - a task involves GNU/Linux CLI tools, permissions, packages, systemd, GPU drivers, networking, SSH, or containers
    - an explanation or plan materially depends on Linux shell, utility, or OS-layer behavior
  not_for:
    - writing or testing persistent helper scripts under scripts/shell/ (use skill-script-bash-writer)
    - executing or mutating a host directly (use generic-executor or the owning operation)
  supports: [generic-executor, generic-analysis, generic-audit]
class: documentation
---

# Linux CLI And System Reference

Use this passive reference for non-obvious GNU/Linux (Debian/Ubuntu-family: `apt` and
`flatpak`) CLI, shell, and OS behavior. It provides diagnostic and command context only;
verify live host state before acting and never treat reference examples as execution or
privilege authority.

## High-Frequency Gotchas

- **Prevent non-interactive hangs:** Disable pagers (`--no-pager`, `PAGER=cat`,
  `SYSTEMD_PAGER=cat`, `GIT_PAGER=cat`), suppress Debian debconf prompts
  (`DEBIAN_FRONTEND=noninteractive`), and fail fast on SSH authentication
  (`-o BatchMode=yes -o ConnectTimeout=10`).
- **Handle non-obvious exit codes:** Under `set -o pipefail`, early-closing consumers
  (`head`, `grep -q`) trigger `SIGPIPE` (`141`) in upstream commands; `grep`, `rg`, and
  `diff` return `1` for no-match/difference and `2` for real errors; `curl` exits `0` on
  HTTP 404/500 unless passed `-f` (`curl -fsSL`).
- **Avoid `sudo` shell-redirection traps:** `sudo echo x > /etc/file` fails because the
  unprivileged shell opens `>`; pipe into `sudo tee /etc/file >/dev/null`. Expect `sudo`
  to reset `PATH` and environment variables (`secure_path`, `env_reset`).
- **Guard variable paths and globs:** Pass `--` before user-controlled filenames (or
  prefix relative paths with `./`) so leading-dash names are not parsed as flags, and
  quote parameter expansions.
- **Check hidden defaults before trusting empty output:** `rg` skips dotfiles and
  `.gitignore` entries unless given `--hidden` / `-u`; `ss` hides listening sockets
  unless given `-l`; `ls -l` alone cannot explain `EACCES`/`EPERM` when ancestor `+x`,
  ACL masks, `noexec` mounts, `chattr +i`, or AppArmor are involved.
- **Stop fighting shell quoting on structured data:** Use `jq` for JSON and drop to
  `python3` for CSV, YAML, XML, or complex multi-line file rewrites.

## Reference Files

- [Shell And Pipelines](reference/shell-and-pipelines.md) — Non-interactive buffering,
  `SIGPIPE`/exit-code semantics, redirection order, subshell traps, quoting, locale, and
  `sudo` environment behavior.
- [CLI Tools And Transfers](reference/cli-tools-and-transfers.md) — High-signal flags and
  gotchas for `jq`, `rg`/`fd`, `find`/`xargs`, `rsync`, `tar`, `curl`, `sed`/`awk`,
  `timeout`, `strace`, `lsof`, and `tmux`.
- [Files, Permissions, And Storage](reference/files-permissions-and-storage.md) — The
  `EACCES`/`EPERM` diagnostic ladder (ACLs, `chattr`, mounts, AppArmor, capabilities),
  ghost disk space, inodes, `/etc/fstab`, and symlinks.
- [Packages And Software](reference/packages-and-software.md) — `apt`/`dpkg` automation
  and recovery, `deb822` repos and keyrings, pinning, Flatpak sandboxing, AppImages,
  `/usr/local`, and shared libraries.
- [Systemd, Scheduling, And Logs](reference/systemd-scheduling-and-logs.md) — Pre-exec
  exit codes (`200–242`), drop-ins, `systemctl --user` and linger, `systemd` timers vs.
  `cron`/`anacron`, `journalctl`, and `logrotate`.
- [Processes, Users, And Security](reference/processes-users-and-security.md) — Signals,
  `free -h` (`available` vs. `free`), cgroup v2 OOM kills, `ulimit`, `usermod -aG`,
  `/etc/sudoers.d/` filename rules, SSH/CA-cert hygiene, and AppArmor.
- [Drivers, GPU, And Hardware](reference/drivers-gpu-and-hardware.md) — Hardware/`udev`
  /`sysctl`/`modprobe`, NVIDIA/AMD/Intel GPU triage, DKMS and kernel headers, Secure Boot
  MOK signing, hybrid offload, `/dev/dri` permissions, and container GPU passthrough.
- [Networking, SSH, And Firewalls](reference/networking-ssh-and-firewalls.md) — `ss`/`ip`,
  `NetworkManager` (`nmcli`), `systemd-resolved` and `getent` vs. `dig`, `ufw`/Docker
  bypass, non-interactive SSH quoting/loops, and port forwarding.
- [Desktop, Audio, And Containers](reference/desktop-audio-and-containers.md) —
  DE-agnostic X11/Wayland session env and clipboard, PipeWire/WirePlumber (`wpctl`,
  `pactl`), Docker/Podman bind-mount UID traps, `nsenter`, and Alpine/BusyBox deltas.
