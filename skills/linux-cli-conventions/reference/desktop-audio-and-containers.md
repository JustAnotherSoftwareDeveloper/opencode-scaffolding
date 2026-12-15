# Desktop, Audio, And Containers

Use this reference for DE-agnostic Linux desktop CLI sessions (X11/Wayland, clipboard,
`.desktop` files), PipeWire/WirePlumber audio, and Docker/Podman container pitfalls.

## DE-Agnostic Desktop CLI (X11 And Wayland)

- **Why GUI, clipboard, and notification commands fail from SSH, `cron`, or `systemd`:**
  Interactive desktop commands require the session's display and bus variables, which
  headless shells and system services do not inherit:
  - **X11:** `DISPLAY` (typically `:0`), `XAUTHORITY` (auth cookie path), and
    `DBUS_SESSION_BUS_ADDRESS` (`unix:path=/run/user/$UID/bus`).
  - **Wayland:** `WAYLAND_DISPLAY` (typically `wayland-0`), `XDG_RUNTIME_DIR`
    (`/run/user/$UID`), and `DBUS_SESSION_BUS_ADDRESS`.
  Check active session type via `echo "$XDG_SESSION_TYPE"` (or `loginctl show-session
  <id> -p Type`).
- **Clipboard CLI tools:**
  - **X11:** `xclip -selection clipboard` (without `-selection clipboard`, `xclip` writes
    to the middle-click `PRIMARY` selection instead of Ctrl+V!) or `xsel -b`.
  - **Wayland:** `wl-copy` / `wl-paste` (from `wl-clipboard`).
- **Desktop launchers and `.desktop` entries:**
  - `xdg-open <url-or-path>` opens files/URLs with the default handler (requires a live
    desktop session).
  - User `.desktop` launchers live in `~/.local/share/applications/` (system-wide in
    `/usr/local/share/applications/`). Validate syntax with `desktop-file-validate
    <file.desktop>` and refresh MIME associations with `update-desktop-database
    ~/.local/share/applications`.

## Audio (PipeWire And WirePlumber)

Modern Debian/Ubuntu-family desktops run PipeWire with WirePlumber (plus a PulseAudio
compatibility layer):

- **Native PipeWire / WirePlumber controls (`wpctl`):**
  - `wpctl status` lists sinks, sources, streams, and numeric node IDs (default device is
    marked `*`).
  - `wpctl set-default <id>` switches default output/input; `wpctl set-volume @DEFAULT_AUDIO_SINK@ 50%`
    and `wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle` control volume.
- **PulseAudio compatibility controls (`pactl`):** `pactl list short sinks` and
  `pactl list short sources` give stable machine-parseable device names for scripts.
- **Recovering wedged audio without rebooting:** Restart the user audio daemons cleanly:

```sh
systemctl --user restart pipewire pipewire-pulse wireplumber
```

## Containers And Namespaces (Docker And Podman)

- **Bind-mount UID/GID ownership trap:** Rootful Docker runs container processes as UID 0
  by default, leaving root-owned files inside host bind mounts (`./build`, `./dist`) that
  the host user cannot delete without `sudo`. Pass `--user "$(id -u):$(id -g)"` when
  running build/dev containers against host directories.
- **Rootless Podman / Docker user-namespace mapping:** Rootless containers map container
  UID 0 to your host UID and non-zero container UIDs to subordinate ranges in
  `/etc/subuid` / `/etc/subgid`. Host files owned by container non-root UIDs look owned
  by high UIDs (e.g., `100999`) on the host; clean or inspect them via `podman unshare
  chown ...` rather than `sudo`.
- **Inspect a container's namespaces from the host:** When a minimal container lacks
  `ss`, `ip`, `curl`, or `lsof`, enter its network (or mount) namespace from the host
  using the container's host PID:

```sh
pid=$(docker inspect -f '{{.State.Pid}}' <container>)
sudo nsenter -t "$pid" -n ss -ltnp
```

- **Minimal container userland delta (Alpine / BusyBox):** Commands targeting Alpine or
  distroless/BusyBox containers cannot assume GNU coreutils or Bash — `/bin/sh` is `ash`,
  and GNU flags like `grep -P`, `xargs -r`, `sed` extensions, and `ps -ef` formatting
  often differ or fail. Probe available binaries inside the image (`command -v bash`,
  `grep --version`) before running GNU-specific one-liners.
