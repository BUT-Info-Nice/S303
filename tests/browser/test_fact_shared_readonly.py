#!/usr/bin/env python3
"""Exercise invoice GET endpoints with temporary fixture rows in the existing DB.

No schema/database is created. Fixture clients, invoice, PDF, and PHP sessions are
removed in finally; production/demo rows are never updated.
"""
from __future__ import annotations
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from http.cookiejar import CookieJar
from pathlib import Path

from test_card_isolated_db.terminal import red
ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "projet/back/public"
CONFIG = ROOT / "projet/back/config/config.php"
PDF_SERVICE = ROOT / "projet/back/app/Services/FacturePdf.php"
PASSWORD = "FACT-readonly-fixture"


def php_json(php: str, code: str, *args: str, env: dict[str, str]) -> dict:
    result = subprocess.run([php, "-r", code, *args], env=env, capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "PHP fixture helper failed")
    return json.loads(result.stdout)


def main() -> int:
    case = os.getenv("FACT_READONLY_CASE", "FACT-05")
    if case not in {"FACT-05", "FACT-06", "FACT-07", "FACT-08"}:
        print(red(f"ÉCHEC {case} — cas helper invalide", sys.stderr), file=sys.stderr)
        return 1
    php = shutil.which("php")
    if not php:
        print("PHP CLI requis; aucun test FACT en lecture seule lancé.", file=sys.stderr)
        return 2
    session_dir = tempfile.mkdtemp(prefix="sae-fact-ro-session-")
    invoice_dir = tempfile.mkdtemp(prefix="sae-fact-ro-pdf-")
    env = {**os.environ, "INVOICE_DIR": invoice_dir, "APP_DEBUG": "0"}
    fixture: dict = {}
    server = None
    test_result = 1
    try:
        setup = r'''require $argv[1]; require $argv[2];
$pdo = new PDO('mysql:host='.DB_HOST.';port='.DB_PORT.';dbname='.DB_NAME.';charset=utf8mb4', DB_USER, DB_PASS, [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$pdo->beginTransaction();
try {
  $suffix = bin2hex(random_bytes(6)); $password = password_hash('FACT-readonly-fixture', PASSWORD_DEFAULT);
  $emails = ['fact-ro-a-'.$suffix.'@example.invalid', 'fact-ro-b-'.$suffix.'@example.invalid']; $ids=[];
  foreach ($emails as $i=>$email) { $q=$pdo->prepare('INSERT INTO clients (nom,email,mot_de_passe,telephone,est_actif) VALUES (?,?,?,?,1)'); $q->execute(['FACT lecture seule '.($i?'B':'A'),$email,$password,'0600000000']); $ids[]=(int)$pdo->lastInsertId(); }
  $numero='F-TEST-'.$suffix;
  $q=$pdo->prepare('INSERT INTO factures (client_id,numero,montant_ht,montant_ttc,type,statut,date_emission,echeance,pdf_path) VALUES (?,?,10.00,12.00,\'ponctuelle\',\'payee\',CURDATE(),DATE_ADD(CURDATE(),INTERVAL 30 DAY),NULL)');
  $q->execute([$ids[0],$numero]); $invoiceId=(int)$pdo->lastInsertId();
  $invoice=['id'=>$invoiceId,'numero'=>$numero,'client_id'=>$ids[0],'statut'=>'payee','date_emission'=>date('Y-m-d'),'echeance'=>date('Y-m-d',strtotime('+30 days')),'montant_ht'=>10.00,'montant_ttc'=>12.00];
  $client=['nom'=>'FACT lecture seule A','email'=>$emails[0]];
  $path=(new FacturePdf())->generer($invoice,$client,[['description'=>'Service test','qte'=>1,'prix_ht'=>10.00,'total_ht'=>10.00]]);
  $q=$pdo->prepare('UPDATE factures SET pdf_path=? WHERE id=?'); $q->execute([$path,$invoiceId]);
  $pdo->commit(); echo json_encode(['client_a_id'=>$ids[0],'client_b_id'=>$ids[1],'email_a'=>$emails[0],'email_b'=>$emails[1],'invoice_id'=>$invoiceId,'invoice_path'=>$path]);
} catch (Throwable $e) { if ($pdo->inTransaction()) $pdo->rollBack(); throw $e; }'''
        fixture = php_json(php, setup, str(CONFIG), str(PDF_SERVICE), env=env)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]
        server_env = {**env, "RATE_LIMIT_DIR": str(Path(session_dir) / "rate-limits")}
        server = subprocess.Popen([php, "-d", f"session.save_path={session_dir}", "-S", f"127.0.0.1:{port}", "-t", str(PUBLIC), str(PUBLIC / "index.php")], cwd=ROOT / "projet/back", env=server_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{port}"
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if server.poll() is not None: raise RuntimeError("PHP API local arrêté avant les contrôles.")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=.2): break
            except OSError: time.sleep(.1)
        else: raise RuntimeError("API PHP locale indisponible.")

        def new_client(email: str):
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
            def call(method: str, path: str, payload=None):
                headers = {"Accept":"application/json"}
                data = None
                if method in {"POST", "PUT", "DELETE"}:
                    with opener.open(urllib.request.Request(base+"/api/csrf",headers=headers),timeout=5) as r: token=json.loads(r.read())["csrfToken"]
                    headers["X-CSRF-Token"] = token
                    data=json.dumps(payload or {}).encode(); headers["Content-Type"]="application/json"
                req=urllib.request.Request(base+path,data=data,headers=headers,method=method)
                try:
                    with opener.open(req,timeout=8) as r: return r.status,r.headers,r.read()
                except urllib.error.HTTPError as e: return e.code,e.headers,e.read()
            status, _, body = call("POST","/api/auth/login",{"email":email,"password":PASSWORD})
            if status != 200: raise RuntimeError(f"Connexion fixture impossible: HTTP {status} {body[:200]!r}")
            return call

        a = new_client(fixture["email_a"]); b = new_client(fixture["email_b"])
        invoice_id = int(fixture["invoice_id"])
        if case == "FACT-05":
            status, _, body = a("GET","/api/invoices")
            payload=json.loads(body); rows=payload.get("invoices",[])
            if status != 200 or not any(int(row.get("id",0))==invoice_id and int(row.get("client_id",0))==int(fixture["client_a_id"]) for row in rows):
                raise RuntimeError(f"Liste réelle sans fixture attendue: HTTP {status}, {payload}")
        elif case == "FACT-06":
            status, _, body = a("GET",f"/api/invoices/{invoice_id}")
            invoice=json.loads(body).get("invoice",{})
            required={"id","client_id","numero","montant_ht","montant_ttc","type","statut","date_emission","echeance"}
            if status != 200 or not required.issubset(invoice) or int(invoice.get("client_id",0)) != int(fixture["client_a_id"]):
                raise RuntimeError(f"Détail réel incomplet: HTTP {status}, {invoice}")
        elif case == "FACT-07":
            status, _, body = b("GET",f"/api/invoices/{invoice_id}")
            if status != 404: raise RuntimeError(f"IDOR: Client B attend HTTP 404, reçu {status}: {body[:200]!r}")
        else:
            status, headers, body = a("GET",f"/api/invoices/{invoice_id}/pdf")
            if status != 200 or not headers.get("Content-Type","").startswith("application/pdf") or not body.startswith(b"%PDF"):
                raise RuntimeError(f"PDF réel invalide: HTTP {status}, type={headers.get('Content-Type')}, signature={body[:10]!r}")
            if not Path(fixture["invoice_path"]).is_file(): raise RuntimeError("Le PDF fixture a disparu avant le téléchargement.")
        print(f"OK  {case} — endpoint réel vérifié avec fixture temporaire; aucune base recréée, lignes supprimées ensuite")
        test_result = 0
    except Exception as error:
        print(red(f"ÉCHEC {case} — {error}", sys.stderr), file=sys.stderr)
        test_result = 1
    finally:
        if server is not None:
            server.terminate()
            try: server.wait(timeout=3)
            except subprocess.TimeoutExpired: server.kill(); server.wait(timeout=3)
        if fixture:
            cleanup = r'''require $argv[1]; $ids=json_decode($argv[2],true); $pdo=new PDO('mysql:host='.DB_HOST.';port='.DB_PORT.';dbname='.DB_NAME.';charset=utf8mb4',DB_USER,DB_PASS,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]); $q=$pdo->prepare('DELETE FROM clients WHERE id IN (?,?)'); $q->execute([(int)$ids[0],(int)$ids[1]]); echo json_encode(['ok'=>true]);'''
            try:
                php_json(php, cleanup, str(CONFIG), json.dumps([fixture["client_a_id"],fixture["client_b_id"]]), env=env)
            except Exception as error:
                print(f"ERREUR — suppression des clients fixture impossible: {error}", file=sys.stderr)
                test_result = 1
        shutil.rmtree(invoice_dir, ignore_errors=True)
        shutil.rmtree(session_dir, ignore_errors=True)
    return test_result

if __name__ == "__main__":
    raise SystemExit(main())
