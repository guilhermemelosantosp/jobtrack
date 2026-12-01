# Server setup runbook

Home server for JobTrack: Ubuntu Server 26.04 LTS on a laptop, on Wi-Fi.
Every change uses a **drop-in file** instead of editing the package's main config,
so upgrades never overwrite it. After each change, verify the **effective** config.

> Drop-in precedence differs per program:
> - **sshd:** first match wins → name files `01-…`
> - **NetworkManager, APT:** last file wins → name files `zz-…` / higher numbers
> - **fail2ban:** `.local` overrides `.conf`

## 1. Base

```bash
sudo timedatectl set-timezone America/Sao_Paulo
```

## 2. SSH: key-only, no root login

`/etc/ssh/sshd_config.d/01-hardening.conf` (must sort before `50-cloud-init.conf`,
which sets `PasswordAuthentication yes`):

```
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
PubkeyAuthentication yes
```

```bash
sudo sshd -t                     # validate syntax
sudo sshd -T | grep -E '^(passwordauthentication|permitrootlogin)'
sudo systemctl reload ssh        # keep the current session open while testing
```

Test from the client: `ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password <host>`
must return `Permission denied (publickey)`.

## 3. Laptop as a server: ignore lid, no suspend

`/etc/systemd/logind.conf.d/10-server-lid.conf`:

```
[Login]
HandleLidSwitch=ignore
HandleLidSwitchExternalPower=ignore
HandleLidSwitchDocked=ignore
```

```bash
sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
sudo systemctl restart systemd-logind
```

## 4. Wi-Fi power saving off

Wi-Fi is managed by NetworkManager. The package ships `default-wifi-powersave-on.conf`
(`wifi.powersave=3`), so the override must sort **after** it.

`/etc/NetworkManager/conf.d/zz-wifi-powersave-off.conf`:

```
[connection]
wifi.powersave = 2
```

```bash
NetworkManager --print-config | grep -iB2 powersave   # expect wifi.powersave=2
iw dev wlp1s0 get power_save                          # after reboot: off
```

Result: LAN latency went from ~51 ms average (sawtooth up to 110 ms) to ~1 ms.

## 5. Firewall (ufw)

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 192.168.3.0/24 to any port 22 proto tcp comment 'SSH from home LAN'
sudo ufw enable
```

> ⚠️ Docker-published ports bypass ufw (Docker writes its own `iptables` rules).
> Port 8000 is reachable from the LAN even though ufw does not allow it.
> The router has no port forwarding; public access will go through a proxy/tunnel (Phase 6).

## 6. fail2ban

`/etc/fail2ban/jail.d/sshd.local`:

```
[sshd]
enabled  = true
backend  = systemd
maxretry = 5
findtime = 10m
bantime  = 1h
```

```bash
sudo systemctl enable --now fail2ban
sudo fail2ban-client status sshd
sudo fail2ban-client set sshd unbanip <ip>   # if you lock yourself out (console access)
```

## 7. Automatic security updates

`/etc/apt/apt.conf.d/20auto-upgrades` must contain `"1"` for both periodic options
(`sudo dpkg-reconfigure -plow unattended-upgrades`).

`/etc/apt/apt.conf.d/52unattended-upgrades-local`:

```
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "04:00";
```

```bash
apt-config dump | grep -i automatic-reboot
sudo unattended-upgrade --dry-run --debug 2>&1 | tail
```

Only security updates are applied automatically; Docker packages are upgraded manually.

## 8. Docker

Docker Engine + Compose plugin from the official Docker repository.
User in the `docker` group (equivalent to root — trusted users only).

```bash
cp .env.example .env    # set POSTGRES_PASSWORD with: openssl rand -hex 24
docker compose -f deploy/compose.yml up -d --build
```

`restart: unless-stopped` + Docker enabled at boot → the stack comes back after reboots
and power outages. Shut down cleanly with `sudo shutdown -h now`.
