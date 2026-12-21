#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="meridian_svc"
ANALYST_USER="analyst"

mkdir -p "${FLAG_DIR}" /usr/local/etc/rc.d /usr/local/etc
if ! pw user show "${SERVICE_USER}" > "/dev/null" 2>&1; then
	pw useradd "${SERVICE_USER}" -s /usr/sbin/nologin -d /nonexistent || true
fi
if ! pw user show "${ANALYST_USER}" > "/dev/null" 2>&1; then
	pw useradd "${ANALYST_USER}" -m -s /bin/sh || true
fi

{
	printf '\043!/bin/sh\n'
	printf '\043 PROVIDE: meridian_relay\n'
	printf '\043 REQUIRE: NETWORKING\n'
	printf '. /etc/rc.subr\n'
	printf 'name="meridian_relay"\n'
	printf 'rcvar="meridian_relay_enable"\n'
	printf 'command="/bin/sleep"\n'
	printf 'command_args="3600"\n'
	printf 'meridian_relay_user="%s"\n' "${SERVICE_USER}"
	printf 'load_rc_config "$name"\n'
	printf 'run_rc_command "$1"\n'
} > /usr/local/etc/rc.d/meridian_relay

printf 'permit nopass analyst as meridian_svc cmd /bin/cat args /var/lib/polyctf/flag2.txt\n' > /usr/local/etc/doas.conf

chmod 0755 /usr/local/etc/rc.d/meridian_relay
chmod 0640 /usr/local/etc/doas.conf
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
if command -v sysrc > "/dev/null" 2>&1; then
	sysrc meridian_relay_enable=YES || true
	service meridian_relay start || true
fi
