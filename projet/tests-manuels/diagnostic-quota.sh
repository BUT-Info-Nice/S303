#!/usr/bin/env bash
# Pourquoi `setquota` n'applique-t-il aucun quota sur cet hôte ?
#
# Constat du 26/12/2026 sur `sae-server` : pour le compte de sauvegarde
# `saec9096s7022b` (uid 996), `setquota -u … 51200 51200 0 0 /` rend 0 — y compris
# après purge de l'enregistrement — puis `quota -u` répond « no limited resources
# used ». Le helper refuse alors de livrer l'espace de sauvegarde sans limite, ce
# qui est le bon comportement, mais on ne sait pas *pourquoi* l'écriture est
# perdue.
#
# Ce script ne corrige rien : il mesure. Il commence par les faits (montage,
# options de quota, fichier de quota, binaires) puis, avec `--executer`, il
# rejoue l'opération sur DEUX comptes jetables — un compte système (uid < 1000,
# comme `<compte>b`) et un compte normal (uid ≥ 1000) — pour distinguer « le
# sous-système de quota ne prend aucune écriture » de « l'écriture échoue
# seulement pour les comptes système ».
#
# Usage :
#   sudo bash projet/tests-manuels/diagnostic-quota.sh                 # faits seuls
#   sudo bash projet/tests-manuels/diagnostic-quota.sh --executer      # + expérience
#   sudo bash projet/tests-manuels/diagnostic-quota.sh --executer --garder-comptes
set -uo pipefail

EXECUTER=0
GARDER=0
for argument in "$@"; do
    case "$argument" in
        --executer) EXECUTER=1 ;;
        --garder-comptes) GARDER=1 ;;
        --aide|-h|--help)
            # Seul l'en-tête de commentaire du script, jamais du code.
            awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' \
                "${BASH_SOURCE[0]}"
            exit 0
            ;;
        *) printf 'Option inconnue : %s (--aide)\n' "$argument" >&2; exit 2 ;;
    esac
done

if [[ ${EUID} -ne 0 ]]; then
    printf 'REFUSÉ : ce diagnostic lit des fichiers root et crée éventuellement deux comptes jetables ; relance avec sudo.\n' >&2
    exit 2
fi

section() { printf '\n== %s ==\n' "$1"; }
note() { printf '  %s\n' "$1"; }

