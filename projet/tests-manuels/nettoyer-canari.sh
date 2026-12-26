#!/usr/bin/env bash
# Supprime UNIQUEMENT les ressources d'un canari identifié (compte saec…).
#
# Le canari réel ne nettoie rien par conception (supprimer après un échec
# partiel pourrait toucher des données voisines). Ce script rend le nettoyage
# explicite, ciblé et vérifiable : il n'agit que sur le compte nommé, son
# chroot, son vhost, ses blocs SFTP (hébergement et sauvegardes), son espace de
# sauvegarde, ses secrets, et sur les enregistrements DNS du label donné.
#
# Usage :
#   sudo bash projet/tests-manuels/nettoyer-canari.sh saec9082s7008            # liste
#   sudo bash projet/tests-manuels/nettoyer-canari.sh saec9082s7008 --apply    # supprime
#   sudo bash projet/tests-manuels/nettoyer-canari.sh saec9082s7008 canari2-1150 --apply
set -Eeuo pipefail

ACCOUNT=${1:-}
shift || true
APPLY=0
LABEL=""
for argument in "$@"; do
    case "$argument" in
        --apply) APPLY=1 ;;
        *) LABEL=$argument ;;
    esac
done

WEB_ROOT=/var/www/sae/tenants
APACHE_SITES=/etc/apache2/sites-available
APACHE_ENABLED=/etc/apache2/sites-enabled
SSH_CONFIG=/etc/ssh/sshd_config
SECRET_ROOT=/etc/sae/tenant-secrets
ZONE=dataminer.sae.fr
ZONE_FILE=/etc/bind/db.$ZONE
SFTP_BEGIN="# BEGIN SAE managed tenant SFTP accounts"
SFTP_END="# END SAE managed tenant SFTP accounts"

REMAINING=()
die() { printf 'REFUSÉ : %s\n' "$1" >&2; exit 1; }
act() { printf '%s %s\n' "$([[ $APPLY == 1 ]] && echo 'SUPPRIME' || echo 'SERAIT')" "$1"; }
remains() { REMAINING+=("$1"); }

# Efface un compte système du canari. Une session ouverte (sshd enfant, session
# SFTP du canari) fait échouer `userdel` : on ne doit ni l'ignorer, ni interrompre
# le nettoyage des autres ressources (observé sur sae-server le 26/12/2026 :
# `userdel` a interrompu le script au milieu, laissant vhost, SFTP et DNS).
remove_account() {
    local user="$1" expected_home="$2" home uid pids
    if ! getent passwd "$user" >/dev/null; then
        printf 'ABSENT  compte système %s\n' "$user"
        return 0
    fi
    home=$(getent passwd "$user" | cut -d: -f6)
    [[ $home == "$expected_home" ]] \
        || die "le home de $user ($home) n'est pas $expected_home : arrêt par prudence"
    uid=$(getent passwd "$user" | cut -d: -f3)
    act "compte système $user"
    [[ $APPLY == 1 ]] || return 0
    if ! userdel "$user" 2>/dev/null; then
        pids=$(pgrep -u "$uid" 2>/dev/null | tr '\n' ' ' || true)
        printf 'ATTENTION compte %s encore utilisé (pid : %s) : arrêt puis nouvelle tentative\n' \
            "$user" "${pids:-inconnus}"
        pkill -TERM -u "$uid" 2>/dev/null || true
        sleep 1
        if ! userdel "$user" 2>/dev/null; then
            printf 'ÉCHEC   compte système %s toujours utilisé : supprime-le à la main (sudo userdel -f %s)\n' \
                "$user" "$user" >&2
            remains "compte système $user"
            return 1
        fi
    fi
    # L'enregistrement de quota est indexé par uid : sans purge, un futur compte
    # héritant du même uid naîtrait avec un quota déjà consommé ou dépassé.
    setquota -u "$uid" 0 0 0 0 / 2>/dev/null \
        && printf 'SUPPRIME quota uid %s (ex-%s)\n' "$uid" "$user"
    return 0
}

[[ ${EUID} -eq 0 ]] || die "ce nettoyage doit tourner en root (sudo bash $0 …)"
[[ $ACCOUNT =~ ^saec[0-9]+s[0-9]+(m[1-9][0-9]*)?$ ]] \
    || die "compte invalide « $ACCOUNT » : attendu saec<client>s<service>[m<index>]"
if [[ -n $LABEL ]]; then
    [[ $LABEL =~ ^[a-z0-9][a-z0-9-]{0,60}$ ]] || die "label invalide « $LABEL »"
fi

