#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="_meridian"

mkdir -p "${FLAG_DIR}" /etc/rc.d
if ! userinfo -e "${SERVICE_USER}" > "/dev/null" 2>&1; then
	useradd -s /sbin/nologin -d /var/empty "${SERVICE_USER}" || true
fi

cat << 'RC' > /etc/rc.d/meridian_relay
#!/bin/ksh
daemon="/bin/sleep"
daemon_flags="3600"
daemon_user="_meridian"

. /etc/rc.d/rc.subr

rc_cmd "$1"
RC

chmod 0755 /etc/rc.d/meridian_relay
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
