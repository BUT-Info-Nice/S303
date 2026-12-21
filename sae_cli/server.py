from __future__ import annotations

import ipaddress
import os
import re

from .config import Settings
from .runtime import CommandError, Runtime

SERVER_PACKAGES = (
    "openssh-server sudo curl wget gnupg ca-certificates ifupdown iproute2 net-tools dnsutils "
    "bind9-utils apache2 libapache2-mod-php php php-cli php-mysql php-pgsql php-gd php-mbstring "
    "php-xml php-curl php-zip php-intl mariadb-server mariadb-client phpmyadmin bind9 postfix "
    "dovecot-core dovecot-imapd dovecot-pop3d mailutils rsync quota ssl-cert git unzip composer "
    "chrony ufw fail2ban unattended-upgrades python3-systemd rsyslog procps htop vim-tiny"
).split()
SERVER_SERVICES = ("ssh", "mariadb", "apache2", "named", "postfix", "dovecot", "ufw", "fail2ban", "chrony", "rsyslog")

CONFIG_PATHS = [
    ("Apache", "/etc/apache2/sites-available/sae.conf", "VirtualHosts et Alias /api"),
    ("Apache sécurité", "/etc/apache2/conf-available/sae-security.conf", "En-têtes et durcissement HTTP"),
    ("Apache modules", "/etc/apache2/mods-enabled", "Modules rewrite, headers, ssl"),
    ("PHP", "PHPVER/apache2/php.ini", "Configuration PHP utilisée par Apache"),
    ("PHP CLI", "PHPVER/cli/php.ini", "Configuration PHP en ligne de commande"),
    ("MariaDB", "/etc/mysql/mariadb.conf.d/99-sae-server.cnf", "Paramètres serveur MariaDB"),
    ("Schéma SQL", "/usr/local/share/sae/database.sql", "Schéma chargé par l'initialisation MariaDB"),
    ("Initialisation BDD", "/usr/local/sbin/sae-init-db.sh", "Création base, compte et tables"),
    ("Service BDD", "/etc/systemd/system/sae-init-db.service", "Initialisation au premier démarrage"),
    ("phpMyAdmin", "/etc/phpmyadmin/config.inc.php", "Configuration phpMyAdmin"),
    ("BIND9", "/etc/bind/named.conf", "Configuration principale DNS"),
    ("BIND9 zones", "/etc/bind/named.conf.local", "Déclaration des zones DNS"),
    ("Zone webclient.fr", "/etc/bind/db.webclient.fr", "Enregistrements DNS SAE"),
    ("Postfix", "/etc/postfix/main.cf", "SMTP, TLS, taille maximale des mails"),
    ("Postfix services", "/etc/postfix/master.cf", "Services SMTP et submission"),
    ("Dovecot", "/etc/dovecot/conf.d/99-sae-server.conf", "IMAP/POP3, TLS et quota boîte 1 Go"),
    ("SSH", "/etc/ssh/sshd_config.d/99-sae-server.conf", "Accès SSH/SFTP et transfert de port"),
    ("UFW", "/etc/ufw/ufw.conf", "Activation du pare-feu"),
    ("UFW règles", "/etc/ufw/user.rules", "Règles IPv4 du pare-feu"),
    ("Fail2ban", "/etc/fail2ban/jail.d/sae-ssh.local", "Protection SSH contre les tentatives"),
    ("Chrony", "/etc/chrony/chrony.conf", "Synchronisation de l'horloge"),
    ("Sauvegarde", "/usr/local/sbin/sae-backup.sh", "Script rsync quotidien et rotation"),
    ("Cron sauvegarde", "/etc/cron.d/sae-backup", "Planification quotidienne à 03:00"),
    ("Quotas", "/usr/local/sbin/sae-enable-quotas.sh", "Activation des quotas disque si applicable"),
    ("Quotas systemd", "/etc/systemd/system/sae-quota.service", "Service d'activation au démarrage"),
    ("Apache logs", "/var/log/apache2/sae_error.log", "Journal d'erreurs de l'application"),
    ("Apache logs", "/var/log/apache2/sae_access.log", "Journal d'accès HTTP"),
    ("Front déployé", "/var/www/sae/front", "DocumentRoot du site statique"),
    ("API déployée", "/var/www/sae/back/public", "Point d'entrée public PHP de /api"),
    ("Configuration API", "/var/www/sae/back/config/config.php", "Connexion PDO et paramètres applicatifs"),
]


