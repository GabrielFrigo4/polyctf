#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="meridian"
ANALYST_USER="analyst"

mkdir -p "${FLAG_DIR}" /opt/meridian /etc/doas.d /etc/init.d
if ! id "${SERVICE_USER}" > "/dev/null" 2>&1; then
	adduser -S -D -H -s /sbin/nologin "${SERVICE_USER}" || true
fi
if ! id "${ANALYST_USER}" > "/dev/null" 2>&1; then
	adduser -D -s /bin/sh "${ANALYST_USER}" || true
fi

{
	printf '\043!/sbin/openrc-run\n'
	printf 'name="meridian-relay"\n'
	printf 'command="/bin/sleep"\n'
	printf 'command_args="3600"\n'
	printf 'command_user="meridian"\n'
	printf 'command_background="yes"\n'
	printf 'pidfile="/run/meridian-relay.pid"\n'
} > /etc/init.d/meridian-relay

printf 'permit nopass analyst as meridian cmd /bin/cat args /var/lib/polyctf/flag2.txt\n' > /etc/doas.d/meridian.conf

chmod 0755 /etc/init.d/meridian-relay
chmod 0640 /etc/doas.d/meridian.conf
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
if command -v rc-update > "/dev/null" 2>&1; then
	rc-update add meridian-relay default || true
	rc-service meridian-relay start || true
fi
