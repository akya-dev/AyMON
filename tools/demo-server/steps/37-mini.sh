#!/usr/bin/env bash
# The AyMONmini page, mini.<domain>: a simulated board per visitor with a real shell.
# Only when demo.env names the simulator (MINI_SIM); without it everything of it is taken away.
# The page opens only when the box holds on this machine (bin/aymon-mini-wall).
set -euo pipefail
. /opt/aymon-demo/kit/lib.sh
load_env
units=(aymon-mini-ws.service aymon-mini-box.socket)
SYS=/etc/systemd/system

if [ -z "$MINI_SIM" ]; then
    if [ -e "$SYS/aymon-mini-box.socket" ]; then
        systemctl disable --now "${units[@]}" >/dev/null 2>&1 || true
        rm -f "$SYS"/aymon-mini-{box.socket,box@.service,ws.service} "$SYS/aymon-mini.slice"
        systemctl daemon-reload
    fi
    rm -rf "$MINI"
    note "no AyMONmini page (MINI_SIM is empty)"; exit 0
fi
[ -x "$MINI_SIM" ] || die "MINI_SIM=$MINI_SIM is not a program"
export DEBIAN_FRONTEND=noninteractive
dpkg -s python3-websockets >/dev/null 2>&1 || apt-get install -y -q --no-install-recommends python3-websockets

# closed while it is being changed
systemctl stop "${units[@]}" 2>/dev/null || true
rm -rf "$MINI"
install -d -m 0755 "$MINI" "$MINI/app" "$MINI"/root/{app,work,usr,lib,lib64,proc,sys,dev,run,tmp,var,etc}
install -m 0755 "$MINI_SIM" "$MINI/app/mini_sim"
install -m 0755 "$KIT/bin/aymon-mini-box" "$MINI/app/box"
cp -r "$KIT/files/mini/prj" "$MINI/app/prj"
cp -r "$KIT/files/mini/www" "$MINI/www"
chown -R root:root "$MINI"; chmod -R u=rwX,go=rX "$MINI"
install -m 0644 "$KIT"/systemd/aymon-mini-box.socket "$KIT"/systemd/aymon-mini-box@.service "$KIT"/systemd/aymon-mini.slice "$SYS/"
pf=""; [ "$HTTPS_PORT" = 443 ] || pf=":$HTTPS_PORT"
sed "s#@ORIGIN@#https://mini.$DEMO_DOMAIN$pf#" "$KIT/systemd/aymon-mini-ws.service.in" >"$SYS/aymon-mini-ws.service"
systemctl daemon-reload

if ! "$KIT/bin/aymon-mini-wall"; then
    systemctl disable "${units[@]}" >/dev/null 2>&1 || true
    die "a box can be left on this machine: the AyMONmini page stays closed"
fi
systemctl enable --now "${units[@]}" >/dev/null 2>&1
systemctl is-active --quiet "${units[@]}" || die "the AyMONmini page's units do not run -- journalctl -u aymon-mini-ws"
note "AyMONmini page: units up"
