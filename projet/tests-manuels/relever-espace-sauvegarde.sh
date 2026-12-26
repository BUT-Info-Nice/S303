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
    python3 - "$POLICY" <<'VERIF'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
print(f"politique : enabled={str(data.get('enabled')).lower()} "
      f"test_mode={str(data.get('test_mode')).lower()} "
      f"base={data.get('test_database_name')!r}")
print(f"backup_root   = {data.get('backup_root')!r} "
      f"(None → défaut /var/backups/sae/clients)")
print(f"retention     = {data.get('backup_retention_days')!r} (None → défaut 180 jours)")
print("rappel : la lecture fonctionne aussi sur une politique au repos ; "
      "seule l'écriture (provisioning) l'exige activée.")
VERIF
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
reponse=$(sudo -u www-data sudo -n "$HELPER" <<JSON
{"version":1,"kind":"backup-space","client_id":$1,"service_id":$2}
JSON
)
printf '%s\n' "$reponse"

# Un espace vide et une réponse fausse ne se lisent pas pareil : le 26/12/2026, un
# relevé `present: false` a fait douter du code alors que le dossier avait
# simplement été nettoyé deux minutes après le canari. Le relevé dit donc lequel
# des deux cas il observe, sans conclure à la place de l'opérateur.
python3 - "$reponse" "$1" "$2" <<'LECTURE'
import json, sys

raw, client, service = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    resource = json.loads(raw)["resource"]
except (ValueError, KeyError, TypeError):
    print("Réponse inexploitable : voir le message du helper ci-dessus.", file=sys.stderr)
    raise SystemExit(0)

if resource.get("present") is True:
    dates = ", ".join(str(entry.get("date")) for entry in resource.get("snapshots", [])) or "aucune"
    print(f"\nEspace présent — instantanés : {dates}")
    raise SystemExit(0)

print(
    "\nEspace absent. Trois causes possibles, dans l'ordre de probabilité :\n"
    "  1. aucune sauvegarde n'a encore tourné pour ce client (le cron passe à 03:30) ;\n"
    "  2. l'espace a été nettoyé après le canari (`nettoyer-canari.sh`, ou un `rm` manuel) ;\n"
    f"  3. le client n'a jamais été provisionné : le compte attendu est saec{client}s{service}b.\n"
    "Un canari recrée l'espace et sa copie `rsync` en une passe.",
    file=sys.stderr,
)
LECTURE
