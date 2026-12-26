#!/usr/bin/env bash
# Supprime UNIQUEMENT les ressources d'un canari identifié (compte saec…).
#
# Le canari réel ne nettoie rien par conception (supprimer après un échec
# partiel pourrait toucher des données voisines). Ce script rend le nettoyage
# explicite, ciblé et vérifiable : il n'agit que sur le compte nommé, son
# chroot, son vhost, son bloc SFTP, ses secrets, et sur les enregistrements DNS
# du label donné.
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

die() { printf 'REFUSÉ : %s\n' "$1" >&2; exit 1; }
act() { printf '%s %s\n' "$([[ $APPLY == 1 ]] && echo 'SUPPRIME' || echo 'SERAIT')" "$1"; }

[[ ${EUID} -eq 0 ]] || die "ce nettoyage doit tourner en root (sudo bash $0 …)"
[[ $ACCOUNT =~ ^saec[0-9]+s[0-9]+(m[1-9][0-9]*)?$ ]] \
    || die "compte invalide « $ACCOUNT » : attendu saec<client>s<service>[m<index>]"
if [[ -n $LABEL ]]; then
    [[ $LABEL =~ ^[a-z0-9][a-z0-9-]{0,60}$ ]] || die "label invalide « $LABEL »"
fi

CHROOT=$WEB_ROOT/$ACCOUNT
VHOST=$APACHE_SITES/sae-$ACCOUNT.conf
VHOST_NAME=sae-$ACCOUNT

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

[[ $APPLY == 1 ]] || printf 'Mode liste (ajoute --apply pour supprimer).\n\n'

# 1. Compte système et chroot
if getent passwd "$ACCOUNT" >/dev/null; then
    home=$(getent passwd "$ACCOUNT" | cut -d: -f6)
    [[ $home == "$WEB_ROOT/$ACCOUNT" ]] \
        || die "le home de $ACCOUNT ($home) n'est pas sous $WEB_ROOT : arrêt par prudence"
    act "compte système $ACCOUNT"
    [[ $APPLY == 1 ]] && userdel "$ACCOUNT"
else
    printf 'ABSENT  compte système %s\n' "$ACCOUNT"
fi
if [[ -d $CHROOT ]]; then
    act "chroot $CHROOT"
    [[ $APPLY == 1 ]] && rm -rf -- "$CHROOT"
else
    printf 'ABSENT  chroot %s\n' "$CHROOT"
fi

# 1b. Comptes boîte mail du canari (le helper crée <compte>m<index> sous /var/mail/sae)
BASE=${ACCOUNT}
[[ $ACCOUNT =~ ^(saec[0-9]+s[0-9]+)m[1-9][0-9]*$ ]] && BASE=${BASH_REMATCH[1]}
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
if grep -qxF "$SFTP_BEGIN" "$SSH_CONFIG"; then
    if awk -v begin="$SFTP_BEGIN" -v end="$SFTP_END" -v user="Match User $ACCOUNT" '
        $0 == begin {in_region=1}
        in_region && $0 == end {in_region=0; print; next}
        in_region && $0 == user {drop=1; next}
        in_region && drop && /^[^[:space:]]/ {drop=0}
        drop {next}
        {print}
    ' "$SSH_CONFIG" > "$SSH_CONFIG.nettoyage"; then
        if cmp -s "$SSH_CONFIG" "$SSH_CONFIG.nettoyage"; then
            printf 'ABSENT  bloc SFTP de %s\n' "$ACCOUNT"
            rm -f -- "$SSH_CONFIG.nettoyage"
        else
            act "bloc « Match User $ACCOUNT » de $SSH_CONFIG"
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
         "$SECRET_ROOT/$ACCOUNT.mail.json" "$SECRET_ROOT/$BASE.mail.json")
for mail_account in ${MAIL_ACCOUNTS[@]+"${MAIL_ACCOUNTS[@]}"}; do
    secrets+=("$SECRET_ROOT/$mail_account.mail.json")
done
while IFS= read -r secret; do
    [[ -f $secret ]] || continue
    act "secret $secret"
    [[ $APPLY == 1 ]] && rm -f -- "$secret"
done < <(printf '%s\n' "${secrets[@]}" | awk '!seen[$0]++')

printf '\n%s\n' "$([[ $APPLY == 1 ]] && echo 'Nettoyage terminé.' || echo 'Aucune modification effectuée (mode liste).')"