CREATED=()
cleanup() {
    (( ${#CREATED[@]} )) || return 0
    if (( GARDER )); then
        printf '\nComptes laissés en place (--garder-comptes) : %s\n' "${CREATED[*]}"
        printf 'Suppression : sudo userdel <compte> ; sudo setquota -u <uid> 0 0 0 0 /\n'
        return 0
    fi
    printf '\n== Nettoyage des comptes jetables ==\n'
    local account uid
    for account in "${CREATED[@]}"; do
        uid=$(getent passwd "$account" | cut -d: -f3)
        [[ -n $uid ]] && setquota -u "$uid" 0 0 0 0 / 2>/dev/null
        userdel "$account" 2>/dev/null && printf 'SUPPRIME %s\n' "$account"
    done
}
trap cleanup EXIT

section "Système de fichiers de / et de l'espace de sauvegarde"
findmnt -no SOURCE,FSTYPE,OPTIONS -T / || note "findmnt indisponible"
findmnt -no SOURCE,FSTYPE,OPTIONS -T /var/backups/sae/clients 2>/dev/null \
    || note "/var/backups/sae/clients n'existe pas"
getent passwd | awk -F: '$1 ~ /^saec/ {print "  compte client : " $1 " uid=" $3 " home=" $6 " shell=" $7}'

section "État des quotas"
quotaon -p -u / 2>&1 || note "quotaon -p a échoué (code $?)"
for file in /aquota.user /quota.user; do
    if [[ -e $file ]]; then
        ls -l "$file"
    else
        note "$file absent"
    fi
done
printf 'enregistrements de quota pour les comptes client :\n'
repquota -u / 2>&1 | awk 'NR <= 3 || /^saec/' || note "repquota indisponible"

section "Binaires et versions"
for binary in setquota quota repquota quotaon; do
    path=$(command -v "$binary" 2>/dev/null || true)
    if [[ -n $path ]]; then
        printf '  %s -> %s (%s)\n' "$binary" "$path" "$(dpkg -S "$path" 2>/dev/null | cut -d: -f1 || echo paquet inconnu)"
    else
        printf '  %s ABSENT\n' "$binary"
    fi
done
printf '  version quota : %s\n' "$(quota --version 2>&1 | head -n 1)"

section "Quotas actuels des comptes client (lecture seule)"
found=0
FIRST_ACCOUNT=""
while IFS=: read -r account _ uid _ _ _ _; do
    case "$account" in saec*) ;; *) continue ;; esac
    found=1
    [[ -n $FIRST_ACCOUNT ]] || FIRST_ACCOUNT=$account
    printf '  %s (uid %s) : %s\n' "$account" "$uid" \
        "$(quota -u "$account" 2>&1 | tr '\n' ' ' | sed 's/  */ /g')"
done < <(getent passwd)
(( found )) || note "aucun compte saec… présent"

section "Appel système direct (quotactl, errno du noyau)"
if [[ -n $FIRST_ACCOUNT ]]; then
    # `setquota` n'est qu'un emballage de quotactl() : cet appel dit si l'écriture
    # échoue (et pourquoi) ou si elle réussit sans être relue.
    python3 "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/sonde-quotactl.py" \
        --compte "$FIRST_ACCOUNT" --blocs 51200 || true
else
    note "aucun compte client : la sonde quotactl se lance avec --compte <nom>"
fi

if (( ! EXECUTER )); then
    section "Expérience non exécutée"
    note "Relance avec --executer pour créer deux comptes jetables et comparer"
    note "un compte système (uid < 1000, comme <compte>b) et un compte normal."
    exit 0
fi

probe() {
    # $1 = compte, $2 = libellé
    local account="$1" label="$2" uid rc detail
    uid=$(getent passwd "$account" | cut -d: -f3)
    printf '\n  -- %s : %s (uid %s)\n' "$label" "$account" "$uid"
    setquota -u "$account" 51200 51200 0 0 /
    rc=$?
    printf '     setquota par nom  : rc=%s\n' "$rc"
    detail=$(quota -u "$account" 2>&1 | tr '\n' ' ' | sed 's/  */ /g')
    printf '     quota -u          : %s\n' "$detail"
    printf '     repquota (uid)    : %s\n' \
        "$(repquota -u / 2>/dev/null | awk -v u="$uid" '$1 == u || $1 == u"--" || $1 == u"+-" {print; exit}' | sed 's/  */ /g')"
    if [[ $detail == *"$uid"* && $detail != *"no limited resources used"* ]]; then
        printf '     VERDICT           : quota appliqué\n'
    else
        printf '     VERDICT           : quota ABSENT après setquota\n'
        setquota -u "$uid" 51200 51200 0 0 /
        printf '     setquota par uid  : rc=%s → %s\n' "$?" \
            "$(quota -u "$uid" 2>&1 | tr '\n' ' ' | sed 's/  */ /g')"
        # L'appel système est la seule source sûre quand la commande rend 0 : il
        # montre le vrai code d'erreur du noyau (ESRCH, EPERM, ENOSYS, EINVAL…).
        if command -v strace >/dev/null 2>&1; then
            printf '     quotactl (strace) : %s\n' \
                "$(strace -f -e trace=quotactl setquota -u "$uid" 51200 51200 0 0 / 2>&1 \
                    | grep -o 'quotactl.*' | tail -n 1)"
        else
            printf '     quotactl (strace) : strace absent (apt install strace) — le code du noyau manque\n'
        fi
    fi
}

section "Expérience : deux comptes jetables"
STAMP=$$
SYSTEM_ACCOUNT=saeqts$STAMP
NORMAL_ACCOUNT=saeqtn$STAMP

if useradd -r -M -d "/tmp/$SYSTEM_ACCOUNT" -s /usr/sbin/nologin "$SYSTEM_ACCOUNT" 2>/dev/null; then
    CREATED+=("$SYSTEM_ACCOUNT")
    probe "$SYSTEM_ACCOUNT" "compte système (comme <compte>b)"
else
    note "création impossible du compte système jetable"
fi
if useradd -M -d "/tmp/$NORMAL_ACCOUNT" -s /bin/bash "$NORMAL_ACCOUNT" 2>/dev/null; then
    CREATED+=("$NORMAL_ACCOUNT")
    probe "$NORMAL_ACCOUNT" "compte normal (comme le compte d'hébergement)"
else
    note "création impossible du compte normal jetable"
fi

section "Comment lire le résultat"
note "quota appliqué sur les deux   → le sous-système fonctionne ; le compte <compte>b"
note "                               diffère autrement (nom, home, shell) : relancer"
note "                               le canari et lire la double mesure du helper."
note "quota appliqué sur aucun      → setquota n'écrit pas : vérifier que le montage"
note "                               annoncé par findmnt est bien celui de /aquota.user"
note "                               et que quotaon -u / ne renvoie pas d'erreur."
note "seul le compte normal reçoit  → l'écriture échoue pour les comptes système :"
note "                               le helper doit alors quotater par uid, ou l'offre"
note "                               doit créer le compte <compte>b hors gamme système."
note "et surtout : l'errno de Q_SETQUOTA (section quotactl) tranche — EPERM/EACCES"
note "= quotas inactifs côté noyau, ESRCH = pas d'entrée pour cet uid, EINVAL ="
note "format incompatible avec le montage (ici : option « quota » v1 annoncée,"
note "fichier /aquota.user v2 présent, /quota.user absent)."
