# Almanaque: Fronteiras de Privilégio Local

- **Delegação mínima**: substitua wildcards em `/etc/sudoers`, `/etc/doas.conf` (`0600`) ou `/etc/security/exec_attr` por caminhos absolutos e argumentos fixos.
- **Agendadores**: scripts executados por `root` em `cron`, `systemd.timer`, `periodic` ou SMF nunca podem ser graváveis por grupo/outros (`chmod 0750` ou `0700`).
- **Montagens defensivas**: monte `/tmp` e `/var/tmp` com `nosuid,noexec,nodev` e remova capabilities desnecessárias (`setcap -r`).
