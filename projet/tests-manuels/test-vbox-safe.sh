#!/usr/bin/env bash
# Safe local validation for the vbox lab. Never enables provisioning or creates resources.
set -Eeuo pipefail

HELPER=/usr/local/sbin/sae-provision-customer
CONFIG=/etc/sae/customer-provisioning.json
SUDOERS=/etc/sudoers.d/sae-provision-customer
# Identité du labo : 192.168.56.10 sur enp0s8 (montage VirtualBox documenté).
# SAE_LAB_IF / SAE_LAB_IP permettent un autre nom de carte ou une autre adresse
# (par exemple 100.64.0.4 sur Headscale) ; SAE_LAB_ALLOW_NAT_FREE=1 retire
# l'exigence de la route NAT 10.0.2.2 propre à VirtualBox.
HOSTONLY_IP=${SAE_LAB_IP:-192.168.56.10}
HOSTONLY_RE=${HOSTONLY_IP//./\\.}

pass() { printf 'PASS: %s\n' "$1"; }
fail() { printf 'FAIL: %s\n' "$1" >&2; exit 1; }

sudo test -x "$HELPER" || fail "helper missing/not executable: $HELPER"
sudo test -r "$CONFIG" || fail "helper policy missing: $CONFIG"
sudo test -r "$SUDOERS" || fail "sudoers rule missing: $SUDOERS"

sudo python3 - "$CONFIG" <<'PY' || exit 1
import json, os, stat, sys
p = sys.argv[1]
st = os.stat(p)
assert st.st_uid == 0, "policy is not root-owned"
assert stat.S_IMODE(st.st_mode) == 0o600, "policy mode is not 0600"
assert json.load(open(p, encoding="utf-8")).get("enabled") is False, "provisioning must remain disabled"
print("PASS: root-owned policy mode 0600, enabled=False")
PY

sudo python3 - "$HELPER" "$SUDOERS" <<'PY' || exit 1
import os, stat, sys
for path, expected in ((sys.argv[1], 0o750), (sys.argv[2], 0o440)):
    st = os.stat(path)
    assert st.st_uid == 0, f"{path} is not root-owned"
    assert stat.S_IMODE(st.st_mode) == expected, f"{path} mode is not {expected:o}"
print("PASS: helper and sudoers ownership/modes")
PY
sudo visudo -c >/dev/null || fail "visudo validation failed"
pass "visudo -c"

run_reject() {
    local label="$1" expected="$2" payload="$3" output status
    set +e
    output=$(printf '%s\n' "$payload" | sudo -u www-data sudo -n "$HELPER" 2>&1)
    status=$?
    set -e
    if [[ "$status" -ne 1 || "$output" != *"$expected"* ]]; then
        printf 'FAIL: %s (exit=%s)\n%s\n' "$label" "$status" "$output" >&2
        exit 1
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
arg_output=$(sudo -u www-data sudo -n "$HELPER" --version </dev/null 2>&1)
arg_status=$?
set -e
if [[ "$arg_status" -eq 0 ]] || ! grep -qiE 'password|mot de passe' <<<"$arg_output"; then
    printf 'FAIL: sudoers accepted arbitrary arguments (exit=%s)\n%s\n' "$arg_status" "$arg_output" >&2
    exit 1
fi
pass "sudoers rejects arbitrary wrapper arguments"

# La carte host-only peut être renommée : on cherche l'interface qui porte
# réellement l'adresse du labo plutôt que de figer enp0s8.
HOSTONLY_IF=${SAE_LAB_IF:-$(ip -4 -o addr show \
    | awk -v ip="$HOSTONLY_IP" '$4 ~ ("^" ip "/") {print $2; exit}')}
[[ -n $HOSTONLY_IF ]] || fail "host-only IP $HOSTONLY_IP is not configured on any interface (ip -4 -o addr show; SAE_LAB_IP/SAE_LAB_IF)"
ip -4 -o addr show dev "$HOSTONLY_IF" | grep -q "inet $HOSTONLY_RE/" \
    || fail "host-only IP $HOSTONLY_IP is not configured on $HOSTONLY_IF (ip -4 -o addr show)"
if [[ ${SAE_LAB_ALLOW_NAT_FREE:-0} == "1" ]]; then
    ip route | grep -q '^default ' || fail "no default route on this host"
    pass "host-only address and default route (NAT check waived)"
else
    ip route | grep -q 'default via 10\.0\.2\.2 dev enp0s3' || fail "default NAT route is missing/changed"
    pass "host-only address and NAT default route"
fi

systemctl is-active --quiet named || fail "named is not active; script will not start services"
systemctl is-active --quiet apache2 || fail "apache2 is not active; script will not start services"
[[ "$(systemctl is-enabled named 2>/dev/null || true)" == "disabled" ]] || fail "named must remain disabled at boot"
[[ "$(systemctl is-enabled apache2 2>/dev/null || true)" == "disabled" ]] || fail "apache2 must remain disabled at boot"
! systemctl is-active --quiet postfix || fail "postfix unexpectedly active"
! systemctl is-active --quiet dovecot || fail "dovecot unexpectedly active"
[[ "$(systemctl is-enabled postfix 2>/dev/null || true)" == "disabled" ]] || fail "postfix must remain disabled at boot"
[[ "$(systemctl is-enabled dovecot 2>/dev/null || true)" == "disabled" ]] || fail "dovecot must remain disabled at boot"
pass "service states (BIND/Apache active manually; all remain disabled at boot; mail inactive)"

listeners=$(sudo ss -H -lntup)
grep -q '127\.0\.0\.1:53' <<<"$listeners" || fail "BIND loopback listener missing"
grep -q "$HOSTONLY_RE:53" <<<"$listeners" || fail "BIND host-only listener missing"
grep -q "$HOSTONLY_RE:80" <<<"$listeners" || fail "Apache host-only listener missing"
if grep -Eq '(^|[[:space:]])(0\.0\.0\.0|\*|10\.0\.2\.15|\[::\]):(53|80)([[:space:]]|$)' <<<"$listeners"; then
    fail "DNS/HTTP listener found on wildcard or NAT address"
fi
pass "DNS/HTTP listeners confined to loopback and host-only"

answer=$(dig +short @"$HOSTONLY_IP" dataminer.sae.fr A | tail -n 1)
[[ "$answer" == "$HOSTONLY_IP" ]] || fail "unexpected DNS A answer: $answer"
pass "local DNS answer for dataminer.sae.fr"
body=$(curl --fail --silent --show-error --resolve "dataminer.sae.fr:80:$HOSTONLY_IP" http://dataminer.sae.fr/) || fail "local HTTP request failed"
grep -Fq 'SAE lab HTTP OK' <<<"$body" || fail "unexpected HTTP test page"
pass "local HTTP test page"

printf '\nALL SAFE LAB CHECKS PASSED. No resource provisioning was attempted.\n'
