from __future__ import annotations

import os
from pathlib import Path

from .common import SetupState, enable, log, run, write_file

SECURITY_CONF = '''ServerTokens Prod
ServerSignature Off
TraceEnable Off
Header always set X-Content-Type-Options "nosniff"
Header always set X-Frame-Options "SAMEORIGIN"
Header always set Referrer-Policy "strict-origin-when-cross-origin"

<FilesMatch "^\\.">
    Require all denied
</FilesMatch>
'''

VHOST = '''<VirtualHost *:80>
    ServerName webclient.fr
    ServerAlias sae-server sae-server.webclient.fr 192.168.56.10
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
    ErrorLog ${APACHE_LOG_DIR}/sae_error.log
    CustomLog ${APACHE_LOG_DIR}/sae_access.log combined
</VirtualHost>

<VirtualHost *:443>
    ServerName webclient.fr
    ServerAlias sae-server sae-server.webclient.fr 192.168.56.10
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
    ErrorLog ${APACHE_LOG_DIR}/sae_error.log
    CustomLog ${APACHE_LOG_DIR}/sae_access.log combined
</VirtualHost>
'''

PLACEHOLDER = '''<!doctype html>
<html lang="fr">
<head><meta charset="utf-8"><title>DataMining</title></head>
<body><h1>DataMining</h1>
<p>La pile serveur SAE S3.01 est prête. Déployez les dossiers <code>front/</code> et <code>back/</code> du projet.</p>
</body></html>
'''


def configure_apache(state: SetupState) -> None:
    if state.done("apache"):
        log("Apache, PHP et phpMyAdmin déjà configurés — ignorés.")
        return
    log("Configuration d'Apache, PHP et phpMyAdmin")
    run("a2enmod", "rewrite", "headers", "ssl")
    for directory in ("/var/www/sae/front/client", "/var/www/sae/back/public",
                      "/var/www/sae/storage/invoices", "/var/log/sae"):
        Path(directory).mkdir(mode=0o755, parents=True, exist_ok=True)
    index = Path("/var/www/sae/front/index.html")
    if not index.exists():
        write_file(index, PLACEHOLDER)
    storage = Path("/var/www/sae/back/storage")
    if not storage.exists() and not storage.is_symlink():
        storage.symlink_to("../storage")
    write_file(Path("/etc/apache2/conf-available/sae-security.conf"), SECURITY_CONF)
    run("a2enconf", "sae-security")
    write_file(Path("/etc/apache2/sites-available/sae.conf"), VHOST)
    run("a2dissite", "000-default", check=False)
    run("a2ensite", "sae")
    phpmyadmin = Path("/etc/phpmyadmin/apache.conf")
    if phpmyadmin.is_file():
        link = Path("/etc/apache2/conf-available/phpmyadmin.conf")
        link.unlink(missing_ok=True)
        link.symlink_to(phpmyadmin)
        run("a2enconf", "phpmyadmin")
    run("apache2ctl", "configtest")
    enable("apache2")
    os.chown("/var/www/sae", 0, 0)
    for root, dirs, files in os.walk("/var/www/sae"):
        os.chown(root, 0, 0)
        os.chmod(root, 0o755)
        for name in files:
            path = Path(root) / name
            if not path.is_symlink():
                os.chown(path, 0, 0)
                os.chmod(path, 0o644)
    for directory in ("/var/www/sae/storage", "/var/www/sae/storage/invoices", "/var/log/sae"):
        os.chown(directory, 33, 33)
    os.chmod("/var/www/sae/storage", 0o770)
    os.chmod("/var/www/sae/storage/invoices", 0o770)
    state.mark("apache")
