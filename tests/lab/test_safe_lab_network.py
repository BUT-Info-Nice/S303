"""Contrôle de la route NAT de `test-vbox-safe.sh`, sur une table `ip route` réelle.

Régression du 26/12/2026 sur `sae-server` : le contrôle cherchait la chaîne
exacte `default via 10.0.2.2 dev enp0s3`. Il passait la veille, puis a échoué
(`default NAT route is missing/changed`) sans dire *ce qui* avait pris la route
par défaut — un nœud de sortie Tailscale coupe la NAT et rend le message
inutilisable. Le contrôle accepte désormais toute ligne `default` passant par la
passerelle NAT, quels que soient ses attributs (`proto`, `src`, `metric`), et son
échec cite les autres routes par défaut observées.

Les tests rejouent `SAE_LAB_ROUTE_ONLY=1` avec une table fournie : aucun `sudo`,
aucune lecture de l'hôte.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/test-vbox-safe.sh"

# Table du serveur de labo : NAT VirtualBox, host-only, Docker en linkdown.
NAT_ROUTES = """\
default via 10.0.2.2 dev enp0s3
10.0.2.0/24 dev enp0s3 proto kernel scope link src 10.0.2.15
172.17.0.0/16 dev docker0 proto kernel scope link src 172.17.0.1 linkdown
192.168.56.0/24 dev enp0s8 proto kernel scope link src 192.168.56.10
"""


def route_check(routes: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as temporary:
        fixture = Path(temporary) / "routes.txt"
        fixture.write_text(routes, encoding="utf-8")
        env = {key: value for key, value in os.environ.items() if not key.startswith("SAE_")}
        env.update({"SAE_LAB_ROUTE_FILE": str(fixture), "SAE_LAB_ROUTE_ONLY": "1",
                    "SAE_LAB_MODE": "disposable"})
        env.update(extra_env or {})
        return subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True,
                              env=env, timeout=120, check=False)


class NatRouteTests(unittest.TestCase):
    def test_the_historical_line_still_passes(self):
        result = route_check(NAT_ROUTES)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS: route par défaut via la passerelle NAT 10.0.2.2", result.stdout)

    def test_extra_attributes_on_the_default_line_do_not_break_it(self):
        # `dhclient` peut réécrire la ligne avec `proto dhcp src … metric …`.
        routes = ("default via 10.0.2.2 dev enp0s3 proto dhcp src 10.0.2.15 metric 100\n"
                  "10.0.2.0/24 dev enp0s3 proto kernel scope link src 10.0.2.15 metric 100\n")
        result = route_check(routes)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS:", result.stdout)

    def test_a_renamed_nat_interface_is_accepted(self):
        result = route_check("default via 10.0.2.2 dev enp0s4\n")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_tailscale_default_beside_the_nat_route_is_not_a_failure(self):
        routes = NAT_ROUTES + "default via 100.64.0.1 dev tailscale0 metric 5000\n"
        result = route_check(routes)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_tailscale_default_alone_is_refused_and_named(self):
        # Nœud de sortie Tailscale : la NAT reste configurée mais n'est plus la
        # route par défaut. L'échec doit citer la route qui a pris la place.
        result = route_check("default via 100.64.0.1 dev tailscale0 metric 5000\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL: pas de route par défaut via 10.0.2.2", result.stderr)
        self.assertIn("default via 100.64.0.1 dev tailscale0", result.stderr)
        self.assertIn("SAE_LAB_ALLOW_NAT_FREE=1", result.stderr)

    def test_no_default_route_is_reported_as_such(self):
        result = route_check("192.168.56.0/24 dev enp0s8 proto kernel scope link src 192.168.56.10\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("autres routes par défaut : aucune", result.stderr)

    def test_a_gateway_lookalike_does_not_match(self):
        # 10.0.2.22 commence comme 10.0.2.2 : la comparaison est sur le jeton entier.
        result = route_check("default via 10.0.2.22 dev enp0s3\n")
        self.assertEqual(result.returncode, 1)

    def test_the_gateway_can_be_overridden_for_another_lab(self):
        result = route_check("default via 10.0.3.1 dev enp0s3\n",
                             {"SAE_LAB_NAT_GATEWAY": "10.0.3.1"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("NAT 10.0.3.1", result.stdout)

    def test_missing_route_file_is_a_usage_error(self):
        env = {key: value for key, value in os.environ.items() if not key.startswith("SAE_")}
        env["SAE_LAB_ROUTE_ONLY"] = "1"
        result = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True,
                                env=env, timeout=120, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("SAE_LAB_ROUTE_FILE", result.stderr)


if __name__ == "__main__":
    unittest.main()