class ServerActions:
    def __init__(self, settings: Settings, runtime: Runtime):
        self.settings = settings
        self.runtime = runtime

    def _remote_or_local(self, script: str) -> None:
        if self.settings.is_server_vm:
            self.runtime.command(["bash", "-s"], input_text=script)
        else:
            self.runtime.ssh_script("server", script)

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

    def configure_domain(self) -> None:
        try:
            domain = input("Nom de domaine complet (ex. boutique.webclient.fr) : ").strip()
        except EOFError:
            return
        if not valid_domain(domain):
            self.runtime.error("Nom invalide : utilise un FQDN, par exemple boutique.webclient.fr.")
            return
        safe = domain.replace(".", "-")
        site_file = f"/etc/apache2/sites-available/sae-domain-{safe}.conf"
        self.runtime.info(f"Création d’un VirtualHost HTTP/HTTPS pour {domain}.")
        self.runtime.info("Le DNS doit déjà résoudre le nom; cette action ne modifie pas Bind.")
        if not self.runtime.confirm("Continuer ?"):
            self.runtime.info("Action annulée.")
            return
        config = f'''<VirtualHost *:80>
    ServerName {domain}
    DocumentRoot /var/www/sae/front
    <Directory /var/www/sae/front>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>
    Alias /api /var/www/sae/back/public
    <Directory /var/www/sae/back/public>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>
    ErrorLog ${{APACHE_LOG_DIR}}/sae_error.log
    CustomLog ${{APACHE_LOG_DIR}}/sae_access.log combined
</VirtualHost>
<VirtualHost *:443>
    ServerName {domain}
    DocumentRoot /var/www/sae/front
    <Directory /var/www/sae/front>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>
    Alias /api /var/www/sae/back/public
    <Directory /var/www/sae/back/public>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>
    SSLEngine on
    SSLCertificateFile /etc/ssl/certs/ssl-cert-snakeoil.pem
    SSLCertificateKeyFile /etc/ssl/private/ssl-cert-snakeoil.key
    SSLProtocol all -SSLv3 -TLSv1 -TLSv1.1
    ErrorLog ${{APACHE_LOG_DIR}}/sae_error.log
    CustomLog ${{APACHE_LOG_DIR}}/sae_access.log combined
</VirtualHost>
'''
        script = f'''set -Eeuo pipefail
site_file={sh_quote(site_file)}
tmp_file="$(mktemp)"
trap 'rm -f "$tmp_file"' EXIT
if [[ -e "$site_file" ]]; then echo "VirtualHost déjà présent : $site_file" >&2; exit 1; fi
cat >"$tmp_file" <<'SAE_VHOST'
{config}SAE_VHOST
install -o root -g root -m 0644 "$tmp_file" "$site_file"
if ! apachectl configtest; then rm -f "$site_file"; exit 1; fi
if ! a2ensite "$(basename "$site_file")"; then rm -f "$site_file"; exit 1; fi
if ! systemctl reload apache2; then a2dissite "$(basename "$site_file")" || true; rm -f "$site_file"; exit 1; fi
echo "VirtualHost activé : $site_file"
'''
        if self.settings.is_server_vm:
            self.runtime.local_sudo_script(script, label="configuration Apache")
        else:
            self.runtime.sudo_script("server", script, label="configuration Apache")

    def api_services(self, restart: bool = False) -> None:
        action = "relance" if restart else "démarrage"
        self.runtime.info(f"{action.title()} des services MariaDB et Apache.")
        command = "sudo systemctl start mariadb && sudo systemctl restart apache2" if restart else "sudo systemctl start mariadb && sudo systemctl start apache2"
        if self.settings.is_server_vm:
            self.runtime.command(["bash", "-lc", command], check=True)
        else:
            self.runtime.ssh("server", command, tty=True)
        self.runtime.ok(f"API disponible via Apache : {self.settings.api_url}")

    def test_api_urls(self, domain: str | None = None) -> None:
        test_script = self.settings.scripts_dir / "test-api-urls.sh"
        self.runtime.require_file(test_script)
        if domain is None:
            try:
                domain = input(f"Domaine à tester [{self.settings.api_test_domain}] : ").strip() or self.settings.api_test_domain
            except EOFError:
                return
        if not valid_domain(domain):
            self.runtime.error("Nom de domaine invalide.")
            return
        try:
            ipaddress.IPv4Address(self.settings.server_ip)
        except ipaddress.AddressValueError:
            self.runtime.error("SAE_SERVER_IP doit être une adresse IPv4 valide.")
            return
        self.runtime.info("Variantes API testées par GET; aucune donnée n’est modifiée.")
        if self.settings.is_server_vm:
            self.runtime.command(["bash", str(test_script), domain, self.settings.server_ip])
            return
        self.runtime.scp_to_vm("server", test_script, "/tmp/sae-test-api-urls.py.sh")
        self.runtime.ssh("server", f"bash /tmp/sae-test-api-urls.py.sh {sh_quote(domain)} {sh_quote(self.settings.server_ip)}; rc=$?; rm -f /tmp/sae-test-api-urls.py.sh; exit $rc")

    def complete_test_suite(self, *, ask_confirmation: bool = True) -> None:
        suite = self.settings.scripts_dir / "test-suite-server.sh"
        verifier = self.settings.root / "verif_server.sh"
        self.runtime.require_file(suite)
        self.runtime.require_file(verifier)
        print("\nCette suite teste uniquement le SERVEUR sae-server (pas la VM cliente) : logiciels/services, application SAE, DNS/MX, mail, quotas et ports.")
        print("Les sondes ne s’authentifient pas et n’envoient aucun message; l’API utilise GET et la BDD est lue uniquement.")
        print("Les scénarios qui créent/suppriment des données sont exclus.")
        if ask_confirmation and not self.runtime.confirm("Lancer maintenant la suite de tests ?"):
            return
        if self.settings.is_server_vm:
            self.runtime.command(["sudo", "env", "SAE_BACK_DIR=/var/www/sae/back", "SAE_FRONT_DIR=/var/www/sae/front",
                                  f"SAE_TEST_BACK_DIR={self.settings.root / 'projet/back'}", "bash", str(suite), str(verifier)])
            return
        self.runtime.scp_to_vm("server", suite, "/tmp/sae-test-suite-server.sh")
        self.runtime.scp_to_vm("server", verifier, "/tmp/sae-verif-server.sh")
        remote = "env SAE_BACK_DIR=/var/www/sae/back SAE_FRONT_DIR=/var/www/sae/front SAE_TEST_BACK_DIR=\"$HOME/S303/projet/back\" bash /tmp/sae-test-suite-server.sh /tmp/sae-verif-server.sh; rc=$?; rm -f /tmp/sae-test-suite-server.sh /tmp/sae-verif-server.sh; exit $rc"
        self.runtime.ssh("server", f"sudo {remote}", tty=True)

    def complete_api_php_test(self) -> None:
        """Run server checks, API URL checks, and DB-backed PHP suites safely."""
        test_db = os.environ.get("SAE_PHP_TEST_DB_NAME", "datamining_test").strip()
        try:
            entered = input(f"Base MariaDB de test isolée [{test_db}] : ").strip()
        except EOFError:
            return
        if entered:
            test_db = entered
        if not valid_test_database(test_db):
            self.runtime.error("Refus : le nom doit être une base dédiée se terminant par _test ou _tests (jamais datamining).")
            return

        print("\nCe parcours va lancer, dans l’ordre :")
        print("  1. La suite complète de vérifications serveur (lecture seule, sans envoi de mail).")
        print(f"  2. Les tests d’URL API par GET pour {self.settings.api_test_domain}.")
        print(f"  3. Les tests PHP SecurityTest, IntegrationTest et ApiContractTest sur {test_db}.")
        print("ATTENTION : les suites PHP avec BDD créent des clients, commandes et factures de test.")
        print(f"Elles peuvent laisser des lignes dans {test_db}; aucune donnée de datamining ne doit y être utilisée.")
        print("La base doit déjà exister, contenir le schéma SAE et être accessible avec les identifiants DB configurés sur sae-server.")
        if not self.runtime.confirm(f"Confirmer le parcours complet sur la base isolée {test_db} ?"):
            self.runtime.info("Parcours annulé; aucun test n’a été lancé.")
            return

        phases: list[tuple[str, object]] = [
            ("Suite complète du serveur", lambda: self.complete_test_suite(ask_confirmation=False)),
            ("Tests d’URL API (GET)", lambda: self.test_api_urls(domain=self.settings.api_test_domain)),
        ]
        failures: list[str] = []
        for label, action in phases:
            self.runtime.info(f"Début : {label}")
            try:
                action()
                self.runtime.ok(f"Terminé : {label}")
            except (CommandError, OSError, ValueError) as exc:
                failures.append(f"{label}: {exc}")
                self.runtime.error(f"Échec : {label}: {exc}")

        php_script = f"""set +e
cd "$HOME/S303/projet/back" || {{ echo "[ERREUR] Sources PHP du projet absentes : $HOME/S303/projet/back"; exit 2; }}
export DB_NAME={sh_quote(test_db)}
if [[ ! -f tests/run.php || ! -f tests/run-api.php ]]; then
  echo "[ERREUR] tests/run.php ou tests/run-api.php absent de /var/www/sae/back/tests."
  exit 2
fi
if ! php -r 'require "config/config.php"; $pdo=Database::instance(); $selected=$pdo->query("SELECT DATABASE()")->fetchColumn(); if ($selected !== DB_NAME) {{ fwrite(STDERR, "Base connectée différente de DB_NAME\n"); exit(1); }} echo "Base PHP isolée accessible : ".$selected.PHP_EOL;'; then
  echo "[ERREUR] Base de test inaccessible. Les suites PHP avec BDD ne sont pas lancées."
  exit 2
fi
php tests/run.php
unit_rc=$?
php tests/run-api.php
api_rc=$?
printf '\nRésultat PHP : run.php=%s, run-api.php=%s\n' "$unit_rc" "$api_rc"
(( unit_rc == 0 && api_rc == 0 ))
"""
        self.runtime.info(f"Début : suites PHP complètes avec DB_NAME={test_db}")
        try:
            if self.settings.is_server_vm:
                result = self.runtime.command(["bash", "-s"], input_text=php_script, check=False)
            else:
                result = self.runtime.ssh_script("server", php_script, check=False)
            if result.returncode:
                failures.append(f"Suites PHP complètes : code {result.returncode}")
                self.runtime.error(f"Échec des suites PHP complètes (code {result.returncode}).")
            else:
                self.runtime.ok("Tests PHP complets terminés.")
        except (CommandError, OSError, ValueError) as exc:
            failures.append(f"Suites PHP complètes: {exc}")
            self.runtime.error(f"Échec des suites PHP complètes: {exc}")

        print("\n=== Bilan du test API PHP complet ===")
        if failures:
            for failure in failures:
                print(f"[ÉCHEC] {failure}")
            self.runtime.warn(f"Parcours terminé avec {len(failures)} phase(s) en échec.")
        else:
            self.runtime.ok("Toutes les phases du test API PHP complet se sont terminées sans erreur.")


def valid_test_database(name: str) -> bool:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,62}", name):
        return False
    normalized = name.lower()
    return normalized not in {"datamining", "mysql", "sys", "information_schema", "performance_schema"} and normalized.endswith(("_test", "_tests"))


def sh_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def valid_domain(domain: str) -> bool:
    pattern = r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
    return bool(re.fullmatch(pattern, domain))
