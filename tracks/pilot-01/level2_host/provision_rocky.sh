#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="meridian-svc"
ANALYST_USER="analyst"

mkdir -p "${FLAG_DIR}" /opt/meridian /etc/sudoers.d
if ! id "${SERVICE_USER}" > "/dev/null" 2>&1; then
	useradd -r -s /usr/sbin/nologin "${SERVICE_USER}" || true
fi
if ! id "${ANALYST_USER}" > "/dev/null" 2>&1; then
	useradd -m -s /bin/sh "${ANALYST_USER}" || true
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

cat << 'SUDO' > /etc/sudoers.d/meridian
analyst ALL=(meridian-svc) NOPASSWD: /usr/bin/cat /var/lib/polyctf/flag2.txt
SUDO

chmod 0644 /etc/systemd/system/meridian-relay.service
chmod 0440 /etc/sudoers.d/meridian
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
if command -v restorecon > "/dev/null" 2>&1; then
	restorecon -RF "${FLAG_DIR}" /opt/meridian || true
fi
if command -v firewall-cmd > "/dev/null" 2>&1; then
	firewall-cmd --permanent --add-port=8081/tcp || true
	firewall-cmd --reload || true
fi
if command -v systemctl > "/dev/null" 2>&1; then
	systemctl daemon-reload || true
	systemctl enable --now meridian-relay.service || true
fi
