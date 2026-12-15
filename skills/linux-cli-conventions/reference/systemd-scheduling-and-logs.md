# Systemd, Scheduling, And Logs

Use this reference when diagnosing systemd services, pre-exec failures, headless
`--user` units, scheduled tasks (`systemd` timers vs. `cron`/`anacron`), or system logs.

## Pre-Exec Exit Codes (`200–242`)

When `systemctl status` reports `code=exited, status=200` through `242`, **the target
program never started** — systemd itself failed during setup before `execve()`:

- **`200/CHDIR`:** `WorkingDirectory=` does not exist, is inaccessible to `User=`, or
  cannot be traversed.
- **`203/EXEC`:** `ExecStart=` failed to execute — usually a relative path (systemd
  requires an absolute binary path), missing `+x`, broken shebang or `\r\n` CRLF line
  endings, a `noexec` mount, or a missing dynamic linker.
- **`216/GROUP` / `217/USER`:** The configured `Group=` or `User=` does not exist or its
  credentials/home cannot be resolved.
- **`226/NAMESPACE`:** A sandboxing directive (`ProtectSystem=`, `PrivateTmp=`,
  `ReadWritePaths=`, `BindPaths=`) failed — commonly because a referenced path does not
  exist or kernel namespaces are restricted inside a container.

Decode any systemd exit code with `systemd-analyze exit-status <code>` and lint unit
syntax/references with `systemd-analyze verify <unit>`.

## Unit Lifecycle, Drop-Ins, And Service Environment

- **Prefer drop-in overrides over editing vendor units:** Never edit files under
  `/usr/lib/systemd/system/` (package upgrades overwrite them). Use `sudo systemctl edit
  <unit>` (creating `/etc/systemd/system/<unit>.d/override.conf`). To replace a
  multi-valued key like `ExecStart=`, first reset it with an empty `ExecStart=` line.
- **Always reload after unit edits:** Unit and drop-in changes have no effect until
  `sudo systemctl daemon-reload` runs (and active services need `restart`). Verify the
  merged effective unit with `systemctl cat <unit>` and query exact properties with
  `systemctl show <unit> -p MainPID -p ActiveState -p Result -p ExecMainStatus`.
- **State distinctions:** `enable` creates boot symlinks without starting the unit;
  `start` runs it now without enabling at boot; `mask` symlinks the unit to `/dev/null`
  and blocks even dependency-triggered starts.
- **Service environment surprises:** Systemd does **not** source `~/.bashrc` or
  `/etc/profile`, provides a minimal `PATH`, and ignores `/etc/security/limits.conf`.
  Declare runtime environment via `Environment=` / `EnvironmentFile=` and resource limits
  via `LimitNOFILE=`, `MemoryMax=`, etc. directly in the unit.

## `systemctl --user` Headless And `sudo` Traps

Running `systemctl --user` under `sudo`, `su`, `cron`, or a non-logged-in session fails
with `Failed to connect to bus: $DBUS_SESSION_BUS_ADDRESS and $XDG_RUNTIME_DIR not
defined`:

- **Never run `sudo systemctl --user`:** `sudo` switches UID to `0` and drops the target
  user's session environment. Target another user's manager cleanly with
  `sudo systemctl --user -M <user>@ status` or `sudo machinectl shell <user>@`.
- **Keep headless user services alive across logouts:** Without lingering, systemd stops
  the user manager and removes `/run/user/$UID` when the user logs out. Enable lingering
  once via `sudo loginctl enable-linger <user>` (verify with `loginctl show-user <user>
  -p Linger`).

## Scheduling: Systemd Timers Vs. `cron` And `anacron`

- **Prefer `systemd` timers on laptops and workstations:** Pair `<name>.timer` with a
  `Type=oneshot` `<name>.service` and set `Persistent=true` under `[Timer]` so runs
  missed while suspended or powered off execute automatically on next boot. Inspect
  schedules with `systemctl list-timers --all` and validate expressions with
  `systemd-analyze calendar "<expr>"`.
- **Classic `cron` traps:**
  - **Unescaped `%` breaks commands:** In a crontab, `%` becomes a newline and everything
    after it is fed to stdin (so `date +%F` truncates at `date +`). Always escape as
    `\%`.
  - **Default shell is `/bin/sh` (`dash`) with minimal `PATH`:** Bashisms (`[[ ]]`,
    arrays, `<(...)`) fail silently or with syntax errors unless `SHELL=/bin/bash` is set
    at the top of the crontab; always use absolute paths or set `PATH=...` explicitly.
  - **`run-parts` dot trap:** Scripts placed in `/etc/cron.daily/`, `/etc/cron.weekly/`,
    or `/etc/cron.monthly/` (driven by `anacron`/`run-parts`) are **silently skipped** if
    their filename contains a dot (e.g., `backup.sh` never runs — name it `backup` with
    mode `0755`). Verify with `run-parts --test /etc/cron.daily`.

## Logging (`journalctl`, `dmesg`, And `logrotate`)

- **Never rely solely on `systemctl status`:** It truncates lines and shows only a tiny
  tail. Query full logs with `journalctl -u <unit> -b 0 -e --no-pager` (current boot,
  jump to end, no pager) or `--since '1 hour ago'`.
- **Journal persistence and disk growth:** If `/var/log/journal` does not exist and
  `Storage=auto` in `/etc/systemd/journald.conf`, logs live in volatile `/run/log/journal`
  and vanish on reboot. Check usage with `journalctl --disk-usage` and trim safely with
  `sudo journalctl --vacuum-size=500M` (or configure `SystemMaxUse=`).
- **Kernel and file logs:** Use `dmesg -T --level=err,warn` (or `journalctl -k -b 0`)
  for human-timestamped kernel faults. Test `/etc/logrotate.d/<app>` configs with
  `sudo logrotate -d /etc/logrotate.d/<app>` before waiting for a live rotation.
