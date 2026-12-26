#!/usr/bin/env bash
# Safe local validation for the lab host. Never enables provisioning or creates resources.
# Collecte TOUS les contrôles (aucun arrêt au premier échec) : une seule exécution suffit
# pour savoir ce qu'il reste à préparer. Sortie 0 si tout passe, 1 sinon.
set -Eeuo pipefail

# Chemins surchargeables : les tests rejouent le vrai chemin sur des fichiers
# temporaires et un `sudo` simulé, sans toucher l'hôte. Sur l'hôte, les valeurs
# par défaut s'appliquent.
HELPER=${SAE_LAB_HELPER:-/usr/local/sbin/sae-provision-customer}
CONFIG=${SAE_LAB_CONFIG:-/etc/sae/customer-provisioning.json}
SUDOERS=${SAE_LAB_SUDOERS:-/etc/sudoers.d/sae-provision-customer}
# Identité du labo : 192.168.56.10 sur enp0s8 (montage VirtualBox documenté).
# SAE_LAB_IF / SAE_LAB_IP permettent un autre nom de carte ou une autre adresse
# (par exemple 100.64.0.4 sur Headscale) ; SAE_LAB_ALLOW_NAT_FREE=1 retire
# l'exigence de la route NAT 10.0.2.2 propre à VirtualBox.
HOSTONLY_IP=${SAE_LAB_IP:-192.168.56.10}
# Hôte virtuel dédié à la page d'épreuve. Il doit être servi par un vhost `*:80`
# avec ce ServerName : un vhost lié à l'adresse (ex. <VirtualHost 192.168.56.10:80>)
# intercepterait toutes les requêtes de cette IP et masquerait les vhosts clients
# créés par le provisioning.
LAB_MARKER_HOST=${SAE_LAB_MARKER_HOST:-labo.dataminer.sae.fr}
# Profil du labo. `disposable` (défaut) : hôte jetable, services démarrés à la
# main et non activés au boot, écoutes strictement confinées à la boucle locale
# et à l'adresse de labo. `shared` : hôte qui rend aussi d'autres services
# (site, mail, Docker). Les invariants d'environnement préexistants y sont
# seulement RAPPORTÉS (INFO) ; les gardes de provisioning, l'adresse de labo,
# le DNS et la page d'épreuve restent bloquants. Opt-in explicite obligatoire.
LAB_MODE=${SAE_LAB_MODE:-disposable}
case "$LAB_MODE" in
    disposable) ;;
    shared)
        [[ ${SAE_LAB_SHARED_ACK:-NO} == "YES" ]] \
            || { printf 'SAE_LAB_MODE=shared exige SAE_LAB_SHARED_ACK=YES (hôte partagé assumé).\n' >&2; exit 2; }
        ;;
    *) printf 'SAE_LAB_MODE invalide : %s (disposable|shared).\n' "$LAB_MODE" >&2; exit 2 ;;
esac

