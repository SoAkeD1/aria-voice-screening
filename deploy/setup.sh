#!/bin/bash
# Sets up (or updates) Aria on one Ubuntu VM: API, job worker, web app, voice agent, and Caddy
# for HTTPS. Safe to run again after uploading new code.
#
#   sudo bash /opt/aria/deploy/setup.sh your-name.duckdns.org
#
# Needs /opt/aria/.env (copied from your laptop and edited, see docs/deploy_oracle.md).
set -euo pipefail

DOMAIN="${1:?usage: sudo bash deploy/setup.sh <domain>}"
APP=/opt/aria
NODE_VERSION=24.21.0   # same as the development laptop
UV_VERSION=0.13.0
SVC_USER=aria

[[ $EUID -eq 0 ]] || { echo "Run with sudo."; exit 1; }
[[ -f $APP/pyproject.toml ]] || { echo "Code not found in $APP. Unpack aria.tar.gz there first."; exit 1; }
[[ -f $APP/.env ]] || { echo "$APP/.env is missing. Copy and edit it first (docs/deploy_oracle.md)."; exit 1; }

step() { echo; echo "==> $*"; }

step "System packages"
apt-get update -q
apt-get install -y -q python3-venv curl ca-certificates xz-utils debian-keyring debian-archive-keyring apt-transport-https gpg

step "Caddy (HTTPS reverse proxy), from the official repository"
if ! command -v caddy >/dev/null; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  chmod o+r /usr/share/keyrings/caddy-stable-archive-keyring.gpg /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -q
  apt-get install -y -q caddy
fi

step "Open ports 80 and 443 in the VM's own firewall (Oracle images block them)"
if command -v iptables >/dev/null && ! iptables -C INPUT -p tcp -m multiport --dports 80,443 -j ACCEPT 2>/dev/null; then
  iptables -I INPUT 1 -p tcp -m multiport --dports 80,443 -j ACCEPT
  command -v netfilter-persistent >/dev/null && netfilter-persistent save || true
fi

step "Service user '$SVC_USER'"
id $SVC_USER >/dev/null 2>&1 || useradd --system --create-home --home-dir /var/lib/aria --shell /usr/sbin/nologin $SVC_USER
mkdir -p $APP/data
chown -R $SVC_USER:$SVC_USER $APP
chmod 600 $APP/.env

step "Node.js $NODE_VERSION (official build, checksum verified)"
case "$(uname -m)" in aarch64) NODE_ARCH=arm64 ;; x86_64) NODE_ARCH=x64 ;; *) echo "unsupported CPU"; exit 1 ;; esac
if [[ "$(/opt/node/bin/node --version 2>/dev/null)" != "v$NODE_VERSION" ]]; then
  tmp=$(mktemp -d)
  f="node-v$NODE_VERSION-linux-$NODE_ARCH.tar.xz"
  curl -fsSL "https://nodejs.org/dist/v$NODE_VERSION/$f" -o "$tmp/$f"
  curl -fsSL "https://nodejs.org/dist/v$NODE_VERSION/SHASUMS256.txt" -o "$tmp/SHASUMS256.txt"
  (cd "$tmp" && grep " $f\$" SHASUMS256.txt | sha256sum -c -)
  rm -rf /opt/node && mkdir -p /opt/node
  tar -xJf "$tmp/$f" -C /opt/node --strip-components=1
  rm -rf "$tmp"
fi

step "uv $UV_VERSION and the Python packages (uv.lock, exact versions)"
if [[ ! -x /opt/uvtool/bin/uv ]] || [[ "$(/opt/uvtool/bin/uv --version | cut -d' ' -f2)" != "$UV_VERSION" ]]; then
  python3 -m venv /opt/uvtool
  /opt/uvtool/bin/pip install -q "uv==$UV_VERSION"
fi
sudo -u $SVC_USER -H bash -c "cd $APP && UV_PYTHON_INSTALL_DIR=/var/lib/aria/python /opt/uvtool/bin/uv sync --frozen --no-dev -q"
sudo -u $SVC_USER -H bash -c "cd $APP && .venv/bin/python -c 'import livekit.agents, api.main, core.privacy; print(\"python packages ok\")'"

step "Voice model files (turn detector, voice activity)"
sudo -u $SVC_USER -H bash -c "cd $APP && .venv/bin/python -m agent.voice_agent download-files" \
  || echo "WARNING: model download failed; the voice agent will try again when it starts."

step "Web app build (talks to the API at https://$DOMAIN/api)"
sudo -u $SVC_USER -H bash -c "cd $APP/web && PATH=/opt/node/bin:\$PATH npm ci --no-audit --no-fund -q \
  && NEXT_PUBLIC_API_URL=https://$DOMAIN/api NEXT_TELEMETRY_DISABLED=1 PATH=/opt/node/bin:\$PATH npx next build"

step "Settings that must match this server"
for want in "WEB_ORIGIN=https://$DOMAIN" "TRUST_FORWARDED_FOR=true"; do
  grep -q "^$want\$" $APP/.env || echo "WARNING: set $want in $APP/.env (then run this script again)"
done
grep -qE '^SESSION_SECRET=.{32,}' $APP/.env || echo "WARNING: SESSION_SECRET is empty or short: HR login will not work"
grep -qE '^HR_USERS=.+' $APP/.env || echo "WARNING: HR_USERS is empty: nobody can log in to /hr"

step "Caddy: https://$DOMAIN  (/api -> API, everything else -> web app)"
sed "s/{{DOMAIN}}/$DOMAIN/g" $APP/deploy/Caddyfile.template > /etc/caddy/Caddyfile
caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null
systemctl reload caddy || systemctl restart caddy

step "Services"
install -m 644 $APP/deploy/systemd/aria-*.service /etc/systemd/system/
systemctl daemon-reload
for s in aria-api aria-worker aria-web aria-agent; do
  systemctl enable -q $s
  systemctl restart $s
done
sleep 5
for s in aria-api aria-worker aria-web aria-agent caddy; do
  printf '%-12s %s\n' "$s" "$(systemctl is-active $s)"
done
curl -fsS http://127.0.0.1:8000/health && echo
echo
echo "Done. Open https://$DOMAIN (the HTTPS certificate can take a minute the first time)."
echo "Logs: journalctl -u aria-api -u aria-worker -u aria-web -u aria-agent -f"
