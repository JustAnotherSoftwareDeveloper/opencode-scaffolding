# Processes, Users, And Security

Use this reference for Linux process states, signals, memory and cgroup OOM diagnosis,
resource limits, user/group management, `sudoers.d` rules, TLS trust, and AppArmor.

## Processes, Signals, And Exit Codes

- **Signal exit code formula (`128 + N`):**
  - `130` (`128 + 2`): `SIGINT` (interrupt).
  - `137` (`128 + 9`): `SIGKILL` (external `kill -9` or OOM killer).
  - `139` (`128 + 11`): `SIGSEGV` (segfault).
  - `141` (`128 + 13`): `SIGPIPE` (broken pipe).
  - `143` (`128 + 15`): `SIGTERM` (graceful termination).
- **Unkillable process states (`Z` and `D`):**
  - **Zombie (`Z`):** Already dead and only holding a process-table entry until its
    parent calls `wait()`. Sending `kill -9` to a zombie does nothing; signal or restart
    its parent PID (`ps -o pid,ppid,stat,comm -p <pid>`).
  - **Uninterruptible sleep (`D`):** Blocked inside kernel I/O (stalled NFS mount, failing
    disk, buggy driver). Even `SIGKILL` is deferred until the kernel call returns.
- **Process argument exposure:** `/proc/<pid>/cmdline` is NUL-delimited and readable by
  other local users on default mounts. Never pass passwords, API keys, or tokens as CLI
  flags; supply them via stdin, file descriptor, environment file (`0600`), or config file.

## Memory, Cgroup v2 OOM, And Resource Limits

- **Read `available`, not `free`, in `free -h`:** Linux fills unused RAM with reclaimable
  page cache and buffers, so low `free` is normal and healthy. Memory pressure begins
  when **`available`** drops low or swap thrashing spikes (`vmstat 1` `si`/`so`).
- **Cgroup OOM kill while host RAM is free:** A systemd service or container can be
  killed with status `137` (`SIGKILL`) even when the host has gigabytes of available RAM
  if it breaches its cgroup `MemoryMax=` (or an ancestor slice limit, which child cgroups
  cannot override). Verify via:

```sh
systemctl show <unit> -p MemoryCurrent -p MemoryPeak -p MemoryMax -p OOMPolicy
journalctl -k -g 'oom-kill|Out of memory' --no-pager
```

  Inspect exact cgroup v2 counters in `/sys/fs/cgroup/<slice>/<unit>/memory.events`
  (`oom_kill` > 0 confirms a cgroup OOM event).
- **Three separate limit layers:**
  - `ulimit` applies only to the current shell and its future children.
  - `/etc/security/limits.conf` (and `limits.d/`) applies only to PAM login sessions,
    **not** systemd services.
  - Systemd services use unit directives (`LimitNOFILE=`, `LimitNPROC=`).
  Verify any running process's actual effective limits in `/proc/<pid>/limits`.

## Users And Groups

- **Never omit `-a` with `usermod -G`:** `sudo usermod -G docker alice` **replaces**
  every supplementary group `alice` belonged to, silently stripping `sudo` access. Always
  append with `-aG`:

```sh
sudo usermod -aG render,video alice
```

- **Group changes do not affect existing shells or GUI sessions:** A newly added group
  takes effect only in a fresh login session (or temporarily inside one terminal via
  `newgrp <group>`). Inspect live session groups with `id` vs. configured groups in
  `/etc/group` with `id <user>`.
- **High-privilege workstation groups:** Adding a user to `docker` or `lxd` grants
  root-equivalent host access (via host bind mounts). Hardware groups like `video`,
  `render` (`/dev/dri`, `/dev/kfd`), `dialout` (serial/USB TTY), and `plugdev` grant
  direct device access without full `sudo`.

## `sudo` And `/etc/sudoers.d/`

- **Silent filename ignore rule:** `sudo` skips any file in `/etc/sudoers.d/` whose name
  contains a dot (`.`) or ends with a tilde (`~`). Naming a drop-in `99-ops.conf` makes
  `sudo` ignore it silently — use `99-ops` with mode `0440` owned by `root:root`.
- **Always syntax-check before saving:** Edit via `sudo visudo -f /etc/sudoers.d/99-ops`
  or validate with `sudo visudo -cf /etc/sudoers.d/99-ops` so a syntax error never locks
  out `sudo`.
- **Root shell modes:** `sudo -i` starts a clean root login shell (`HOME=/root`);
  `sudo -s` starts a root shell keeping parts of the caller's environment; `sudo -E`
  preserves user env vars only where `sudoers` permits `SETENV`.

## Keys, Local TLS Trust, And AppArmor

- **SSH permission checks:** `ssh` and `sshd` refuse keys if `~/.ssh` is wider than
  `0700`, private keys are wider than `0600`, or `$HOME` is group/world-writable.
- **System CA trust store (Debian/Ubuntu):** Copy custom PEM root/intermediate
  certificates into `/usr/local/share/ca-certificates/` with a **`.crt` extension** and
  run `sudo update-ca-certificates`. Files ending in `.pem` are silently ignored.
- **AppArmor diagnostics:** When a confined daemon hits unexpected `EACCES`, check
  `sudo aa-status` and `journalctl -k -g DENIED --no-pager` before altering file modes.
  Adjust the profile under `/etc/apparmor.d/local/` rather than disabling AppArmor
  system-wide.
