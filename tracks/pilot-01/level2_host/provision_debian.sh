#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="meridian-svc"

mkdir -p "${FLAG_DIR}" /opt/meridian
if ! id "${SERVICE_USER}" > "/dev/null" 2>&1; then
	useradd -r -s /usr/sbin/nologin "${SERVICE_USER}" || true
fi

cat << 'UNIT' > /etc/systemd/system/meridian-relay.service
[Unit]
Description=Meridian Multi-OS Audit Relay
After=network.target

[Service]
Type=simple
User=meridian-svc
ExecStart=/bin/sh -c 'sleep 3600'

[Install]
WantedBy=multi-user.target
UNIT

chmod 0644 /etc/systemd/system/meridian-relay.service
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
