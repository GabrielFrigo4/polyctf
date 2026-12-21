#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="_meridian"
ANALYST_USER="analyst"

mkdir -p "${FLAG_DIR}" /etc/rc.d /usr/pkg/etc
if ! userinfo -e "${SERVICE_USER}" > "/dev/null" 2>&1; then
	useradd -s /sbin/nologin -d /var/empty "${SERVICE_USER}" || true
fi
if ! userinfo -e "${ANALYST_USER}" > "/dev/null" 2>&1; then
	useradd -m -s /bin/sh "${ANALYST_USER}" || true
fi

{
	printf '\043!/bin/sh\n'
	printf '\043 PROVIDE: meridian_relay\n'
	printf '\043 REQUIRE: NETWORKING\n'
	printf '. /etc/rc.subr\n'
	printf 'name="meridian_relay"\n'
	printf 'rcvar="$name"\n'
	printf 'command="/bin/sleep"\n'
	printf 'command_args="3600"\n'
	printf 'load_rc_config "$name"\n'
	printf 'run_rc_command "$1"\n'
} > /etc/rc.d/meridian_relay

printf 'permit nopass analyst as _meridian cmd /bin/cat args /var/lib/polyctf/flag2.txt\n' > /usr/pkg/etc/doas.conf

{
	printf 'alg "icmp"\n'
	printf 'group "external" on wm0 {\n'
	printf '    pass stateful out all\n'
	printf '    pass stateful in final proto tcp to any port 22\n'
	printf '    block in all\n'
	printf '}\n'
	printf 'group default {\n'
	printf '    pass final on lo0 all\n'
	printf '    block all\n'
	printf '}\n'
} > /etc/npf.conf

chmod 0755 /etc/rc.d/meridian_relay
chmod 0640 /usr/pkg/etc/doas.conf /etc/npf.conf
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
if ! grep -q '^meridian_relay=' /etc/rc.conf 2> "/dev/null"; then
	printf 'meridian_relay=YES\n' >> /etc/rc.conf
fi
