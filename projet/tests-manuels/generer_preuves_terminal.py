#!/usr/bin/env python3
"""Capture real safe test, network, Apache and TLS inspection command output.

Run this program once on each VM (server and client). It runs unit/dry-run tests,
read-only network diagnostics, GET requests, and read-only Apache/TLS inspection.
It never edits network, Apache or certificate configuration and never creates
system resources. Actual configuration files are linked from PREUVES_TERMINAL.md;
no `cat` transcript is fabricated.

Examples:
  python3 projet/tests-manuels/generer_preuves_terminal.py --role server
  python3 projet/tests-manuels/generer_preuves_terminal.py --role client

Network defaults follow the documented Tailscale VM pair (server .4, client .3).
The later terminal run shows server .4 and enp0s8 .56.10; the client address
must be confirmed on that VM. Override with SAE_SERVER_IP / SAE_CLIENT_IP for
any other current network configuration.
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import shutil
import socket
import subprocess
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
MANUAL = ROOT / "projet" / "tests-manuels"
UNIT_TESTS = ROOT / "tests" / "provisioning"

# GNOME Terminal light palette, based on the GNOME 3.32 palette.
# Source: https://mail.gnome.org/archives/commits-list/2020-March/msg07314.html
BG = (255, 255, 255)
HEADER = (246, 245, 244)
BORDER = (192, 191, 188)
TEXT = (36, 31, 49)
BLUE = (28, 113, 216)
GREEN = (38, 162, 105)
RED = (192, 28, 40)
BROWN = (181, 131, 90)
MUTED = (94, 92, 100)
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
]
CONFIG_LINKS = [
    ("SQL initial", "../back/config/database.sql"),
    ("Migrations SQL", "../back/migrations/"),
    ("Apache généré par le projet", "../../sae_provision/setup_server/apache.py"),
    ("Configuration réseau générée", "../../sae_provision/setup_server/network.py"),
    ("Configuration DNS BIND générée", "../../sae_provision/setup_server/bind.py"),
    ("Configuration MariaDB générée", "../../sae_provision/setup_server/database.py"),
    ("Configuration sauvegarde générée", "../../sae_provision/setup_server/backups.py"),
    ("Configuration TLS et connectivité constatée", "../../cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md"),
    ("Historique connectivité des VM", "../../cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md"),
    ("Incidents/corrections documentés", "./HISTORIQUE_PROBLEMES_GIT.md"),
]


def font(size: int):
    for candidate in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default()


def wrap_output(text: str, selected_font, draw: ImageDraw.ImageDraw, max_width: int) -> list[str]:
    lines: list[str] = []
    for original in text.splitlines() or [""]:
        if not original:
            lines.append("")
            continue
        current = ""
        for word in original.split():
            candidate = f"{current} {word}".strip()
            if draw.textlength(candidate, font=selected_font) <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                while draw.textlength(word, font=selected_font) > max_width:
                    n = max(1, int(len(word) * max_width / draw.textlength(word, font=selected_font)))
                    lines.append(word[:n])
                    word = word[n:]
                current = word
        if current:
            lines.append(current)
    return lines


def render_pages(output: Path, key: str, command: str, transcript: str,
                 exit_code: int, prompt: str) -> list[Path]:
    width, margin, size, line_height = 1800, 38, 18, 29
    selected_font = font(size)
    small_font = font(15)
    scratch = ImageDraw.Draw(Image.new("RGB", (1, 1), BG))
    content = wrap_output(transcript.rstrip() or "(aucune sortie)", selected_font,
                          scratch, width - 2 * margin)
    pages = [content[i:i + 48] for i in range(0, len(content), 48)] or [[]]
    images: list[Path] = []
    for page_no, page_lines in enumerate(pages, 1):
        shell_line = f"{prompt} {command}" if page_no == 1 else f"{prompt} [suite de la sortie]"
        footer = f"Code retour : {exit_code}" if page_no == len(pages) else "Suite page suivante"
        height = 63 + line_height + 3 + max(1, len(page_lines)) * line_height + 64
        image = Image.new("RGB", (width, height), BG)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((14, 12, width - 14, height - 12), radius=12,
                               fill=BG, outline=BORDER, width=2)
        draw.rounded_rectangle((15, 13, width - 15, 46), radius=11, fill=HEADER)
        draw.rectangle((15, 33, width - 15, 46), fill=HEADER)
        for x, color in [(36, RED), (58, BROWN), (80, GREEN)]:
            draw.ellipse((x - 6, 20, x + 6, 32), fill=color)
        y = 61
        draw.text((margin, y), shell_line, font=selected_font, fill=BLUE)
        y += line_height + 3
        for line in page_lines:
            upper = line.upper()
            color = GREEN if upper.startswith(("OK:", "PASS:", "ALL SAFE", "SUCCESS", "HTTP 200")) else TEXT
            if upper.startswith(("FAIL:", "FAILED:", "ERROR:", "TRACEBACK", "CURL:")):
                color = RED
            draw.text((margin, y), line, font=selected_font, fill=color)
            y += line_height
        draw.line((margin, y + 3, width - margin, y + 3), fill=(222, 221, 218), width=1)
        draw.text((margin, y + 13), footer, font=small_font,
                  fill=GREEN if exit_code == 0 else RED)
        image_path = output / f"{key}-{page_no:02d}.png"
        image.save(image_path, "PNG", optimize=True, dpi=(150, 150))
        images.append(image_path)
    return images


def run_command(command: list[str], cwd: Path, env: dict[str, str], timeout: int = 45) -> tuple[str, int]:
    try:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace",
                                timeout=timeout, check=False)
        return result.stdout, result.returncode
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or b""
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        return f"{output}\nCommande interrompue après timeout ({timeout}s).", 124
    except OSError as exc:
        return f"Impossible de lancer la commande : {exc}", 127


def probe_certificate(ip: str, tls_host: str) -> tuple[str, int, str]:
    """Fetch and parse only the public leaf certificate; never prints private keys."""
    connect = f"{ip}:443"
    display = (f"openssl s_client -connect {connect} -servername {tls_host} </dev/null 2>/dev/null "
               "| openssl x509 -noout -subject -issuer -dates -ext subjectAltName")
    try:
        client = subprocess.run(
            ["openssl", "s_client", "-connect", connect, "-servername", tls_host, "-showcerts"],
            input="", stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            errors="replace", timeout=15, check=False,
        )
        match = re.search(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----",
                          client.stdout, re.S)
        if not match:
            output = (client.stderr or client.stdout or "Aucun certificat présenté.").strip()
            return output, client.returncode or 1, display
        parsed = subprocess.run(
            ["openssl", "x509", "-noout", "-subject", "-issuer", "-dates", "-ext", "subjectAltName"],
            input=match.group(0), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace", timeout=10, check=False,
        )
        return parsed.stdout, parsed.returncode, display
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"Échec de l’inspection TLS : {exc}", 1, display


def detect_role(requested: str) -> str:
    if requested in ("client", "server"):
        return requested
    env_role = os.environ.get("SAE_VM_ROLE", "").lower()
    if env_role in ("client", "server"):
        return env_role
    hostname = socket.gethostname().lower()
    if "serveur" in hostname or "server" in hostname:
        return "server"
    if "client" in hostname:
        return "client"
    # Local address of the most recent two-VM screenshot set.
    try:
        out = subprocess.run(["ip", "-o", "-4", "addr", "show", "dev", "enp0s8"],
                             capture_output=True, text=True, timeout=3, check=False).stdout
        if "192.168.100.1/24" in out:
            return "server"
        if "192.168.100.2/24" in out:
            return "client"
    except (OSError, subprocess.TimeoutExpired):
        pass
    return "client"


def build_commands(role: str, server_ip: str, client_ip: str, http_host: str,
                   tls_host: str, base_url: str, python: str):
    peer_ip = client_ip if role == "server" else server_ip
    runs = [
        ("tests", "Tests Python provisioning unitaires/dry-run",
         [python, "-m", "unittest", "discover", "-s", "tests/provisioning", "-p", "test_*.py", "-v"],
         "python3 -m unittest discover -s tests/provisioning -p 'test_*.py' -v", 120),
        ("ip-a", "Configuration réseau locale complète",
         ["ip", "a"], "ip a", 15),
        ("routes", "Routes IP locales",
         ["ip", "route"], "ip route", 15),
        ("ping-peer", f"Ping de la VM pair ({peer_ip})",
         ["ping", "-c", "3", "-W", "2", peer_ip], f"ping -c 3 {peer_ip}", 15),
        ("http-home", "GET HTTP de la page d’accueil",
         ["curl", "-sS", "-o", "/dev/null", "-w", "HTTP %{http_code}\\n",
          "--connect-timeout", "5", "--max-time", "12", "--resolve", f"{http_host}:80:{server_ip}",
          f"http://{http_host}/"],
         f"curl -sS -o /dev/null -w 'HTTP %{{http_code}}\\n' --resolve {http_host}:80:{server_ip} http://{http_host}/", 18),
        ("http-api", "GET HTTP de /api/offers",
         ["curl", "-sS", "-o", "/dev/null", "-w", "HTTP %{http_code}\\n",
          "--connect-timeout", "5", "--max-time", "12", "--resolve", f"{http_host}:80:{server_ip}",
          f"http://{http_host}/api/offers"],
         f"curl -sS -o /dev/null -w 'HTTP %{{http_code}}\\n' --resolve {http_host}:80:{server_ip} http://{http_host}/api/offers", 18),
        ("https-strict", "GET HTTPS strict (validation du certificat)",
         ["curl", "-sS", "-o", "/dev/null", "-w", "HTTPS %{http_code}\\n",
          "--connect-timeout", "5", "--max-time", "12", "--resolve", f"{tls_host}:443:{server_ip}",
          f"https://{tls_host}/"],
         f"curl -sS -o /dev/null -w 'HTTPS %{{http_code}}\\n' --resolve {tls_host}:443:{server_ip} https://{tls_host}/", 18),
        ("https-diagnostic", "GET HTTPS diagnostic (-k ignore la confiance TLS)",
         ["curl", "-k", "-sS", "-o", "/dev/null", "-w", "HTTPS %{http_code}\\n",
          "--connect-timeout", "5", "--max-time", "12", "--resolve", f"{tls_host}:443:{server_ip}",
          f"https://{tls_host}/"],
         f"curl -k -sS -o /dev/null -w 'HTTPS %{{http_code}}\\n' --resolve {tls_host}:443:{server_ip} https://{tls_host}/", 18),
    ]
    if role == "server":
        runs.extend([
            ("apache-configtest", "Validation syntaxe Apache",
             ["sudo", "-n", "apache2ctl", "configtest"], "sudo -n apache2ctl configtest", 15),
            ("apache-vhosts", "VirtualHosts Apache déclarés",
             ["sudo", "-n", "apachectl", "-S"], "sudo -n apachectl -S", 15),
        ])
    cert_info, cert_status, cert_display = probe_certificate(server_ip, tls_host)
    runs.append(("tls-certificate", "Sujet, émetteur, validité et SAN du certificat présenté",
                 [], cert_display, 20, cert_info, cert_status))
    return runs


def write_markdown(manual: Path, role: str, output: Path, image_map, settings: dict) -> Path:
    lines = [
        f"# Preuves terminal — VM {role}",
        "",
        "> Les captures viennent des commandes réellement exécutées. Les commandes réseau sont des lectures/GET; `curl -k` est explicitement un diagnostic qui ignore la confiance TLS. Les fichiers de configuration sont liés aux sources du projet, pas reproduits avec `cat`.",
        "",
        f"Réseau testé : serveur `{settings['server_ip']}`, client `{settings['client_ip']}`; nom HTTP `{settings['http_host']}`, nom TLS `{settings['tls_host']}`.",
        "Ces paramètres sont remplaçables par `SAE_SERVER_IP`, `SAE_CLIENT_IP`, `SAE_HTTP_HOST` et `SAE_TLS_HOST`.",
        "",
        "## Commandes exécutées",
        "",
    ]
    for key, label, images, result in image_map:
        lines.extend([f"### {label} — code retour {result}", ""])
        for image in images:
            relative = os.path.relpath(image, manual).replace(os.sep, "/")
            lines.extend([f"![{label}](./{relative})", ""])
    lines.extend(["## Configurations du dépôt — liens directs", ""])
    for label, href in CONFIG_LINKS:
        if (manual / href).resolve().exists():
            lines.append(f"- [{label}](<{href}>)")
    lines.extend(["", "## Documents de problèmes et solutions", "",
                  "- [Connexion entre VM et Headscale/Tailscale](../../cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md)",
                  "- [Validation TLS, SNI et certificat](../../cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md)",
                  "- [Problèmes déduits des commits et corrections](./HISTORIQUE_PROBLEMES_GIT.md)", ""])
    target = manual / f"PREUVES_TERMINAL_{role}.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=["auto", "server", "client"], default="auto",
                        help="rôle de cette VM; auto détecte hostname ou IP enp0s8")
    parser.add_argument("--output", type=Path, default=None,
                        help="dossier de sortie PNG (défaut horodaté par VM)")
    args = parser.parse_args()
    if not UNIT_TESTS.is_dir():
        parser.error(f"suite provisioning introuvable : {UNIT_TESTS}")
    python = shutil.which("python3")
    if not python:
        parser.error("python3 est requis")

    role = detect_role(args.role)
    server_ip = os.environ.get("SAE_SERVER_IP", "100.64.0.4")
    client_ip = os.environ.get("SAE_CLIENT_IP", "100.64.0.3")
    http_host = os.environ.get("SAE_HTTP_HOST", "webclient.fr")
    tls_host = os.environ.get("SAE_TLS_HOST", "datamining.sae.fr")
    out = args.output or (MANUAL / "preuves-terminal" / f"{date.today().isoformat()}_{role}")
    output = out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for old in output.glob("*.png"):
        old.unlink()

    hostname = socket.gethostname()
    prompt = os.environ.get("SAE_TERMINAL_PROMPT", f"{getpass.getuser()}@{hostname}:~$")
    commands = build_commands(role, server_ip, client_ip, http_host, tls_host,
                              os.environ.get("SAE_BASE_URL", "http://dataminer.sae.fr"), python)
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    image_map = []
    for item in commands:
        key, label, command, display, timeout = item[:5]
        if key == "tls-certificate":
            transcript, code = item[5], item[6]
        else:
            print(f"Exécution réelle : {display}", flush=True)
            transcript, code = run_command(command, ROOT, env, timeout)
        pages = render_pages(output, key, display, transcript, code, prompt)
        image_map.append((key, label, pages, code))
        print(f"  {key} : code retour {code}", flush=True)
    md = write_markdown(MANUAL, role, output, image_map,
                        {"server_ip": server_ip, "client_ip": client_ip,
                         "http_host": http_host, "tls_host": tls_host})
    print(f"Markdown : {md.relative_to(ROOT)}")
    return 0 if all(result == 0 for _, _, _, result in image_map) else 1


if __name__ == "__main__":
    raise SystemExit(main())
