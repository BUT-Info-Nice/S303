
from .helpers import sh_quote, valid_domain

class ServerApacheMixin:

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

