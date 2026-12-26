#!/usr/bin/env bash
# Relevé de l'espace de sauvegarde d'un client, tel que la page le recevra.
#
# Pourquoi cet outil : la page « Mes sauvegardes » interroge le helper root en
# envoyant le couple (client, service) de la session. Vérifier l'affichage dans un
# navigateur demande un compte, une session et un service réellement provisionné ;
# cet outil appelle le MÊME point d'entrée, avec la MÊME identité d'utilisateur
# (`www-data`, celle d'Apache), et montre la réponse brute.
#
# Il est en lecture seule : le type `backup-space` ne crée, ne modifie et ne
# supprime rien, et ne renvoie que des agrégats (dates, fichiers, octets).
#
# Usage :
#   bash projet/tests-manuels/relever-espace-sauvegarde.sh --verifier
#   sudo bash projet/tests-manuels/relever-espace-sauvegarde.sh 9097 7023
#
# La première commande ne fait rien d'autre que contrôler les préconditions.
set -Eeuo pipefail

HELPER=/usr/local/sbin/sae-provision-customer
POLICY=/etc/sae/customer-provisioning.json

die() { printf 'REFUSÉ : %s\n' "$1" >&2; exit 2; }

if [[ ${1:-} == --verifier ]]; then
    [[ -f $HELPER ]] || die "helper absent : $HELPER (installe-le avec --install-customer-provisioner-only)"
    [[ -x $HELPER ]] || die "helper non exécutable : $HELPER"
    [[ -f $POLICY ]] || die "politique absente : $POLICY"
    python3 - "$POLICY" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
print(f"politique : enabled={str(data.get('enabled')).lower()} "
      f"test_mode={str(data.get('test_mode')).lower()} "
      f"base={data.get('test_database_name')!r}")
print("rappel : la lecture fonctionne aussi sur une politique au repos ; "
      "seule l'écriture (provisioning) l'exige activée.")
PY
    printf 'Préconditions présentes. Relevé réel :\n  sudo bash %s <client_id> <service_id>\n' "${BASH_SOURCE[0]}"
    exit 0
fi

[[ $# -eq 2 ]] || die "deux identifiants attendus : client_id service_id (ex. 9097 7023)"
[[ $1 =~ ^[1-9][0-9]{0,9}$ ]] || die "identifiant client numérique attendu, reçu « $1 »"
[[ $2 =~ ^[1-9][0-9]{0,9}$ ]] || die "identifiant service numérique attendu, reçu « $2 »"
[[ ${EUID} -eq 0 ]] || die "lance ce relevé avec sudo (le helper appartient à root)"
[[ -x $HELPER ]] || die "helper absent ou non exécutable : $HELPER"

printf 'Relevé de l’espace de sauvegarde : client %s, service %s, compte attendu saec%ss%sb\n\n' \
    "$1" "$2" "$1" "$2"

# Même identité que l'application : c'est la règle sudoers qui autorise www-data,
# et c'est donc elle qu'il faut éprouver, pas root.
sudo -u www-data sudo -n "$HELPER" <<JSON
{"version":1,"kind":"backup-space","client_id":$1,"service_id":$2}
JSON
