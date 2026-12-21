#!/usr/bin/env bash
# Suite de diagnostic système, sans modification volontaire des données.
# Les contrôles de configuration suivent les outils officiels Apache, BIND,
# MariaDB et Postfix; le rapport applicatif complet est délégué à verif_server.sh.
set -uo pipefail

BACK_DIR="${SAE_BACK_DIR:-/var/www/sae/back}"
TEST_BACK_DIR="${SAE_TEST_BACK_DIR:-$BACK_DIR}"
FRONT_DIR="${SAE_FRONT_DIR:-/var/www/sae/front}"
VERIFY_SCRIPT="${1:-/usr/local/sbin/verif_server.sh}"
PASS=0 WARN=0 FAIL=0
TMP_OUT="$(mktemp)"
trap 'rm -f "$TMP_OUT"' EXIT

ok() { printf '[OK]       %s\n' "$*"; PASS=$((PASS + 1)); }
warn() { printf '[ATTENTION] %s\n' "$*"; WARN=$((WARN + 1)); }
fail() { printf '[ÉCHEC]    %s\n' "$*"; FAIL=$((FAIL + 1)); }
check() {
  local label="$1"; shift
  if "$@" >"$TMP_OUT" 2>&1; then
    ok "$label"
  else
    fail "$label"
    sed -n '1,5p' "$TMP_OUT" | sed 's/^/           /'
  fi
}
check_if_available() {
  local binary="$1" label="$2"; shift 2
  if command -v "$binary" >/dev/null 2>&1; then check "$label" "$@"; else warn "$label — commande $binary absente."; fi
}

printf '=== Suite complète de vérifications serveur SAE (lecture seule) ===\n'
printf 'Hôte : %s | Backend : %s | Front : %s\n\n' "$(hostname -f 2>/dev/null || hostname)" "$BACK_DIR" "$FRONT_DIR"

printf '\n--- Vérificateur SAE existant : configuration, logiciel, MVC, API GET, SQL SELECT ---\n'
if [[ -x "$VERIFY_SCRIPT" || -f "$VERIFY_SCRIPT" ]]; then
  SAE_BACK_DIR="$BACK_DIR" SAE_FRONT_DIR="$FRONT_DIR" bash "$VERIFY_SCRIPT"
  verifier_rc=$?
  (( verifier_rc == 0 )) && ok 'Vérificateur SAE détaillé terminé sans échec bloquant.' || fail "Vérificateur SAE détaillé terminé avec code $verifier_rc."
else
  warn "Vérificateur SAE introuvable : $VERIFY_SCRIPT"
fi

printf '\n--- Tests ciblés des logiciels et des services ---\n'
check_if_available apache2ctl 'Apache : syntaxe et chargement de configuration' apache2ctl configtest
check_if_available sshd 'OpenSSH : syntaxe de sshd_config' sshd -t
check_if_available named-checkconf 'BIND : configuration named.conf' named-checkconf
if command -v named-checkzone >/dev/null 2>&1 && [[ -f /etc/bind/db.webclient.fr ]]; then
  check 'BIND : intégrité de la zone webclient.fr' named-checkzone webclient.fr /etc/bind/db.webclient.fr
else
  warn 'BIND : named-checkzone ou le fichier de zone webclient.fr absent.'
fi
if command -v dig >/dev/null 2>&1; then
  check 'DNS : réponse A locale pour webclient.fr' bash -c 'dig @127.0.0.1 webclient.fr A +time=2 +tries=1 +short | grep -qE "^[0-9]+(\.[0-9]+){3}$"'
else
  warn 'DNS : dig absent, requête de résolution ignorée.'
fi
if command -v mariadb-admin >/dev/null 2>&1; then
  check 'MariaDB : serveur répond au ping local' mariadb-admin ping --silent
else
  warn 'MariaDB : mariadb-admin absent.'
fi
if command -v mariadb >/dev/null 2>&1; then
  check 'MariaDB : requête SELECT 1 (lecture seule)' mariadb -uroot -Nse 'SELECT 1'
  if command -v mariadb-check >/dev/null 2>&1; then
    check 'MariaDB : contrôle cohérence non réparateur du schéma datamining' mariadb-check --check datamining
  elif command -v mysqlcheck >/dev/null 2>&1; then
    check 'MariaDB : contrôle cohérence non réparateur du schéma datamining' mysqlcheck --check datamining
  else
    warn 'MariaDB : utilitaire de vérification des tables absent.'
  fi
else
  warn 'MariaDB : client mariadb absent.'
