#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="_meridian"
ANALYST_USER="analyst"

mkdir -p "${FLAG_DIR}" /etc/rc.d
if ! userinfo -e "${SERVICE_USER}" > "/dev/null" 2>&1; then
	useradd -s /sbin/nologin -d /var/empty "${SERVICE_USER}" || true
fi
if ! userinfo -e "${ANALYST_USER}" > "/dev/null" 2>&1; then
	useradd -m -s /bin/ksh "${ANALYST_USER}" || true
fi

{
	printf '\043!/bin/ksh\n'
	printf 'daemon="/bin/sleep"\n'
	printf 'daemon_flags="3600"\n'
	printf 'daemon_user="_meridian"\n'
	printf '. /etc/rc.d/rc.subr\n'
	printf 'rc_cmd "$1"\n'
} > /etc/rc.d/meridian_relay

printf 'permit nopass analyst as _meridian cmd /bin/cat args /var/lib/polyctf/flag2.txt\n' > /etc/doas.conf

{
	printf 'set skip on lo0\n'
	printf 'block return in all\n'
	printf 'pass out all keep state\n'
	printf 'pass in on egress proto tcp to port 22 keep state\n'
} > /etc/pf.conf

chmod 0755 /etc/rc.d/meridian_relay
chmod 0600 /etc/doas.conf /etc/pf.conf
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
if command -v rcctl > "/dev/null" 2>&1; then
	rcctl enable meridian_relay || true
	rcctl start meridian_relay || true
fi
if command -v pfctl > "/dev/null" 2>&1; then
	pfctl -f /etc/pf.conf || true
fi
