# Networking, SSH, And Firewalls

Use this reference for Linux socket/route inspection, `NetworkManager`, `systemd-resolved`
and NSS resolution, `ufw`/Docker firewall traps, and non-interactive SSH automation.

## Sockets, Routes, And Bind Addresses

- **`ss` hides listening sockets by default:** Plain `ss` prints only established
  non-listening sockets. Use:
  - `ss -ltnp` — listening TCP sockets, numeric ports, owning process.
  - `ss -lunp` — listening UDP sockets, numeric ports, owning process.
  Seeing PIDs/process names for sockets owned by other users requires `sudo` (or
  `CAP_NET_ADMIN`).
- **Bind-address reachability trap:** A service bound to `127.0.0.1:8080` or `[::1]:8080`
  is reachable only from the same network namespace (not from LAN or other containers).
  `0.0.0.0` listens on all IPv4 interfaces; `[::]` listens on IPv6 (and IPv4 too unless
  `IPV6_V6ONLY` is set).
- **Query exact routing decisions:** Use `ip -br a` for compact interface addresses and
  `ip route get <dest-ip>` to see the exact interface, gateway, and source IP the kernel
  will choose instead of eyeballing `ip route show`.

## DNS, NSS, And `systemd-resolved`

- **`dig` and `nslookup` do not match application resolution:** Both query DNS servers
  directly, bypassing `/etc/nsswitch.conf`, `/etc/hosts`, mDNS, and split-DNS rules.
  Test what programs actually resolve with `getent ahosts <hostname>`.
- **Never hand-edit a managed `/etc/resolv.conf`:** On `systemd-resolved` systems,
  `/etc/resolv.conf` is a symlink to `/run/systemd/resolve/stub-resolv.conf`
  (`127.0.0.53`), so manual edits get overwritten. Inspect active per-link DNS servers
  and domains with `resolvectl status` and test queries via `resolvectl query <host>`.
  Configure persistent DNS via `nmcli` or drop-ins in `/etc/systemd/resolved.conf.d/`.

## `NetworkManager` And Firewalls (`ufw` / `nftables`)

- **Managing connections with `nmcli`:** Check link state with `nmcli device status` and
  profiles with `nmcli connection show`. After modifying a connection (`nmcli con modify
  <name> ...`), reactivate it (`nmcli con up <name>`) so the changes take effect.
- **Inspecting firewalls:** Check `sudo ufw status verbose` (rules + defaults) and
  `sudo ufw show raw` (or `sudo nft list ruleset`) to see the actual kernel ruleset.
- **Docker bypasses `ufw` by default:** Docker inserts `iptables` NAT and `FORWARD`
  rules ahead of `ufw`'s `INPUT` chain, so `docker run -p 8080:80` exposes port `8080`
  to the network even when `ufw` defaults to deny incoming. Bind internal container ports
  to loopback (`-p 127.0.0.1:8080:80`) or enforce rules in the `DOCKER-USER` chain.

## Non-Interactive SSH Pitfalls

- **Double shell expansion:** `ssh host echo $USER` expands `$USER` *locally* before SSH
  connects; SSH then joins all arguments with spaces and hands them to the remote shell.
  Quote remote variables or feed multi-line commands via a single-quoted heredoc so the
  local shell performs zero expansion:

```sh
ssh -o BatchMode=yes host 'bash -s' <<'EOF'
set -euo pipefail
echo "Remote user: $USER on $(hostname)"
EOF
```

- **Stdin drain inside `while read` loops:** `ssh` reads stdin by default and consumes
  every remaining line from a redirected loop, causing the loop to stop after iteration
  one. Always pass `ssh -n` (or `< /dev/null`) inside loops:

```sh
while IFS= read -r host; do
  ssh -n -o BatchMode=yes "$host" 'uptime'
done < hosts.txt
```

- **Prevent hangs and ambiguous host-key behavior:** Always set `-o BatchMode=yes` (fail
  immediately instead of hanging for a password/passphrase) and `-o ConnectTimeout=10` in
  automated commands. Use `-o StrictHostKeyChecking=yes` (or `accept-new` for first-time
  provisioning) rather than `no`.
- **Non-login remote `PATH`:** `ssh host <cmd>` starts a non-login, non-interactive
  shell that skips `~/.profile` and `~/.bash_profile`, so tools in `~/.local/bin`, `nvm`,
  or `pyenv` are often missing from `PATH`. Invoke full paths or export `PATH` explicitly.
- **`ControlMaster` multiplexing traps:** If the underlying network drops, a stale
  control socket hangs subsequent SSH commands until cleared (`ssh -O check <host>` /
  `ssh -O exit <host>`). Multiplexed channels also inherit the master connection's
  forwarding and environment state.
- **Port forwarding safety:** Combine `-N` (no remote shell) with an explicit loopback
  bind (`ssh -N -L 127.0.0.1:8443:127.0.0.1:443 gateway`) so server or client
  `GatewayPorts` settings never expose a local tunnel on `0.0.0.0`.