fi
check_if_available postfix 'Postfix : vérification de la configuration et des permissions' postfix check
check_if_available postconf 'Postfix : paramètres explicites lisibles' postconf -n
check_if_available doveconf 'Dovecot : configuration effective valide' doveconf -n

printf '\n--- Messagerie : limites, DNS, ports et négociation TLS sans envoi de mail ---\n'
if command -v postconf >/dev/null 2>&1; then
  check 'SMTP : taille maximale configurée à 5 Mio (5 242 880 octets)' bash -c '[[ "$(postconf -h message_size_limit 2>/dev/null)" == 5242880 ]]'
  check 'SMTP submission : TLS obligatoire sur le service 587' bash -c 'postconf -P 2>/dev/null | tr -d "[:space:]" | grep -Eqi "submission/inet/smtpd_tls_security_level=encrypt"'
  check 'SMTP submission : authentification SASL activée' bash -c 'postconf -P 2>/dev/null | tr -d "[:space:]" | grep -Eqi "submission/inet/smtpd_sasl_auth_enable=yes"'
  check 'SMTP : Postfix pointe sur le certificat snakeoil du labo' bash -c '[[ "$(postconf -h smtpd_tls_cert_file 2>/dev/null)" == /etc/ssl/certs/ssl-cert-snakeoil.pem ]]'
  check 'SMTP : Postfix pointe sur la clé snakeoil du labo' bash -c '[[ "$(postconf -h smtpd_tls_key_file 2>/dev/null)" == /etc/ssl/private/ssl-cert-snakeoil.key ]]'
  check 'SMTP : certificat et clé privés existent et sont valides' bash -c 'openssl x509 -in /etc/ssl/certs/ssl-cert-snakeoil.pem -noout -checkend 0 >/dev/null && openssl pkey -in /etc/ssl/private/ssl-cert-snakeoil.key -noout -check >/dev/null 2>&1'
else
  warn 'SMTP : paramètres Postfix détaillés non vérifiés (postconf absent).'
fi
if [[ -r /etc/dovecot/conf.d/99-sae-server.conf ]]; then
  check 'IMAP/POP : chiffrement Dovecot requis' grep -Eq '^[[:space:]]*ssl[[:space:]]*=[[:space:]]*required' /etc/dovecot/conf.d/99-sae-server.conf
  check 'Boîtes : Maildir configuré comme stockage' grep -Eq '^[[:space:]]*mail_location[[:space:]]*=[[:space:]]*maildir:' /etc/dovecot/conf.d/99-sae-server.conf
  check 'Quota boîte : limite de stockage de 1 Gio' grep -Eq 'quota_rule[[:space:]]*=[[:space:]]*\*:storage=1G' /etc/dovecot/conf.d/99-sae-server.conf
else
  warn 'Dovecot : fichier de configuration SAE absent; limites et stockage non vérifiés.'
fi
mail_dns_mx() { dig @127.0.0.1 webclient.fr MX +time=2 +tries=1 +short | grep -qi 'mail\.webclient\.fr'; }
mail_dns_a() { dig @127.0.0.1 mail.webclient.fr A +time=2 +tries=1 +short | grep -qE '^[0-9]+(\.[0-9]+){3}$'; }
if command -v dig >/dev/null 2>&1; then
  check 'DNS mail : enregistrement MX vers mail.webclient.fr' mail_dns_mx
  check 'DNS mail : hôte mail.webclient.fr résolu en IPv4' mail_dns_a
fi
port_is_listening() { ss -H -ltn | awk -v port="$1" '$4 ~ (":" port "$") {found=1} END {exit !found}'; }
if command -v ss >/dev/null 2>&1; then
  for port in 25 587 143 993 110 995; do
    check "Messagerie : port TCP $port à l’écoute" port_is_listening "$port"
  done
else
  warn 'Messagerie : ss absent, ports d’écoute ignorés.'
fi
probe_smtp_submission() {
  python3 - <<'PY'
import smtplib, ssl
smtp = smtplib.SMTP('127.0.0.1', 587, timeout=8)
code, _ = smtp.ehlo('sae-test.invalid')
if code != 250 or not smtp.has_extn('starttls'):
    raise SystemExit('EHLO ne publie pas STARTTLS')
smtp.starttls(context=ssl._create_unverified_context())
code, _ = smtp.ehlo('sae-test.invalid')
if code != 250 or not smtp.has_extn('auth'):
    raise SystemExit('EHLO TLS ne publie pas AUTH')
smtp.quit()
PY
}
probe_imaps() {
  printf 'a CAPABILITY\r\na LOGOUT\r\n' | timeout 10 openssl s_client -quiet -connect 127.0.0.1:993 2>/dev/null | grep -q '^\* OK'
}
probe_pop3s() {
  printf 'QUIT\r\n' | timeout 10 openssl s_client -quiet -connect 127.0.0.1:995 2>/dev/null | grep -q '^+OK'
}
if command -v openssl >/dev/null 2>&1 && command -v timeout >/dev/null 2>&1; then
  check 'SMTP submission : STARTTLS et EHLO répondent (aucun message envoyé)' probe_smtp_submission
  check 'IMAPS : TLS et bannière Dovecot répondent (aucune authentification)' probe_imaps
  check 'POP3S : TLS et bannière Dovecot répondent (aucune authentification)' probe_pop3s
