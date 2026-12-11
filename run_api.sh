#!/usr/bin/env bash
# Démarre les services de l'API et vérifie que le catalogue répond en HTTP 200.
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  printf '[ERREUR] Ce script doit être exécuté avec sudo : sudo ./run_api.sh\n' >&2
  exit 1
fi

API_URL="${1:-http://127.0.0.1/api/offers}"

printf '[API] Activation et démarrage de MariaDB et Apache...\n'
sudo systemctl enable --now mariadb apache2

printf '[API] Vérification de la configuration Apache...\n'
sudo apache2ctl configtest

printf '[API] Vérification de %s\n' "$API_URL"
if ! response="$(curl -sS -i --connect-timeout 5 --max-time 15 "$API_URL")"; then
  printf '[ERREUR] Impossible de contacter l’API : %s\n' "$API_URL" >&2
  exit 1
fi

printf '%s\n' "$response"

http_code="$(printf '%s\n' "$response" | awk 'NR == 1 { print $2 }')"
if [[ "$http_code" != "200" ]]; then
  printf '[ERREUR] L’API a répondu HTTP %s au lieu de HTTP 200.\n' "${http_code:-inconnu}" >&2
  exit 1
fi

printf '[OK] API disponible : %s\n' "$API_URL"
