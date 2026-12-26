#!/usr/bin/env bash
# Safe local validation for the lab host. Never enables provisioning or creates resources.
# Collecte TOUS les contrôles (aucun arrêt au premier échec) : une seule exécution suffit
# pour savoir ce qu'il reste à préparer. Sortie 0 si tout passe, 1 sinon.
set -Eeuo pipefail

HELPER=/usr/local/sbin/sae-provision-customer
CONFIG=/etc/sae/customer-provisioning.json
SUDOERS=/etc/sudoers.d/sae-provision-customer
# Identité du labo : 192.168.56.10 sur enp0s8 (montage VirtualBox documenté).
# SAE_LAB_IF / SAE_LAB_IP permettent un autre nom de carte ou une autre adresse
# (par exemple 100.64.0.4 sur Headscale) ; SAE_LAB_ALLOW_NAT_FREE=1 retire
# l'exigence de la route NAT 10.0.2.2 propre à VirtualBox.
HOSTONLY_IP=${SAE_LAB_IP:-192.168.56.10}
HOSTONLY_RE=${HOSTONLY_IP//./\\\\.}

FAILURES=()
pass() { printf 'PASS: %s\n' "$1"; }
fail() { printf 'FAIL: %s\n' "$1" >&2; FAILURES+=("$1"); }
info() { printf 'INFO: %s\n' "$1"; }

as_root() {
    if [[ ${EUID} -eq 0 ]]; then "$@"; else sudo -n "$@"; fi
}

# Exécute une commande en tant que www-data, en traversant la règle sudoers :
# c'est bien la règle du helper qui est testée, quel que soit l'appelant.
as_www_data() {
    if [[ ${EUID} -eq 0 ]]; then sudo -u www-data "$@"; else sudo -n -u www-data "$@"; fi
}

printf '== Faits (lecture seule) ==\n'
ip -4 -o addr show || true
ip route || true
printf 'adresse de labo testée : %s\n\n' "$HOSTONLY_IP"

printf '== Services ==\n'
for service in named apache2 postfix dovecot mariadb docker; do
    printf '%-9s actif=%-9s au démarrage=%s\n' "$service" \
        "$(systemctl is-active "$service" 2>/dev/null || true)" \
        "$(systemctl is-enabled "$service" 2>/dev/null || true)"
done
printf '\n== Écoutes TCP/UDP ==\n'
as_root ss -H -lntup 2>/dev/null || info "ss indisponible"
printf '\n== Politique du helper ==\n'
as_root cat "$CONFIG" 2>/dev/null || info "politique absente : $CONFIG"
printf '\n== Contrôles sûrs ==\n'

if as_root test -x "$HELPER"; then pass "helper présent et exécutable"; else fail "helper missing/not executable: $HELPER"; fi
if as_root test -r "$CONFIG"; then pass "politique présente"; else fail "helper policy missing: $CONFIG"; fi
if as_root test -r "$SUDOERS"; then pass "règle sudoers présente"; else fail "sudoers rule missing: $SUDOERS"; fi

if output=$(as_root python3 - "$CONFIG" 2>&1 <<'PY'
import json, os, stat, sys
p = sys.argv[1]
st = os.stat(p)
assert st.st_uid == 0, "policy is not root-owned"
assert stat.S_IMODE(st.st_mode) == 0o600, "policy mode is not 0600"
assert json.load(open(p, encoding="utf-8")).get("enabled") is False, "provisioning must remain disabled"
PY
); then
    pass "root-owned policy mode 0600, enabled=False"
else
    fail "policy: $(tail -n 1 <<<"$output")"
fi

if output=$(as_root python3 - "$HELPER" "$SUDOERS" 2>&1 <<'PY'
import os, stat, sys
for path, expected in ((sys.argv[1], 0o750), (sys.argv[2], 0o440)):
    st = os.stat(path)
    assert st.st_uid == 0, f"{path} is not root-owned"
    assert stat.S_IMODE(st.st_mode) == expected, f"{path} mode is not {expected:o}"
PY
); then
    pass "helper and sudoers ownership/modes"
else
    fail "modes helper/sudoers: $(tail -n 1 <<<"$output")"
fi

if as_root visudo -c >/dev/null 2>&1; then pass "visudo -c"; else fail "visudo validation failed"; fi

run_reject() {
    local label="$1" expected="$2" payload="$3" output status
    set +e
    output=$(printf '%s\n' "$payload" | as_www_data sudo -n "$HELPER" 2>&1)
    status=$?
    set -e
    if [[ "$status" -ne 1 || "$output" != *"$expected"* ]]; then
        fail "$label (exit=$status) $output"
        return
    fi
    pass "$label (exit 1, no provisioning)"
}

run_reject "unsupported kind rejected" \
  "Resource type is not supported by the local lab provider." \
  '{"version":1,"kind":"shell","client_id":2147483,"service_id":2147483,"quota_mb":0,"local_name":""}'
run_reject "valid hosting request blocked by disabled policy" \
  "System provisioning is disabled in the root-owned config." \
  '{"version":1,"kind":"hosting","client_id":2147483,"service_id":2147483,"quota_mb":0,"local_name":"test-non-cree"}'
run_reject "invalid client id rejected" \
  "Invalid client id." \
  '{"version":1,"kind":"hosting","client_id":0,"service_id":2147483,"quota_mb":0,"local_name":"test-non-cree"}'
run_reject "quota above limit rejected" \
  "Invalid quota." \
  '{"version":1,"kind":"hosting","client_id":2147483,"service_id":2147483,"quota_mb":1000001,"local_name":"test-non-cree"}'
run_reject "invalid DNS label rejected" \
  "Invalid DNS label." \
  '{"version":1,"kind":"hosting","client_id":2147483,"service_id":2147483,"quota_mb":0,"local_name":"bad..name"}'

set +e
arg_output=$(as_www_data sudo -n "$HELPER" --version </dev/null 2>&1)
arg_status=$?
set -e
if [[ "$arg_status" -eq 0 ]] || ! grep -qiE 'password|mot de passe' <<<"$arg_output"; then
    fail "sudoers accepted arbitrary arguments (exit=$arg_status) $arg_output"
else
    pass "sudoers rejects arbitrary wrapper arguments"
fi

# La carte host-only peut être renommée : on cherche l'interface qui porte
# réellement l'adresse du labo plutôt que de figer enp0s8.
HOSTONLY_IF=${SAE_LAB_IF:-$(ip -4 -o addr show \
    | awk -v ip="$HOSTONLY_IP" '$4 ~ ("^" ip "/") {print $2; exit}')}
if [[ -z $HOSTONLY_IF ]]; then
    fail "host-only IP $HOSTONLY_IP is not configured on any interface (ip -4 -o addr show; SAE_LAB_IP/SAE_LAB_IF)"
elif ip -4 -o addr show dev "$HOSTONLY_IF" | grep -q "inet $HOSTONLY_RE/"; then
    pass "adresse de labo $HOSTONLY_IP portée par $HOSTONLY_IF"
else
    fail "host-only IP $HOSTONLY_IP is not configured on $HOSTONLY_IF (ip -4 -o addr show)"
fi

if [[ ${SAE_LAB_ALLOW_NAT_FREE:-0} == "1" ]]; then
    if ip route | grep -q '^default '; then
        pass "adresse de labo et route par défaut (contrôle NAT levé)"
    else
        fail "no default route on this host"
    fi
elif ip route | grep -q 'default via 10\.0\.2\.2 dev enp0s3'; then
    pass "host-only address and NAT default route"
else
    fail "default NAT route is missing/changed (SAE_LAB_ALLOW_NAT_FREE=1 to waive)"
fi

service_state() {
    local service="$1" want_active="$2" want_enabled="$3" active enabled
    active=$(systemctl is-active "$service" 2>/dev/null || true)
    enabled=$(systemctl is-enabled "$service" 2>/dev/null || true)
    if [[ "$active" != "$want_active" ]]; then
        fail "$service is '$active' (attendu '$want_active')"
    elif [[ "$enabled" != "$want_enabled" ]]; then
        fail "$service est '$enabled' au démarrage (attendu '$want_enabled')"
    else
        pass "$service actif=$active, au démarrage=$enabled"
    fi
}

service_state named active disabled
service_state apache2 active disabled
service_state postfix inactive disabled
service_state dovecot inactive disabled

listeners=$(as_root ss -H -lntup 2>/dev/null || true)
if grep -q '127\.0\.0\.1:53' <<<"$listeners"; then
    pass "BIND écoute sur la boucle locale"
else
    fail "BIND loopback listener missing"
fi
if grep -q "$HOSTONLY_RE:53" <<<"$listeners"; then
    pass "BIND écoute sur $HOSTONLY_IP"
else
    fail "BIND host-only listener missing"
fi
if grep -q "$HOSTONLY_RE:80" <<<"$listeners"; then
    pass "Apache écoute sur $HOSTONLY_IP"
else
    fail "Apache host-only listener missing"
fi
if grep -Eq '(^|[[:space:]])(0\.0\.0\.0|\*|10\.0\.2\.15|\[::\]):(53|80)([[:space:]]|$)' <<<"$listeners"; then
    fail "DNS/HTTP listener found on wildcard or NAT address"
else
    pass "DNS/HTTP listeners confined to loopback and host-only"
fi

answer=$(dig +short +time=2 +tries=1 @"$HOSTONLY_IP" dataminer.sae.fr A 2>/dev/null | tail -n 1 || true)
if [[ "$answer" == "$HOSTONLY_IP" ]]; then
    pass "local DNS answer for dataminer.sae.fr"
else
    fail "unexpected DNS A answer for dataminer.sae.fr: '${answer}' (attendu $HOSTONLY_IP)"
fi
if body=$(curl --fail --silent --show-error --connect-timeout 3 --max-time 8 \
        --resolve "dataminer.sae.fr:80:$HOSTONLY_IP" http://dataminer.sae.fr/ 2>/dev/null); then
    if grep -Fq 'SAE lab HTTP OK' <<<"$body"; then
        pass "local HTTP test page"
    else
        fail "unexpected HTTP test page (marqueur 'SAE lab HTTP OK' absent)"
    fi
else
    fail "local HTTP request failed (http://dataminer.sae.fr/ via $HOSTONLY_IP:80)"
fi

printf '\n== Préconditions du canari réel (informatif) ==\n'
if as_root quotaon -p -u / 2>/dev/null | grep -qiE '\bis\s+on\b'; then
    pass "quotas utilisateurs actifs sur /"
else
    info "quotas utilisateurs non actifs sur / : le canari hébergement/boîte refusera de démarrer (apt install quota; quotaon -u /, ext4 mount /)"
fi
if as_www_data test -x /var/www/sae/tenants; then
    pass "racine des tenants traversable par www-data"
else
    info "/var/www/sae/tenants absent ou non traversable par www-data"
fi
for tool in mariadb psql postfix doveconf setquota sshd; do
    if command -v "$tool" >/dev/null 2>&1 || as_root test -x "/usr/sbin/$tool"; then
        info "outil présent : $tool"
    else
        info "outil manquant : $tool"
    fi
done
if as_root test -r /etc/ssh/sshd_config; then
    info "sshd_config lisible : /etc/ssh/sshd_config"
else
    info "sshd_config absent : le canari hosting refusera la configuration SFTP"
fi
as_root python3 - "$CONFIG" 2>/dev/null <<'PY' || true
import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    raise SystemExit(0)
if data.get("test_mode") is True and data.get("test_database_name") == "sae_prov_test":
    print("INFO: politique prête pour le canari (test_mode=true, base sae_prov_test)")
else:
    print("INFO: politique pas encore en mode test (test_mode/test_database_name) : à faire juste avant le canari")
PY

printf '\n'
if (( ${#FAILURES[@]} )); then
    printf '%d contrôle(s) en échec :\n' "${#FAILURES[@]}" >&2
    printf '  - %s\n' "${FAILURES[@]}" >&2
    printf '\nAucune ressource n’a été créée. Corrige les points ci-dessus puis relance ce script.\n' >&2
    exit 1
fi
printf 'ALL SAFE LAB CHECKS PASSED. No resource provisioning was attempted.\n'