CHROOT=$WEB_ROOT/$ACCOUNT
TLS_ROOT=/etc/sae/tenant-tls
# Espace de sauvegarde du client (CDC §3.1/§4.2) : un répertoire par compte, hors
# racine web, et son compte système propriétaire <compte>b.
BACKUP_ROOT=/var/backups/sae/clients
VHOST=$APACHE_SITES/sae-$ACCOUNT.conf
VHOST_NAME=sae-$ACCOUNT

# Compte d'hébergement parent : un compte de boîte mail (…m1) se nettoie aussi via
# son parent pour le chroot, le vhost et le quota.
BASE=${ACCOUNT}
[[ $ACCOUNT =~ ^(saec[0-9]+s[0-9]+)m[1-9][0-9]*$ ]] && BASE=${BASH_REMATCH[1]}
LABEL_MARKER=$SECRET_ROOT/$BASE.canary-label

# Le label du canari est déduit du ServerName du vhost (<label>-host.<zone>) quand
# il n'est pas fourni : évite de le recopier à la main et de se tromper.
if [[ -z $LABEL && -f $VHOST ]]; then
    fqdn=$(awk '/^[[:space:]]*ServerName/ {print $2; exit}' "$VHOST")
    base=${fqdn%.$ZONE}
    if [[ $base =~ ^(.+)-(host|domain)$ ]]; then
        LABEL=${BASH_REMATCH[1]}
        printf 'Label déduit du vhost %s : %s\n' "$VHOST" "$LABEL"
    fi
fi

# Repli : le canari dépose son label à côté de ses secrets, ce qui permet de
# retrouver les enregistrements DNS même quand le vhost a déjà été supprimé par un
# premier passage.
if [[ -z $LABEL && -f $LABEL_MARKER ]]; then
    candidate=$(head -n 1 "$LABEL_MARKER" | tr -d '[:space:]')
    if [[ $candidate =~ ^[a-z0-9][a-z0-9-]{0,60}$ ]]; then
        LABEL=$candidate
        printf 'Label lu dans %s : %s\n' "$LABEL_MARKER" "$LABEL"
    else
        printf 'IGNORÉ  marqueur de label illisible : %s\n' "$LABEL_MARKER"
    fi
fi

[[ $APPLY == 1 ]] || printf 'Mode liste (ajoute --apply pour supprimer).\n\n'

# 1. Compte système et chroot
remove_account "$ACCOUNT" "$CHROOT" || true
if [[ -d $CHROOT ]]; then
    act "chroot $CHROOT"
    [[ $APPLY == 1 ]] && rm -rf -- "$CHROOT"
else
    printf 'ABSENT  chroot %s\n' "$CHROOT"
fi

# 1b. Comptes boîte mail du canari (le helper crée <compte>m<index> sous /var/mail/sae)
MAIL_ACCOUNTS=()
if [[ $ACCOUNT != "$BASE" ]]; then
    MAIL_ACCOUNTS+=("$ACCOUNT")
else
    while read -r name; do
        [[ -n $name ]] && MAIL_ACCOUNTS+=("$name")
    done < <(getent passwd | awk -F: -v p="$BASE" '$1 ~ "^" p "m[1-9][0-9]*$" {print $1}')
fi
MAIL_ROOT=/var/mail/sae
for mail_account in ${MAIL_ACCOUNTS[@]+"${MAIL_ACCOUNTS[@]}"}; do
    mail_home=$MAIL_ROOT/$mail_account
    if getent passwd "$mail_account" >/dev/null; then
        observed=$(getent passwd "$mail_account" | cut -d: -f6)
        [[ $observed == "$mail_home" ]] \
            || die "le home de $mail_account ($observed) n'est pas sous $MAIL_ROOT : arrêt par prudence"
        act "compte de boîte mail $mail_account"
        [[ $APPLY == 1 ]] && userdel "$mail_account"
    else
        printf 'ABSENT  compte de boîte mail %s\n' "$mail_account"
    fi
    if [[ -d $mail_home ]]; then
        act "arborescence mail $mail_home"
        [[ $APPLY == 1 ]] && rm -rf -- "$mail_home"
    fi