# Un invariant d'environnement préexistant : bloquant sur hôte jetable, informatif
# sur hôte partagé. Les gardes de provisioning n'utilisent jamais cette fonction.
env_check() {
    if [[ $LAB_MODE == disposable ]]; then
        fail "$1"
    else
        info "$1 (hôte partagé : préexistant, non modifié par le canari)"
    fi
}
HOSTONLY_RE=${HOSTONLY_IP//./\\\\.}

FAILURES=()
SUMMARY_PRINTED=0
pass() { printf 'PASS: %s\n' "$1"; }
fail() { printf 'FAIL: %s\n' "$1" >&2; FAILURES+=("$1"); }
info() { printf 'INFO: %s\n' "$1"; }

# Le script annonce « aucun arrêt au premier échec » : un contrôle qui sortirait
# malgré tout (`set -e`) ne doit pas produire un rapport tronqué. Le bilan est
# donc imprimé par ce trap, y compris quand le script meurt au milieu ; on y voit
# alors explicitement l'interruption et son code.
finish() {
    local status=$?
    # Copie temporaire de la politique root (voir le contrôle de politique).
    if [[ -n ${POLICY_COPY:-} ]]; then rm -f "$POLICY_COPY"; fi
    if (( SUMMARY_PRINTED )); then
        exit "$status"
    fi
    SUMMARY_PRINTED=1
    printf '\n'
    if (( ${#FAILURES[@]} )); then
        printf '%d contrôle(s) en échec :\n' "${#FAILURES[@]}" >&2
        printf '  - %s\n' "${FAILURES[@]}" >&2
        if (( status != 0 )); then
            printf '\n[interrompu] un contrôle a échoué de façon inattendue (code %d) : rapport partiel.\n' \
                "$status" >&2
        fi
        printf '\nAucune ressource n’a été créée. Corrige les points ci-dessus puis relance ce script.\n' >&2
        if [[ $LAB_MODE == disposable ]]; then
            # Sur un hôte qui rend déjà d'autres services (site, mail, Docker, XRDP),
            # les contrôles de profil échouent par construction : ce n'est pas une
            # régression, c'est le mauvais profil. Le dire évite de « corriger » un
            # hôte partagé en désactivant des services qui doivent tourner.
            printf 'Indice : si cet hôte rend aussi d’autres services (site, mail, Docker, XRDP),\n' >&2
            printf 'relance avec le profil partagé : SAE_LAB_MODE=shared SAE_LAB_SHARED_ACK=YES\n' >&2
            printf 'les contrôles de services et d’écoutes y deviennent informatifs, tous les garde-fous restent.\n' >&2
        fi
        exit 1
    fi
    if (( status != 0 )); then
        printf '[interrompu] sortie inattendue (code %d) sans contrôle en échec : rapport partiel.\n' \
            "$status" >&2
        exit "$status"
    fi
    printf 'ALL SAFE LAB CHECKS PASSED. No resource provisioning was attempted.\n'
    exit 0
}
trap finish EXIT

as_root() {
    if [[ ${EUID} -eq 0 ]]; then "$@"; else sudo -n "$@"; fi
}

# Exécute une commande en tant que www-data, en traversant la règle sudoers :
# c'est bien la règle du helper qui est testée, quel que soit l'appelant.
as_www_data() {
    if [[ ${EUID} -eq 0 ]]; then sudo -u www-data "$@"; else sudo -n -u www-data "$@"; fi
}

# Analyse des écoutes : fonction pure, sans aucune commande privilégiée.
listens_on_lab_address() {
    local port="$1"
    grep -qF "$HOSTONLY_IP:$port" <<<"$listeners" && return 0
    grep -Eq "(^|[[:space:]])(0\.0\.0\.0|\*|\[::\]):$port([[:space:]]|\$)" <<<"$listeners"
}

# Analyse pure d'une table d'écoutes : aucune commande privilégiée, aucun accès à
# l'hôte. Partagée par le contrôle complet et par le mode `listeners-only`, pour
# que les tests du script n'exigent ni root ni une machine dans un état donné.
check_listeners() {
    if grep -q '127\.0\.0\.1:53' <<<"$listeners"; then
        pass "BIND écoute sur la boucle locale"
    else
        fail "BIND loopback listener missing"
    fi
    if listens_on_lab_address 53; then
        pass "DNS joignable sur $HOSTONLY_IP:53"
    else
        fail "DNS not reachable on $HOSTONLY_IP:53"
    fi
    if listens_on_lab_address 80; then
        pass "HTTP joignable sur $HOSTONLY_IP:80"
    else
        fail "HTTP not reachable on $HOSTONLY_IP:80"
    fi

    offenders=$(grep -Eo '([0-9.]+|\*|\[::\]):(53|80)([[:space:]]|$)' <<<"$listeners" \
        | grep -Eo '([0-9.]+|\*|\[::\]):(53|80)' \
        | grep -vE '^(127\.0\.0\.1|'"${HOSTONLY_IP//./\\.}"'):(53|80)$' | sort -u || true)
    if [[ -n $offenders ]]; then
        if [[ $LAB_MODE == shared ]]; then
            info "écoutes DNS/HTTP hors boucle locale et adresse de labo, préexistantes et laissées en l'état : $(tr '\n' ' ' <<<"$offenders")"
        else
            fail "DNS/HTTP listener outside loopback/lab address: $(tr '\n' ' ' <<<"$offenders")"
        fi
    else
        pass "DNS/HTTP listeners confined to loopback and lab address"
    fi
}

# Politique : les métadonnées (propriétaire, mode) sont lues sous root, mais le
# JSON est analysé **localement**, sans `sudo`. La raison est un vrai piège : le
# drapeau `SAE_LAB_ALLOW_ENABLED_POLICY` vivait dans l'environnement et un
# `python3` lancé par `as_root` (donc par `sudo -n`) ne le voyait plus, puisque
# sudo efface l'environnement. Le 26/12/2026, `--live` acceptait bien l'état
# canari pour la section fail-closed (« politique activée en mode test : charge …
# non exécutée ») puis ce contrôle refusait « provisioning must remain disabled »
# sur la même politique. Le drapeau est désormais lu par le shell et transmis en
# argument, et l'analyse ne dépend plus d'un environnement privilégié.
policy_allow_enabled=${SAE_LAB_ALLOW_ENABLED_POLICY:-0}

# $1 = fichier JSON lisible, $2 = allow (0/1), $3/$4 = propriétaire et mode
# **observés** sur le vrai fichier (par `stat` sous root), au format « uid mode ».
# Ils sont lus sur la politique et non sur la copie analysée : la copie
# appartient à l'appelant, et lire ses droits ne dit rien de ceux du fichier root
# (erreur commise le 26/12/2026 : « policy is not root-owned » sur une politique
# parfaitement conforme). « - » désactive le contrôle (mode d'essai hors hôte).
policy_semantics_check() {
    python3 - "$1" "$2" "${3:--}" "${4:--}" <<'PY'
import json, sys
path, allow = sys.argv[1], sys.argv[2] == "1"
observed_uid, observed_mode = sys.argv[3], sys.argv[4]
if observed_uid != "-":
    assert observed_uid == "0", "policy is not root-owned"
    assert observed_mode == "600", "policy mode is not 0600"
try:
    data = json.load(open(path, encoding="utf-8"))
except (OSError, ValueError) as error:
    raise SystemExit(f"politique illisible comme JSON ({error})")
canary_ready = data.get("test_mode") is True and data.get("test_database_name") == "sae_prov_test"
if allow:
    assert data.get("enabled") is True, "policy must be enabled for the canary"
    assert canary_ready, "an enabled policy must be in test mode with database sae_prov_test"
else:
    assert data.get("enabled") is False, (
        "provisioning must remain disabled — la politique est activée : "
        "c'est l'état d'un canari. Lance `test-provisioning-all.py --live` "
        "(qui accepte ce état pour la seule étape sûre), ou remets la politique "
        "au repos avec `politique-provisionnement.py desactiver`"
    )
PY
}

# Contrôle de politique sur l'hôte : contenu copié par root, métadonnées lues
# par `stat` sous root, analyse locale. Extraite en fonction pour que le mode
# `SAE_LAB_POLICY_ONLY=1 SAE_LAB_POLICY_REAL=1` la rejoue avec un `sudo` simulé :
# c'est le seul moyen d'éprouver ce chemin sans brûler un run sur la VM.
policy_host_check() {
    local copy meta output
    POLICY_COPY=$(mktemp)
    copy=$POLICY_COPY
    meta=""
    if as_root cat "$CONFIG" >"$copy" 2>/dev/null; then
        meta=$(as_root stat -c '%u %a' "$CONFIG" 2>/dev/null || true)
    fi
    if [[ -z $meta ]]; then
        rm -f "$copy"
        fail "helper policy unreadable: $CONFIG"
        return 1
    fi
    if output=$(policy_semantics_check "$copy" "$policy_allow_enabled" \
            "${meta% *}" "${meta#* }" 2>&1); then
        if [[ $policy_allow_enabled == "1" ]]; then
            pass "root-owned policy mode 0600, enabled=True en mode test (sae_prov_test)"
        else
            pass "root-owned policy mode 0600, enabled=False"
        fi
        rm -f "$copy"
        return 0
    fi
    rm -f "$copy"
    fail "policy: $(tail -n 1 <<<"$output")"
    return 1
}

# Mode `SAE_LAB_POLICY_ONLY=1` : rejoue la sémantique de la politique sur un
# fichier fourni (`SAE_LAB_POLICY_FILE`). Les métadonnées observées peuvent être
# simulées (`SAE_LAB_POLICY_META="0 600"`) pour éprouver aussi la logique
# propriétaire/mode sans root : c'est ce mode que les tests utilisent.
if [[ ${SAE_LAB_POLICY_ONLY:-0} == "1" ]]; then
    if [[ ${SAE_LAB_POLICY_REAL:-0} == "1" ]]; then
        # Rejoue le contrôle complet (copie + métadonnées sous `sudo` simulé) :
        # c'est le chemin de l'hôte, y compris le piège « la copie n'est pas à
        # root ». Il lit `SAE_LAB_CONFIG`, surchargeable par les tests.
        policy_host_check || true
        exit 0
    fi
    if [[ -z ${SAE_LAB_POLICY_FILE:-} ]]; then
        printf 'SAE_LAB_POLICY_ONLY=1 exige SAE_LAB_POLICY_FILE (ou SAE_LAB_POLICY_REAL=1 avec SAE_LAB_CONFIG).\n' >&2
        SUMMARY_PRINTED=1
        exit 2
    fi
    policy_meta_simulated=${SAE_LAB_POLICY_META:--}
    if output=$(policy_semantics_check "$SAE_LAB_POLICY_FILE" "$policy_allow_enabled" \
            "${policy_meta_simulated% *}" "${policy_meta_simulated#* }" 2>&1); then
        pass "sémantique de politique acceptée (allow_enabled=$policy_allow_enabled)"
    else
        fail "policy: $(tail -n 1 <<<"$output")"
    fi
    exit 0
fi

# Analyse de la route NAT de VirtualBox, à partir d'une table `ip route` fournie.
# Le contrôle historique cherchait la chaîne exacte « default via 10.0.2.2 dev
# enp0s3 » : il est tombé le 26/12/2026 quand la ligne a pris des attributs
# supplémentaires, et il ne disait pas *ce qui* avait pris la route par défaut
# (un nœud de sortie Tailscale sur sae-server, par exemple, coupe la NAT).
# On accepte donc toute ligne `default` passant par la passerelle NAT, en
# signalant les autres lignes par défaut pour que l'échec soit explicite.
NAT_GATEWAY=${SAE_LAB_NAT_GATEWAY:-10.0.2.2}
nat_route_check() {
    # $1 = table de routage. Sortie : 0 si une ligne `default` passe par la
    # passerelle NAT, 1 sinon. Les autres lignes `default` sont accumulées dans
    # NAT_OTHER_DEFAULTS pour que l'échec dise ce qui a pris la route.
    local routes="$1" line
    local -a tokens
    NAT_OTHER_DEFAULTS=""
    local found=1 index line_is_nat
    while IFS= read -r line; do
        [[ $line == default* ]] || continue
        read -r -a tokens <<<"$line"
        line_is_nat=1
        for ((index = 0; index + 1 < ${#tokens[@]}; index++)); do
            if [[ ${tokens[index]} == via && ${tokens[index+1]} == "$NAT_GATEWAY" ]]; then
                line_is_nat=0
            fi
        done
        if (( line_is_nat == 0 )); then
            found=0
        else
            NAT_OTHER_DEFAULTS+="${line}"$'\n'
        fi
    done <<<"$routes"
    return "$found"
}

nat_route_failure() {
    # Message unique pour les deux modes : passerelle attendue et routes par
    # défaut réellement observées (c'est ce qui manquait le 26/12/2026).
    local other
    other=$(printf '%s' "$NAT_OTHER_DEFAULTS" | tr '\n' ' ')
    other=${other% }
    printf 'pas de route par défaut via %s (autres routes par défaut : %s ; SAE_LAB_ALLOW_NAT_FREE=1 pour lever)' \
        "$NAT_GATEWAY" "${other:-aucune}"
}

# Mode `SAE_LAB_ROUTE_ONLY=1` : rejoue seulement l'analyse de route sur une table
# fournie par `SAE_LAB_ROUTE_FILE` (même esprit que SAE_LAB_LISTENERS_ONLY).
if [[ ${SAE_LAB_ROUTE_ONLY:-0} == "1" ]]; then
    if [[ -z ${SAE_LAB_ROUTE_FILE:-} ]]; then
        printf 'SAE_LAB_ROUTE_ONLY=1 exige SAE_LAB_ROUTE_FILE (table ip route capturée).\n' >&2
        SUMMARY_PRINTED=1
        exit 2
    fi
    if nat_route_check "$(cat "$SAE_LAB_ROUTE_FILE")"; then
        pass "route par défaut via la passerelle NAT $NAT_GATEWAY"
    else
        fail "$(nat_route_failure)"
    fi
    exit 0
fi

# Mode `SAE_LAB_LISTENERS_ONLY=1` : rejoue uniquement l'analyse d'écoutes sur la
# table fournie par `SAE_LAB_SS_FILE`. Aucune commande privilégiée n'est lancée et
# aucun état de l'hôte n'est lu : c'est ce mode que les tests utilisent, y compris
# sur une machine où `sudo` demande un mot de passe.
if [[ ${SAE_LAB_LISTENERS_ONLY:-0} == "1" ]]; then
    if [[ -z ${SAE_LAB_SS_FILE:-} ]]; then
        printf 'SAE_LAB_LISTENERS_ONLY=1 exige SAE_LAB_SS_FILE (table ss capturée).\n' >&2
        SUMMARY_PRINTED=1  # erreur d'usage : pas de bilan de contrôles à imprimer
        exit 2
    fi
    listeners=$(cat "$SAE_LAB_SS_FILE")
    check_listeners
    exit 0
fi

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

policy_host_check || true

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

# Le canari exige que le module installé soit exactement celui du dépôt : mieux vaut
# le dire ici que de faire échouer le canari après la préparation de l'hôte.
REPO_MODULE=$(cd "$(dirname "$0")/../.." && pwd)/sae_provision/customer_resources.py
INSTALLED_MODULE=/usr/local/lib/sae-python/sae_provision/customer_resources.py
if as_root test -f "$INSTALLED_MODULE"; then
    if [[ "$(sha256sum "$REPO_MODULE" | cut -d' ' -f1)" == "$(as_root sha256sum "$INSTALLED_MODULE" | cut -d' ' -f1)" ]]; then
        pass "helper installé aligné sur le dépôt (sha256 identique)"
    else
        fail "helper installé obsolète : sudo python3 -m sae_provision.setup_server.cli --install-customer-provisioner-only"
    fi
else
    fail "helper runtime absent : $INSTALLED_MODULE (installer d'abord le helper)"
fi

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
# Suspension : un état inconnu est refusé avant tout effet (le payload est validé
# avant la politique, donc ce refus vaut aussi politique activée).
run_reject "suspension with an unknown state rejected" \
  "Invalid service state." \
  '{"version":1,"kind":"suspension","client_id":2147483,"service_id":2147483,"state":"pirate"}'
run_reject "suspended state outside the suspension resource rejected" \
  "Only the suspension resource may carry a suspended state." \
  '{"version":1,"kind":"hosting","client_id":2147483,"service_id":2147483,"quota_mb":50,"local_name":"canari-labo.dataminer.sae.fr","state":"suspendu"}'
if [[ ${SAE_LAB_ALLOW_ENABLED_POLICY:-0} == "1" ]]; then
    # Politique activée pour le canari : cette charge valide PROVISIONNERAIT, on ne
    # l'envoie pas. Les quatre charges invalides restent refusées avant toute
    # action système.
    info "politique activée en mode test : charge « politique désactivée » non exécutée (elle provisionnerait)"
else
    run_reject "valid hosting request blocked by disabled policy" \
      "System provisioning is disabled in the root-owned config." \
      '{"version":1,"kind":"hosting","client_id":2147483,"service_id":2147483,"quota_mb":0,"local_name":"test-non-cree"}'
fi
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
if [[ "$arg_status" -eq 0 ]]; then
    fail "sudoers accepted arbitrary arguments (exit=$arg_status) $arg_output"
elif grep -qE '^sudo:' <<<"$arg_output"; then
    # `sudo` a refusé de s'exécuter (mot de passe requis) : ce n'est pas le
    # helper qui a rejeté l'argument. Compter cela comme un PASS serait faux
    # (le message localisé de sudo contient lui-même « mot de passe »).
    info "refus d'arguments arbitraires non éprouvé (sudo demande un mot de passe ; relancer avec sudo)"
elif ! grep -qiE 'password|mot de passe' <<<"$arg_output"; then
    fail "le helper n'a pas rejeté un argument arbitraire : $arg_output"
else
    pass "sudoers rejects arbitrary wrapper arguments"
fi

# La carte host-only peut être renommée : on cherche l'interface qui porte
# réellement l'adresse du labo plutôt que de figer enp0s8.
HOSTONLY_IF=${SAE_LAB_IF:-$(ip -4 -o addr show \
    | awk -v ip="$HOSTONLY_IP" '$4 ~ ("^" ip "/") {print $2; exit}')}
if [[ -z $HOSTONLY_IF ]]; then
    fail "host-only IP $HOSTONLY_IP is not configured on any interface (ip -4 -o addr show; SAE_LAB_IP/SAE_LAB_IF)"
elif ip -4 -o addr show dev "$HOSTONLY_IF" | grep -qF "inet $HOSTONLY_IP/"; then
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
elif nat_route_check "$(ip route)"; then
    pass "host-only address and route par défaut via la passerelle NAT $NAT_GATEWAY"
else
    fail "$(nat_route_failure)"
fi

service_state() {
    local service="$1" want_active="$2" want_enabled="$3" active enabled
    active=$(systemctl is-active "$service" 2>/dev/null || true)
    enabled=$(systemctl is-enabled "$service" 2>/dev/null || true)
    if [[ "$active" != "$want_active" ]]; then
        env_check "$service is '$active' (attendu '$want_active')"
    elif [[ "$enabled" != "$want_enabled" ]]; then
        env_check "$service est '$enabled' au démarrage (attendu '$want_enabled')"
    else
        pass "$service actif=$active, au démarrage=$enabled"
    fi
}

service_state named active disabled
service_state apache2 active disabled
service_state postfix inactive disabled
service_state dovecot inactive disabled


if [[ -n ${SAE_LAB_SS_FILE:-} ]]; then
    listeners=$(cat "$SAE_LAB_SS_FILE")
else
    listeners=$(as_root ss -H -lntup 2>/dev/null || true)
fi
check_listeners
answer=$(dig +short +time=2 +tries=1 @"$HOSTONLY_IP" dataminer.sae.fr A 2>/dev/null | tail -n 1 || true)
if [[ "$answer" == "$HOSTONLY_IP" ]]; then
    pass "local DNS answer for dataminer.sae.fr"
else
    fail "unexpected DNS A answer for dataminer.sae.fr: '${answer}' (attendu $HOSTONLY_IP)"
fi
if body=$(curl --fail --silent --show-error --connect-timeout 3 --max-time 8 \
        --resolve "$LAB_MARKER_HOST:80:$HOSTONLY_IP" "http://$LAB_MARKER_HOST/" 2>/dev/null); then
    if grep -Fq 'SAE lab HTTP OK' <<<"$body"; then
        pass "local HTTP test page"
    else
        fail "unexpected HTTP test page (marqueur 'SAE lab HTTP OK' absent)"
    fi
else
    fail "local HTTP request failed (http://$LAB_MARKER_HOST/ via $HOSTONLY_IP:80; vhost *:80 attendu, pas un vhost lié à l'adresse)"
fi

printf '\n== Préconditions du canari réel (informatif) ==\n'
# `quotaon -p` écrit selon les versions sur stdout ou stderr et peut sortir avec un
# statut non nul alors que les quotas sont actifs : le texte fait foi (et `pipefail`
# ne doit pas transformer ce statut en « quotas inactifs »).
quota_output=$(as_root quotaon -p -u / 2>&1 || true)
if grep -qiE '\bis[[:space:]]+on\b' <<<"$quota_output"; then
    pass "quotas utilisateurs actifs sur /"
else
    info "quotas utilisateurs non actifs sur / : le canari hébergement/boîte refusera de démarrer (apt install quota; quotaon -u /, ext4 mount /)"
fi
if as_www_data test -x /var/www/sae/tenants; then
    pass "racine des tenants traversable par www-data"
else
    info "/var/www/sae/tenants absent ou non traversable par www-data"
fi
# Binaires réellement exigés par le helper pour chaque type de ressource.
# `quota` est exigé depuis le 26/12/2026 : le helper relit chaque quota posé avec
# `quota -u` et refuse de livrer un espace dont il ne peut pas prouver la limite.
for tool in mariadb psql postfix doveconf setquota quota sshd setfacl chpasswd useradd \
            a2ensite apache2ctl named-checkzone rndc; do
    if command -v "$tool" >/dev/null 2>&1 || as_root test -x "/usr/sbin/$tool" \
        || as_root test -x "/usr/bin/$tool"; then
        info "outil présent : $tool"
    else
        info "outil MANQUANT : $tool (bloquant pour le canari ; paquet correspondant à installer)"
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
