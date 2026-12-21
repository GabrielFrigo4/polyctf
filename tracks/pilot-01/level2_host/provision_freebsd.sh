#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="meridian_svc"

mkdir -p "${FLAG_DIR}" /usr/local/etc/rc.d
if ! pw user show "${SERVICE_USER}" > "/dev/null" 2>&1; then
	pw useradd "${SERVICE_USER}" -s /usr/sbin/nologin -d /nonexistent || true
fi

cat << 'RC' > /usr/local/etc/rc.d/meridian_relay
#!/bin/sh
# PROVIDE: meridian_relay
# REQUIRE: NETWORKING

. /etc/rc.subr

name="meridian_relay"
rcvar="meridian_relay_enable"
command="/bin/sleep"
command_args="3600"

load_rc_config "$name"
run_rc_command "$1"
RC

chmod 0755 /usr/local/etc/rc.d/meridian_relay
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
