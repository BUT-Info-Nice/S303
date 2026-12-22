from .common import CONFIG_PATHS
from .helpers import sh_quote

class ServerReportsMixin:

    def verify(self) -> None:
        verifier = self.settings.root / "verif_server.sh"
        self.runtime.require_file(verifier)
        self.runtime.info("Vérification non destructive; seules des requêtes HTTP GET locales sont émises.")
        script = verifier.read_text(encoding="utf-8")
        if self.settings.is_server_vm:
            self.runtime.command(["sudo", "bash", str(verifier)])
        else:
            self.runtime.sudo_script("server", "#!/bin/bash\nset -e\n" + script, label="vérification serveur")


    def software_report(self) -> None:
        code = r'''set +e
. /etc/os-release 2>/dev/null; echo "OS de la VM : ${PRETTY_NAME:-inconnu}"
printf 'Noyau VM : '; uname -r
packages=(openssh-server sudo curl wget gnupg ca-certificates ifupdown iproute2 net-tools dnsutils bind9-utils apache2 libapache2-mod-php php php-cli php-mysql php-pgsql php-gd php-mbstring php-xml php-curl php-zip php-intl mariadb-server mariadb-client phpmyadmin bind9 postfix dovecot-core dovecot-imapd dovecot-pop3d mailutils rsync quota ssl-cert git unzip composer chrony ufw fail2ban unattended-upgrades python3-systemd rsyslog procps htop vim-tiny)
for p in "${packages[@]}"; do
  version="$(dpkg-query -W -f='${Version}' "$p" 2>/dev/null)"
  if [[ -n "$version" ]]; then printf '%-24s %s\n' "$p" "$version"; else printf '%-24s ABSENT\n' "$p"; fi
done
printf '\nPHP runtime : '; php -r 'echo PHP_VERSION, "\n";' 2>/dev/null
printf 'Extensions PHP : '; php -m 2>/dev/null | paste -sd ',' -
printf '\nÉtat des services :\n'
for s in ssh mariadb apache2 named postfix dovecot ufw fail2ban chrony rsyslog; do
  printf '%-12s actif=%-10s démarrage=%s\n' "$s" "$(systemctl is-active "$s" 2>/dev/null)" "$(systemctl is-enabled "$s" 2>/dev/null)"
done
'''
        print("\n=== Logiciels installés pour la VM serveur uniquement ===")
        self._remote_or_local(code)


    def config_paths(self) -> None:
        php_version_script = "php -r 'echo PHP_MAJOR_VERSION, \".\", PHP_MINOR_VERSION;' 2>/dev/null || echo 8.2"
        code = f"phpver=$({php_version_script})\n"
        print("\n=== Fichiers de configuration des logiciels du serveur (chemins uniquement) ===")
        for software, path, purpose in CONFIG_PATHS:
            if "PHPVER" in path:
                path_expr = f'"/etc/php/$phpver{path.split("PHPVER", 1)[1]}"'
            else:
                path_expr = sh_quote(path)
            code += (
                f"if [[ -e {path_expr} || -L {path_expr} ]]; then "
                f"printf '[OK]      %-18s %-58s %s\\n' {sh_quote(software)} {path_expr} {sh_quote(purpose)}; "
                f"else printf '[ABSENT]  %-18s %-58s %s\\n' {sh_quote(software)} {path_expr} {sh_quote(purpose)}; fi\n"
            )
        self._remote_or_local(code)

