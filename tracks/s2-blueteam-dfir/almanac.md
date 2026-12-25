# Almanaque: Artefatos Nativos de DFIR

| Sistema              | Logs de Autenticação                     | Persistência / Init                  | Firewall Logs                      |
| :------------------- | :--------------------------------------- | :----------------------------------- | :--------------------------------- |
| Linux (Debian/Rocky) | `journalctl -u ssh`, `/var/log/auth.log` | `/etc/systemd/system/`, `cron`       | `nftables` / `firewalld`           |
| Alpine Linux         | `/var/log/messages`                      | `/etc/init.d/`, OpenRC               | `nftables`                         |
| FreeBSD / OpenBSD    | `/var/log/auth.log`, `/var/log/authlog`  | `/usr/local/etc/rc.d/`, `/etc/rc.d/` | `pflog0` (`tcpdump -n -e -ttt -r`) |
| NetBSD               | `/var/log/authlog`                       | `/etc/rc.d/`                         | `npflog0`                          |
| OmniOS (illumos)     | `/var/adm/messages`, `/var/log/authlog`  | SMF (`svcs -a`)                      | `ipmon`                            |
