#!/usr/bin/env bash
# Vérification en lecture seule des URL de l'API SAE depuis la VM serveur.
# Teste le loopback, l'IP du serveur, puis le domaine en HTTP et HTTPS.
set -uo pipefail

DOMAIN="${1:-datamining.fr}"
SERVER_IP="${2:-192.168.56.10}"
API_PATH="/api/offers"
PASS=0
FAIL=0

if [[ ! "$DOMAIN" =~ ^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$ ]]; then
  printf '[ERREUR] Domaine invalide : %s\n' "$DOMAIN" >&2
  exit 2
fi
if [[ ! "$SERVER_IP" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then
  printf '[ERREUR] Adresse IPv4 invalide : %s\n' "$SERVER_IP" >&2
  exit 2
fi

result() {
  if [[ "$1" == pass ]]; then
    PASS=$((PASS + 1))
    printf '[OK]      %s\n' "$2"
  else
    FAIL=$((FAIL + 1))
    printf '[ÉCHEC]   %s\n' "$2"
  fi
}

api_get() {
  local label="$1" url="$2" resolve="${3:-}" body code offers
  body="$(mktemp)"
  local -a curl_args=(-k -sS --connect-timeout 4 --max-time 12 -o "$body" -w '%{http_code}')
  [[ -n "$resolve" ]] && curl_args+=(--resolve "$resolve")
  code="$(curl "${curl_args[@]}" "$url" 2>/dev/null || true)"
  if [[ "$code" == 200 ]] && offers="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); o=d.get("offers"); assert isinstance(o,list) and len(o)>0; print(len(o))' "$body" 2>/dev/null)"; then
    result pass "$label : HTTP 200, JSON offres valide ($offers offre(s)) — $url"
  else
    result fail "$label : HTTP ${code:-000}, réponse d’offres invalide ou vide — $url"
  fi
  rm -f "$body"
}

printf '=== Tests des URL de l’API depuis le serveur sae-server ===\n'
printf 'Endpoint : %s | IP serveur : %s | Domaine : %s\n\n' "$API_PATH" "$SERVER_IP" "$DOMAIN"

api_get 'Loopback HTTP' "http://127.0.0.1${API_PATH}"
api_get 'Loopback HTTPS (certificat de démonstration accepté)' "https://127.0.0.1${API_PATH}"
api_get 'IP serveur HTTP' "http://${SERVER_IP}${API_PATH}"
api_get 'IP serveur HTTPS (certificat de démonstration accepté)' "https://${SERVER_IP}${API_PATH}"
api_get 'Domaine HTTP avec résolution forcée vers l’IP serveur' "http://${DOMAIN}${API_PATH}" "${DOMAIN}:80:${SERVER_IP}"
api_get 'Domaine HTTPS avec SNI et résolution forcée vers l’IP serveur' "https://${DOMAIN}${API_PATH}" "${DOMAIN}:443:${SERVER_IP}"

if getent ahostsv4 "$DOMAIN" 2>/dev/null | awk -v ip="$SERVER_IP" '$1 == ip { found=1 } END { exit !found }'; then
  result pass "Résolution DNS locale : $DOMAIN pointe vers $SERVER_IP"
else
  result fail "Résolution DNS locale : $DOMAIN ne pointe pas vers $SERVER_IP (les tests --resolve ci-dessus contournent DNS pour isoler Apache/API)"
fi

printf '\nBilan URL API : %d OK, %d échec(s). Requêtes GET uniquement; aucune donnée n’est modifiée.\n' "$PASS" "$FAIL"
(( FAIL == 0 ))
