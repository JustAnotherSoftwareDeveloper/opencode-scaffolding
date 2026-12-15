# Files, Permissions, And Storage

Use this reference when `EACCES`/`EPERM`, disk-full errors, mounts, or symlink operations
fail in ways that basic `ls -l` or `du` output does not explain.

## Diagnostic Ladder For `EACCES` And `EPERM`

When a file's owner, group, and mode bits in `ls -l` look permissive yet access still
fails, check these six layers in order:

1. **Ancestor directory traverse (`+x`):** Reading or executing `/a/b/c/file` requires
   execute (`x`) permission on *every* parent directory. Run `namei -mo /full/path` to
   inspect ownership and mode bits across the entire chain (and every symlink hop).
2. **POSIX ACL mask clamping (`+` suffix in `ls -l`):** A trailing `+` means extended
   ACLs exist. Running `chmod` on an ACL-bearing file updates the **ACL mask** (not just
   the owning group), which caps effective rights for all named user and group ACL
   entries. Inspect with `getfacl <path>` and look for `#effective:---` comments; restore
   the mask with `setfacl -m mask::rwx <path>`.
3. **Immutable or append-only inode attributes (`EPERM` even as root):** If even `root`
   cannot modify or `rm -f` a file, check `lsattr <path>` for `i` (immutable) or `a`
   (append-only). Clear with `sudo chattr -i <path>` before editing.
4. **Mount flags (`noexec`, `nosuid`, `nodev`, `ro`):** Check `findmnt -T <path>` for
   `noexec` (blocks direct `execve` even on `0755` binaries/scripts) or `ro` (ext4/xfs
   often remount read-only automatically after disk I/O errors, causing `EROFS`).
5. **AppArmor Mandatory Access Control:** Even UID 0 is blocked if a confined profile
   denies the path. Check `sudo aa-status` and `journalctl -k -g DENIED` (or
   `/var/log/syslog` / `/var/log/audit/audit.log`).
6. **Capabilities and `NoNewPrivs`:** Binding ports `< 1024` or invoking privileged
   syscalls as non-root uses file capabilities (`getcap <binary>`). Copying or replacing
   a binary strips capabilities unless preserved. If `NoNewPrivs: 1` is set in
   `/proc/<pid>/status` (common in systemd sandboxes and containers), setuid bits and
   file capabilities are ignored.

## Disk Space, Inodes, And Mount Traps

- **Ghost disk space (`df` 100% full, `du` shows far less):** Two classic causes:
  - **Unlinked open files:** Deleting a log or temp file while a process still holds an
    open FD frees the directory entry, not the disk blocks. Find holders with
    `sudo lsof +L1` (or `ls -l /proc/*/fd 2>/dev/null | grep '(deleted)'`) and restart
    or signal the process to reopen/close the descriptor.
  - **Mount-over-directory:** Mounting a filesystem over a non-empty directory hides the
    original files from `du` while `df` still counts them on the underlying filesystem.
    Inspect by bind-mounting the parent filesystem temporarily (`mount --bind / /mnt/tmp`)
    and checking the unmasked directory.
- **Inode exhaustion:** `No space left on device` while `df -h` reports plenty of free
  gigabytes usually means zero free inodes (millions of tiny cache/session files). Check
  `df -i`.
- **Ext4 reserved blocks (5% default):** Non-root writes fail with `ENOSPC` when `Avail`
  hits `0` at ~95% usage while `root` can still write. Do not confuse `Avail` with
  `Size - Used`.
- **Sparse files, hard links, and CoW filesystems:** `du` reports allocated disk blocks
  (deduplicating hard links across operands), whereas `du --apparent-size` reports
  logical byte length. On copy-on-write filesystems (Btrfs, ZFS, overlayfs), snapshots
  and reflinks mean deleting a file may not free space until referencing snapshots are
  removed.
- **Cross-filesystem `mv` is not atomic:** `mv` within one mount is a single atomic
  `rename(2)`. Across filesystems (e.g., `/tmp` on `tmpfs` to `/var` on ext4), `mv` falls
  back to copy-then-unlink — breaking atomicity, hard links, and risking partial writes
  if space runs out. Stage temp files in the *destination* directory (`mktemp -p <dest>`).

## Block Devices And `/etc/fstab`

- **Inspect devices and mounts accurately:**
  - `lsblk -f` shows block devices, filesystems, labels, UUIDs, and mount points.
  - `blkid` prints authoritative partition UUIDs and `PARTUUID`s.
  - `findmnt` queries live kernel mounts (`/proc/self/mountinfo`), whereas
    `findmnt --fstab` reads `/etc/fstab`.
- **Safe `/etc/fstab` edits:**
  - Always identify partitions by `UUID=` or `PARTUUID=`, never volatile `/dev/sdX` names
    that can reorder across boots.
  - Add `nofail` (and `x-systemd.device-timeout=10s`) to non-root, external, or secondary
    mounts so a missing drive never drops boot into emergency mode.
  - Validate before rebooting with `findmnt --verify` and `sudo mount -a`.

## Symlinks And Path Resolution

- **Relative symlinks resolve from the link's directory, not `$PWD`:** `ln -s ../a
  sub/link` resolves `../a` relative to `sub/`, not the caller's working directory. Use
  `ln -sr <target> <link>` (GNU `ln --relative`) to let `ln` compute the correct relative
  path automatically.
- **Updating a symlink to a directory (`ln -sfnT`):** Plain `ln -sfn /new/dir /path/link`
  follows `/path/link` when it already points to a directory and creates a *nested*
  symlink `/new/dir` inside the old target. Always include `-T` (`--no-target-directory`):

```sh
ln -sfnT /opt/releases/v2 /opt/current
```

- **Logical vs. physical paths:** `pwd` defaults to logical (`-L`, keeping symlinks),
  while `pwd -P` and `realpath <path>` resolve all symlinks to the physical path.
