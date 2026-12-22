from __future__ import annotations

from ..config import Settings
from ..runtime import Runtime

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




class ServerCommon:

    def __init__(self, settings: Settings, runtime: Runtime):
        self.settings = settings
        self.runtime = runtime


    def _remote_or_local(self, script: str) -> None:
        if self.settings.is_server_vm:
            self.runtime.command(["bash", "-s"], input_text=script)
        else:
            self.runtime.ssh_script("server", script)