else
  warn 'Messagerie : openssl ou timeout absent, vérification TLS de bout en bout ignorée.'
fi
check_if_available postqueue 'SMTP : accès en lecture seule à la file d’attente' postqueue -p
check_if_available fail2ban-client 'Fail2ban : syntaxe des jails' fail2ban-client -t
if command -v fail2ban-client >/dev/null 2>&1; then
  check_if_available fail2ban-client 'Fail2ban : état de la jail SSH' fail2ban-client status sshd
fi
check_if_available chronyc 'Chrony : état de synchronisation' chronyc tracking
check_if_available rsync 'rsync : binaire et version disponibles' rsync --version
check_if_available ufw 'UFW : état et règles chargées (lecture seule)' ufw status verbose
if command -v systemd-analyze >/dev/null 2>&1; then
  systemd_units=()
  for unit in /etc/systemd/system/sae-init-db.service /etc/systemd/system/sae-quota.service; do
    [[ -f "$unit" ]] && systemd_units+=("$unit")
  done
  if (( ${#systemd_units[@]} > 0 )); then
    check 'Systemd : validation des unités SAE personnalisées' systemd-analyze verify "${systemd_units[@]}"
  else
    warn 'Systemd : unités SAE personnalisées absentes, validation ignorée.'
  fi
else
  warn 'Systemd : systemd-analyze absent.'
fi

printf '\n--- Vérifications PHP applicatives ---\n'
if command -v php >/dev/null 2>&1 && [[ -d "$BACK_DIR" ]]; then
  lint_failed=0
  php_count=0
  while IFS= read -r -d '' php_file; do
    php_count=$((php_count + 1))
    if ! php -l "$php_file" >/dev/null 2>&1; then
      fail "PHP lint : $php_file"
      lint_failed=1
    fi
  done < <(find "$BACK_DIR" -type f -name '*.php' -print0)
  if (( php_count > 0 && lint_failed == 0 )); then ok "PHP : syntaxe correcte pour les $php_count fichiers déployés."; fi
  check 'PHP : extensions PDO MySQL, cURL, JSON et OpenSSL disponibles' php -r 'foreach (["pdo_mysql", "curl", "json", "openssl"] as $e) { if (!extension_loaded($e)) { fwrite(STDERR, "extension absente: $e\n"); exit(1); } }'
  printf '%s\n' "Suite PHP pure (sécurité/validation, source : $TEST_BACK_DIR; aucune connexion BDD et aucune écriture) :"
  if [[ -f "$TEST_BACK_DIR/tests/TestCase.php" && -f "$TEST_BACK_DIR/tests/SecurityTest.php" ]]; then
    if php -r 'require $argv[1]."/config/config.php"; require $argv[1]."/tests/TestCase.php"; require $argv[1]."/tests/SecurityTest.php"; $t=new SecurityTest(); $t->run(); echo $t->summary(); foreach ($t->failures as $f) echo "  - $f\n"; exit($t->failed ? 1 : 0);' "$TEST_BACK_DIR"; then
      ok 'Tests unitaires PHP SecurityTest réussis.'
    else
      fail 'Tests unitaires PHP SecurityTest en échec.'
    fi
  else
    warn "Tests unitaires PHP absents du dépôt source ($TEST_BACK_DIR); suite SecurityTest ignorée."
  fi
else
  warn "PHP ou backend absent : tests applicatifs PHP ignorés ($BACK_DIR)."
fi

printf '\n--- Couverture volontairement non lancée ---\n'
printf '%s\n' 'Les tests d’intégration run.php et run-api.php créent des données de test en base (clients, commandes, factures) puis les nettoient.'
printf '%s\n' 'Ils ne sont pas lancés automatiquement afin de préserver les données réelles. Les cas de test manuels restent à exécuter séparément.'

printf '\nRésumé suite système : %d OK, %d attention(s), %d échec(s).\n' "$PASS" "$WARN" "$FAIL"
(( FAIL == 0 ))
