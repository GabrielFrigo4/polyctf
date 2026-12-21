#!/usr/bin/env sh
set -eu

FLAG_DIR="${POLYCTF_FLAG_DIR:-/var/lib/polyctf}"
SERVICE_USER="meridian"
ANALYST_USER="analyst"

mkdir -p "${FLAG_DIR}" /var/svc/manifest/site /etc/security
if ! id "${SERVICE_USER}" > "/dev/null" 2>&1; then
	useradd -s /usr/bin/false -d /var/empty "${SERVICE_USER}" || true
fi
if ! id "${ANALYST_USER}" > "/dev/null" 2>&1; then
	useradd -m -s /usr/bin/sh "${ANALYST_USER}" || true
fi

cat << 'SMF' > /var/svc/manifest/site/meridian-relay.xml
<?xml version="1.0"?>
<!DOCTYPE service_bundle SYSTEM "/usr/share/lib/xml/dtd/service_bundle.dtd.1">
<service_bundle type="manifest" name="meridian-relay">
  <service name="site/meridian-relay" type="service" version="1">
    <create_default_instance enabled="true"/>
    <exec_method type="method" name="start" exec="/usr/bin/sleep 3600" timeout_seconds="60"/>
    <exec_method type="method" name="stop" exec=":kill" timeout_seconds="60"/>
  </service>
</service_bundle>
SMF

if ! grep -q 'Meridian Audit' /etc/security/exec_attr 2> "/dev/null"; then
	printf 'Meridian Audit:solaris:cmd:::/usr/bin/cat:uid=meridian\n' >> /etc/security/exec_attr
fi
if [ -f "${FLAG_DIR}/flag2.txt" ]; then
	chown "root:${SERVICE_USER}" "${FLAG_DIR}/flag2.txt" || true
	chmod 0640 "${FLAG_DIR}/flag2.txt"
fi
if command -v svccfg > "/dev/null" 2>&1; then
	svccfg import /var/svc/manifest/site/meridian-relay.xml || true
fi
