#!/usr/bin/env bash
# Lance un canari réel de provisioning avec UNE commande, sans recopier les
# variables d'environnement à la main.
#
# Pourquoi : trois tentatives ont été perdues le 26/12/2026 non pas sur le code
# testé, mais sur l'habillage — politique restée activée, suite relancée sans
# `--live`, jeton de confirmation tronqué à la copie. Ces contrôles sont ici
# faits une fois, dans le bon ordre, et la politique est remise au repos à la
# sortie, même en cas d'échec.
#
# Usage :
#   sudo bash projet/tests-manuels/lancer-canari.sh 9096 7022 canari16-1430 --snapshot-confirme
#   bash projet/tests-manuels/lancer-canari.sh 9096 7022 canari16-1430 --verifier   # sans root
#
# Options :
#   --snapshot-confirme   accuse la présence d'un instantané de la VM jetable
#                         (sans lui, le canari refuse de démarrer : c'est voulu)
#   --garder-active       laisse la politique activée à la sortie (diagnostic)
#   --verifier            valide arguments et préconditions, n'exécute rien
set -Eeuo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
CONFIRM_TOKEN=I_CONFIRM_REAL_PROVISIONING_ON_DISPOSABLE_VBOX
POLICY_TOOL=$ROOT/projet/tests-manuels/politique-provisionnement.py
WEB_ROOT=/var/www/sae/tenants
BACKUP_ROOT=/var/backups/sae/clients
SECRET_ROOT=/etc/sae/tenant-secrets

die() { printf 'REFUSÉ : %s\n' "$1" >&2; exit 2; }

CLIENT_ID=${1:-}
SERVICE_ID=${2:-}
LABEL=${3:-}
shift 3 2>/dev/null || true

SNAPSHOT=0
KEEP_POLICY=0
VERIFY_ONLY=0
for argument in "$@"; do
    case "$argument" in
        --snapshot-confirme) SNAPSHOT=1 ;;
        --garder-active) KEEP_POLICY=1 ;;
        --verifier) VERIFY_ONLY=1 ;;
        *) die "option inconnue : $argument" ;;
    esac
done

[[ $CLIENT_ID =~ ^[1-9][0-9]{0,9}$ ]] || die "identifiant client numérique attendu (ex. 9096), reçu « $CLIENT_ID »"
[[ $SERVICE_ID =~ ^[1-9][0-9]{0,9}$ ]] || die "identifiant service numérique attendu (ex. 7022), reçu « $SERVICE_ID »"
[[ $LABEL =~ ^[a-z0-9]([a-z0-9-]{0,50}[a-z0-9])?$ ]] || die "label DNS invalide : « $LABEL » (minuscules, chiffres, tirets)"

ACCOUNT=saec${CLIENT_ID}s${SERVICE_ID}
BACKUP_ACCOUNT=${ACCOUNT}b
for path in "$WEB_ROOT/$ACCOUNT" "$BACKUP_ROOT/$ACCOUNT" \
            "/etc/apache2/sites-available/sae-$ACCOUNT.conf" "$SECRET_ROOT/$ACCOUNT.canary-label"; do
    if [[ -e $path ]]; then
        die "ressource déjà présente, choisis d'autres identifiants : $path"
    fi
done
if getent passwd "$ACCOUNT" >/dev/null 2>&1 || getent passwd "$BACKUP_ACCOUNT" >/dev/null 2>&1; then
    die "compte déjà existant ($ACCOUNT ou $BACKUP_ACCOUNT) : choisis d'autres identifiants"
fi

printf 'Canari : compte %s, sauvegarde %s, label %s\n' "$ACCOUNT" "$BACKUP_ACCOUNT" "$LABEL"

if (( VERIFY_ONLY )); then
    if (( SNAPSHOT )); then
        printf 'Vérification seule : instantané accusé, lancement possible.\n'
    else
        printf 'Vérification seule : il manquera --snapshot-confirme pour un lancement réel.\n'
    fi
    printf 'Commande réelle : sudo bash %s %s %s %s --snapshot-confirme\n' \
        "${BASH_SOURCE[0]}" "$CLIENT_ID" "$SERVICE_ID" "$LABEL"
    exit 0
fi

[[ ${EUID} -eq 0 ]] || die "lance ce script avec sudo (le helper et la politique appartiennent à root)"
(( SNAPSHOT )) || die "instantané non accusé : relance avec --snapshot-confirme (VM jetable uniquement)"

# Politique : activée pour la durée du canari, remise au repos à la sortie, même
# si le canari refuse au milieu. `--garder-active` conserve l'état pour un
# diagnostic, à la charge de l'opérateur.
deactivate() {
    local status=$?
    if (( KEEP_POLICY )); then
        printf '\nPolitique laissée ACTIVÉE (--garder-active) : remets-la au repos avec\n' >&2
        printf '  sudo python3 %s desactiver\n' "$POLICY_TOOL" >&2
    else
        python3 "$POLICY_TOOL" desactiver || printf 'ATTENTION : la politique n a pas pu être désactivée.\n' >&2
    fi
    return "$status"
}
trap deactivate EXIT

printf '\n== Politique : état canari ==\n'
python3 "$POLICY_TOOL" statut
SAE_POLICY_CONFIRM=I_CONFIRM_DISPOSABLE_LAB_HOST python3 "$POLICY_TOOL" activer

printf '\n== Canari réel ==\n'
export SAE_LAB_MODE=shared SAE_LAB_SHARED_ACK=YES
export SAE_RUN_REAL_PROVISIONING=YES SAE_SNAPSHOT_CONFIRMED=YES
export SAE_LIVE_CONFIRM=$CONFIRM_TOKEN
export SAE_LIVE_CLIENT_ID=$CLIENT_ID SAE_LIVE_SERVICE_ID=$SERVICE_ID SAE_LIVE_LABEL=$LABEL
status=0
python3 "$ROOT/projet/tests-manuels/test-provisioning-all.py" --live || status=$?

printf '\n== Nettoyage à faire (les ressources restent pour inspection) ==\n'
printf '  sudo bash %s/nettoyer-canari.sh %s %s --apply\n' \
    "$ROOT/projet/tests-manuels" "$ACCOUNT" "$LABEL"
exit "$status"
