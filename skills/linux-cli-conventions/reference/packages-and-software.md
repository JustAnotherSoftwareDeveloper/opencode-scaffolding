# Packages And Software

Use this reference for Debian/Ubuntu-family package management (`apt`/`dpkg`), third-party
repositories, Flatpak sandboxes, AppImages, unmanaged local installs, and native library
diagnostics.

## APT And `dpkg` Automation And Recovery

- **Use `apt-get` / `apt-cache` in non-interactive commands:** `apt` is an interactive
  human frontend whose output format can change and prints CLI stability warnings when
  piped.
- **Prevent debconf and conffile prompts from hanging:**

```sh
sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y \
  -o Dpkg::Options::="--force-confdef" \
  -o Dpkg::Options::="--force-confold" \
  <package>
```

- **Recover broken or interrupted installs:**
  - `sudo dpkg --configure -a` finishes half-configured packages left after an aborted
    run.
  - `sudo apt-get install -f` resolves unmet dependencies after installing a local
    `.deb` (`sudo apt-get install ./pkg.deb` handles dependencies automatically; plain
    `dpkg -i` does not).
- **High-signal queries:**
  - `dpkg -S /path/to/file` identifies which installed package owns a file.
  - `dpkg -L <pkg>` lists every file installed by a package.
  - `apt-cache policy <pkg>` shows installed version, candidate version, repository
    origins, and APT pin priorities — always check this first when a version looks wrong
    or a package is "not installable."
  - `apt-mark showhold` / `apt-mark hold <pkg>` / `apt-mark unhold <pkg>` inspects or
    changes held packages.

## Repositories, Keyrings, And Pinning

- **Use `deb822` `.sources` + `/etc/apt/keyrings/`:** Store third-party repository
  signing keys as dearmored files under `/etc/apt/keyrings/<vendor>.gpg` and bind each
  repository explicitly with `Signed-By:` (in a `.sources` stanza under
  `/etc/apt/sources.list.d/` or `[signed-by=...]` in legacy `.list`). Avoid deprecated
  `apt-key` and avoid dropping keys into `/etc/apt/trusted.gpg.d/` (which trusts the key
  for *every* configured repo).
- **Check `/etc/os-release` codenames on derivative distros:** Upstream vendor scripts
  often call `lsb_release -cs` or read `VERSION_CODENAME`, which can return a derivative
  codename that 404s on an Ubuntu-targeted repo. Inspect both `VERSION_CODENAME` and
  `UBUNTU_CODENAME` in `/etc/os-release` before writing repo URLs.
- **APT pinning (`/etc/apt/preferences.d/`):** A priority `< 0` blocks a package from
  being installed at all; `> 1000` permits downgrades. When `apt-cache policy` shows
  `Candidate: (none)` despite an available repo version, inspect `/etc/apt/preferences`
  and `/etc/apt/preferences.d/`.

## Flatpak

- **Distinguish `--user` vs. `--system` scope:** `flatpak list` shows both, but
  overrides, remotes, and updates are scoped separately (`flatpak list --columns=application,installation`).
  Match the scope (`--user` or `--system`) when adding remotes or applying overrides.
- **Diagnose sandbox path and permission blocks:** Flatpak apps run inside a bubblewrap
  sandbox and cannot see arbitrary host paths (including host `/tmp`, `~/.config`, or
  arbitrary project directories) unless permitted by portals or overrides.
  - Inspect grants: `flatpak info --show-permissions <app-id>`.
  - Grant bounded host access: `flatpak override --user --filesystem=/path/to/dir:ro <app-id>`
    (or `:rw` when writes are required); inspect current overrides with
    `flatpak override --user --show <app-id>`.
  - Debug inside the app sandbox: `flatpak run --command=sh <app-id>` (note the host
    filesystem is mounted at `/run/host` when accessible, not `/`).

## Unmanaged Installs, AppImages, And Native Libraries

- **Keep unmanaged binaries out of `dpkg` territory:** Install hand-built or vendor
  tarballs under `/usr/local/` (system-wide) or `~/.local/` (per-user), never `/usr/bin`
  or `/usr/lib`, where `apt` upgrades silently overwrite or conflict with them.
- **AppImage FUSE trap:** Many AppImages require FUSE2 (`libfuse2t64` / `libfuse2`),
  which newer Ubuntu-based systems omit by default. If mounting fails (or inside
  containers without `/dev/fuse`), run `./app.AppImage --appimage-extract` and invoke
  `squashfs-root/AppRun` directly.
- **Shared library and build-header triage:**
  - `ldd <binary>` reveals missing `.so` dependencies (`not found`).
  - `ldconfig -p | grep <lib>` checks the runtime dynamic-linker cache; after dropping a
    library into `/usr/local/lib`, run `sudo ldconfig`.
  - Compiling against a system library requires its `-dev` package (headers + `.pc`
    metadata), verified via `pkg-config --cflags --libs <lib>`.