done
[[ ${#MAIL_ACCOUNTS[@]} -gt 0 ]] || printf 'ABSENT  compte de boîte mail de %s\n' "$BASE"

# 1c. Ressources SGBD du canari (MariaDB, PostgreSQL en mode réel)
# Le compte SGBD porte le nom du compte d'hébergement ; la base réelle s'appelle
# sae_c<client>_s<service>. La base de test `sae_prov_test` est partagée et n'est
# pas supprimée : seuls le compte du canari et son secret sont retirés.
DB_NAME=$(printf '%s' "$BASE" | sed -E 's/^saec([0-9]+)s([0-9]+)$/sae_c\1_s\2/')
mariadb_cli=$(command -v mariadb || command -v mysql || true)
if [[ -n $mariadb_cli ]]; then
    if [[ $APPLY == 1 ]]; then
        if "$mariadb_cli" --protocol=socket -uroot \
                -e "DROP USER IF EXISTS '$BASE'@'localhost';" 2>/dev/null; then
            act "compte MariaDB $BASE@localhost et ses droits"
        else
            printf 'IGNORÉ  MariaDB : service indisponible (compte %s non vérifié)\n' "$BASE"
        fi
    else
        present=$("$mariadb_cli" --protocol=socket -uroot --batch --skip-column-names \
            -e "SELECT COUNT(*) FROM mysql.user WHERE User='$BASE';" 2>/dev/null || true)
        if [[ $present == 0 ]]; then
            printf 'ABSENT  compte MariaDB %s@localhost\n' "$BASE"
        elif [[ -n $present ]]; then
            act "compte MariaDB $BASE@localhost et ses droits"
        else
            printf 'IGNORÉ  MariaDB : service indisponible (compte %s non vérifié)\n' "$BASE"
        fi
    fi
fi
if command -v psql >/dev/null && id postgres >/dev/null 2>&1; then
    pg_role=$(runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='$BASE'" 2>/dev/null || true)
    if [[ $pg_role == 1 ]]; then
        act "rôle PostgreSQL $BASE"
        if [[ $APPLY == 1 ]]; then
            runuser -u postgres -- psql -qc "DROP ROLE IF EXISTS \"$BASE\";" >/dev/null 2>&1 \
                || printf 'IGNORÉ  rôle PostgreSQL %s : encore propriétaire de ses objets (REASSIGN requis)\n' "$BASE"
        fi
    else
        printf 'ABSENT  rôle PostgreSQL %s\n' "$BASE"
    fi
fi

# 1d. Certificat HTTPS du site hébergé (clé privée root uniquement)
if [[ -d $TLS_ROOT/$BASE ]]; then
    act "certificat du site $TLS_ROOT/$BASE"
    [[ $APPLY == 1 ]] && rm -rf -- "$TLS_ROOT/$BASE"
else
    printf 'ABSENT  certificat du site %s\n' "$TLS_ROOT/$BASE"
fi

# 1e. Espace de sauvegarde du client et son compte d'accès en lecture
# Le compte n'existe que pour le compte d'hébergement parent (pas pour une boîte
# mail). Comme pour le chroot web, le home doit désigner exactement l'espace de
# sauvegarde, sinon on refuse de supprimer quoi que ce soit.
BACKUP_ACCOUNT=$BASE'b'
BACKUP_SPACE=$BACKUP_ROOT/$BASE
remove_account "$BACKUP_ACCOUNT" "$BACKUP_SPACE" || true
if [[ -d $BACKUP_SPACE ]]; then
    # Les instantanés sont en lecture seule : root les retire quand même, mais on
    # le dit pour que la trace montre bien ce qui a été supprimé.
    act "espace de sauvegarde $BACKUP_SPACE ($(find "$BACKUP_SPACE" -mindepth 1 -maxdepth 1 \
        ! -name latest | wc -l) instantané(s))"
    [[ $APPLY == 1 ]] && rm -rf -- "$BACKUP_SPACE"
else
    printf 'ABSENT  espace de sauvegarde %s\n' "$BACKUP_SPACE"
fi

# 2. Vhost Apache
if [[ -f $VHOST ]]; then
    act "vhost $VHOST (+ lien sites-enabled)"
    if [[ $APPLY == 1 ]]; then
        [[ -L $APACHE_ENABLED/$VHOST_NAME.conf ]] && a2dissite "$VHOST_NAME" >/dev/null
        rm -f -- "$VHOST"
        apache2ctl configtest >/dev/null && systemctl reload apache2
    fi
else
    printf 'ABSENT  vhost %s\n' "$VHOST"
fi

# 3. Bloc SFTP managé (la région marquée est réécrite sans ce compte)
# Deux blocs peuvent appartenir au canari : celui du compte d'hébergement
# (`ChrootDirectory` web) et celui de l'accès aux sauvegardes (`…b`).
SFTP_EXTRA=""
[[ $ACCOUNT == "$BASE" ]] && SFTP_EXTRA="Match User ${BASE}b"
if grep -qxF "$SFTP_BEGIN" "$SSH_CONFIG"; then
    if awk -v begin="$SFTP_BEGIN" -v end="$SFTP_END" -v user="Match User $ACCOUNT" \
        -v extra="$SFTP_EXTRA" '
        $0 == begin {in_region=1}
        in_region && $0 == end {in_region=0; print; next}
        in_region && (extra != "" && $0 == extra) {drop=1; next}
        in_region && $0 == user {drop=1; next}
        in_region && drop && /^[^[:space:]]/ {drop=0}
        drop {next}
        {print}
    ' "$SSH_CONFIG" > "$SSH_CONFIG.nettoyage"; then
        if cmp -s "$SSH_CONFIG" "$SSH_CONFIG.nettoyage"; then
            printf 'ABSENT  bloc SFTP de %s\n' "$ACCOUNT"
            rm -f -- "$SSH_CONFIG.nettoyage"
        else
            act "bloc(s) « Match User $ACCOUNT » de $SSH_CONFIG"
            if [[ $APPLY == 1 ]]; then
                if sshd -t -f "$SSH_CONFIG.nettoyage"; then
                    install -m 0644 -o root -g root "$SSH_CONFIG.nettoyage" "$SSH_CONFIG"
                    rm -f -- "$SSH_CONFIG.nettoyage"
                    systemctl reload ssh
                else
                    rm -f -- "$SSH_CONFIG.nettoyage"
                    die "le sshd_config sans ce bloc est invalide : rien n'a été modifié"
                fi
            fi
        fi
    fi
fi

# 4. Enregistrements DNS du label (le canari crée <label>-domain et <label>-host)
if [[ -n $LABEL && -f $ZONE_FILE ]]; then
    if grep -qE "^${LABEL}-(domain|host)[[:space:]]" "$ZONE_FILE"; then
        act "enregistrements DNS $LABEL-{domain,host} dans $ZONE_FILE"
        if [[ $APPLY == 1 ]]; then
            cp -a -- "$ZONE_FILE" "$ZONE_FILE.avant-nettoyage"
            sed -i -E "/^${LABEL}-(domain|host)[[:space:]]/d" "$ZONE_FILE"
            if named-checkzone "$ZONE" "$ZONE_FILE" >/dev/null; then
                rndc reload "$ZONE" >/dev/null
                rm -f -- "$ZONE_FILE.avant-nettoyage"
            else
                cp -a -- "$ZONE_FILE.avant-nettoyage" "$ZONE_FILE"
                rm -f -- "$ZONE_FILE.avant-nettoyage"
                die "zone invalide après retrait : fichier restauré"
            fi
        fi
    else
        printf 'ABSENT  enregistrements DNS de %s\n' "$LABEL"
    fi
elif [[ -z $LABEL ]]; then
    printf 'IGNORÉ  DNS : indique le label du canari pour retirer ses enregistrements\n'
fi

# 5. Secrets éventuels (quota, base, boîte mail — y compris l'ancien nommage)
secrets=("$SECRET_ROOT/$ACCOUNT.quota" "$SECRET_ROOT/$BASE.quota"
         "$SECRET_ROOT/$ACCOUNT.mail.json" "$SECRET_ROOT/$BASE.mail.json"
         "$SECRET_ROOT/$DB_NAME.json")
for mail_account in ${MAIL_ACCOUNTS[@]+"${MAIL_ACCOUNTS[@]}"}; do
    secrets+=("$SECRET_ROOT/$mail_account.mail.json")
done
while IFS= read -r secret; do
    [[ -f $secret ]] || continue
    act "secret $secret"
    [[ $APPLY == 1 ]] && rm -f -- "$secret"
done < <(printf '%s\n' "${secrets[@]}" | awk '!seen[$0]++')

if [[ -f $LABEL_MARKER ]]; then
    act "marqueur de label $LABEL_MARKER"
    [[ $APPLY == 1 ]] && rm -f -- "$LABEL_MARKER"
fi

# Le secret de la base de test partagée n'est retiré que s'il nomme ce canari.
TEST_SECRET=$SECRET_ROOT/sae_prov_test.json
if [[ -f $TEST_SECRET ]]; then
    owner_user=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8")).get("username", ""))' \
        "$TEST_SECRET" 2>/dev/null || true)
    if [[ $owner_user == "$BASE" ]]; then
        act "secret $TEST_SECRET (base de test partagée, identifiant de ce canari)"
        [[ $APPLY == 1 ]] && rm -f -- "$TEST_SECRET"
    else
        printf 'CONSERVÉ  %s : identifiant appartenant à un autre compte (%s)\n' "$TEST_SECRET" "${owner_user:-illisible}"
    fi
fi

if (( ${#REMAINING[@]} )); then
    printf '\n%d élément(s) non supprimé(s) :\n' "${#REMAINING[@]}" >&2
    printf '  - %s\n' "${REMAINING[@]}" >&2
    printf 'Relance ce script après fermeture des sessions concernées.\n' >&2
    exit 1
fi
printf '\n%s\n' "$([[ $APPLY == 1 ]] && echo 'Nettoyage terminé.' || echo 'Aucune modification effectuée (mode liste).')"
