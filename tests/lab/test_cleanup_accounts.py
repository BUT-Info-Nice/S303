"""Effacement d'un compte canari par `nettoyer-canari.sh`, sans toucher à l'hôte.

Régression du 26/12/2026 : sur `sae-server`, `userdel saec9095s7021` a échoué
(« l'utilisateur est actuellement utilisé par le processus 34751 ») et, sous
`set -Eeuo pipefail`, a interrompu tout le nettoyage : vhost, bloc SFTP, espace
de sauvegarde et DNS sont restés en place, sans bilan.

La fonction `remove_account` est extraite du script et rejouée avec des
commandes simulées (`getent`, `userdel`, `pgrep`, `pkill`, `setquota`), ce qui
permet de vérifier les quatre issues : compte absent, suppression directe,
compte occupé puis libéré (nouvelle tentative), compte toujours occupé (échec
consigné sans interrompre le reste). Aucun compte n'est créé ou supprimé ici.
"""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/nettoyer-canari.sh"

HARNESS = r'''#!/usr/bin/env bash
set -Eeuo pipefail
APPLY=1
act() { printf '%s %s\n' "SUPPRIME" "$1"; }
remains() { REMAINING+=("$1"); }
die() { printf 'REFUSÉ : %s\n' "$1" >&2; exit 1; }
EXIST=1
HOME_DIR="/var/www/sae/tenants/saec1s2"
ACCOUNT_UID=996
USERDEL_FAILS=0
TRACE=$(mktemp)
export TRACE
getent() { [[ $EXIST == 1 ]] || return 2;
    printf '%s:x:%s:%s::%s:/usr/sbin/nologin\n' "$2" "$ACCOUNT_UID" "$ACCOUNT_UID" "$HOME_DIR"; }
userdel() {
    if (( USERDEL_FAILS > 0 )); then
        USERDEL_FAILS=$((USERDEL_FAILS-1))
        printf 'userdel: %s est utilisé par le processus 34751\n' "$1" >&2
        return 1
    fi
    EXIST=0
}
pgrep() { printf '34751\n'; }
pkill() { :; }
setquota() { printf 'setquota %s\n' "$*" >> "$TRACE"; }
sleep() { :; }
# --- fonction sous test, extraite du script réel ---------------------------
__FUNCTION__
# --- scénarios ------------------------------------------------------------
case "$1" in
    absent)
        EXIST=0
        remove_account saec1s2 "$HOME_DIR" || true
        ;;
    direct)
        remove_account saec1s2 "$HOME_DIR" || true
        ;;
    libere)
        USERDEL_FAILS=1
        remove_account saec1s2 "$HOME_DIR" || true
        ;;
    occupe)
        USERDEL_FAILS=9
        remove_account saec1s2 "$HOME_DIR" || printf 'code=%s\n' "$?"
        ;;
esac
printf 'RESTANTS=%s\n' "${#REMAINING[@]}"
printf 'TRACE=%s\n' "$(tr '\n' '|' < "$TRACE")"
'''


def extract_function() -> str:
    """Bloc `REMAINING=()` → fin de `remove_account`, tel quel dans le script."""
    lines = SCRIPT.read_text(encoding="utf-8").splitlines()
    start = next(index for index, line in enumerate(lines) if line.startswith("REMAINING=()"))
    end = next(index for index in range(start, len(lines))
               if lines[index] == "}" and "remove_account" not in lines[index])
    return "\n".join(lines[start:end + 1])


def run_scenario(scenario: str) -> subprocess.CompletedProcess[str]:
    function = extract_function()
    assert "remove_account()" in function
    assert "pkill" in function and "setquota" in function
    with tempfile.TemporaryDirectory(prefix="sae-cleanup-account-") as temporary:
        script = Path(temporary) / "harness.sh"
        script.write_text(HARNESS.replace("__FUNCTION__", function), encoding="utf-8")
        return subprocess.run(["bash", str(script), scenario], capture_output=True,
                              text=True, timeout=60, check=False)


class RemoveAccountTests(unittest.TestCase):
    def test_missing_account_is_reported_not_failed(self):
        result = run_scenario("absent")
        self.assertEqual(result.returncode, 0)
        self.assertIn("ABSENT  compte système saec1s2", result.stdout)
        self.assertIn("RESTANTS=0", result.stdout)

    def test_direct_deletion_also_clears_the_numeric_quota_record(self):
        result = run_scenario("direct")
        self.assertEqual(result.returncode, 0)
        self.assertIn("SUPPRIME compte système saec1s2", result.stdout)
        # Le quota est indexé par uid : il est purgé avec l'ancien uid.
        self.assertIn("SUPPRIME quota uid 996 (ex-saec1s2)", result.stdout)
        self.assertIn("TRACE=setquota -u 996 0 0 0 0 /|", result.stdout)

    def test_busy_account_is_retried_after_terminating_its_processes(self):
        result = run_scenario("libere")
        self.assertEqual(result.returncode, 0)
        self.assertIn("encore utilisé (pid : 34751", result.stdout)
        self.assertIn("SUPPRIME quota uid 996 (ex-saec1s2)", result.stdout)
        self.assertIn("RESTANTS=0", result.stdout)

    def test_still_busy_account_is_recorded_and_reported(self):
        result = run_scenario("occupe")
        self.assertIn("ÉCHEC   compte système saec1s2 toujours utilisé", result.stderr)
        self.assertIn("sudo userdel -f saec1s2", result.stderr)
        self.assertIn("code=1", result.stdout)
        self.assertIn("RESTANTS=1", result.stdout)


if __name__ == "__main__":
    unittest.main()
