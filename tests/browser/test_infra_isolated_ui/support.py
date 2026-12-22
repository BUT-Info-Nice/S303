"""Adapter to the repository's existing, read-only server integration suite.

Do not replace this with a mock: test-suite-server.sh exercises the installed
Apache/BIND/MariaDB/Postfix/Dovecot/SSH/backup configuration on the target host.
"""
from __future__ import annotations
import os, re, shutil, subprocess, sys
from pathlib import Path
BROWSER_DIR=Path(__file__).resolve().parents[1]
if str(BROWSER_DIR) not in sys.path:sys.path.insert(0,str(BROWSER_DIR))
from test_card_isolated_db.terminal import orange,red
ROOT=Path(__file__).resolve().parents[3]
SERVER_SUITE=ROOT/'cahier-des-charges/scripts/test-suite-server.sh'
VERIFY=ROOT/'verif_server.sh'

CASE_SCOPE={
 1:'Provisionner.php / présence de l’application; le script shell ne passe aucune commande de création de compte client.',
 2:'sshd, configuration SSH et ports; aucune connexion SFTP utilisateur ni dépôt de fichier n’est simulé.',
 3:'présence/configuration des quotas; aucun remplissage de disque n’est effectué.',
 4:'activation Apache de phpMyAdmin; aucune authentification réelle n’est tentée.',
 5:'contrôles MariaDB en lecture seule; aucun accès croisé destructif n’est tenté.',
 6:'configuration Apache et VirtualHost; aucune commande n’écrit ni ne recharge un vhost client.',
 7:'DNS local et URL API en GET; aucune zone ni entrée DNS n’est créée.',
 8:'configuration et validation BIND; aucun changement de zone/DNSSEC n’est effectué.',
 9:'configuration Postfix/Dovecot et ports; aucune boîte n’est créée.',
 10:'configuration SMTP/TLS sans envoi; aucun courriel n’est envoyé.',
 11:'limite SMTP configurée; aucun message de 5 Mo n’est soumis.',
 12:'quota Dovecot déclaré; aucune boîte n’est remplie.',
 13:'contrôle de configuration mailing uniquement; aucun lot n’est envoyé.',
 14:'présence du cron/script rsync; aucune sauvegarde n’est lancée.',
 15:'règle de rétention configurée; aucune archive n’est supprimée.',
 16:'aucune restauration n’est exécutée par cette suite en lecture seule.',
 17:'aucune session client ni restauration de backup n’est initiée.',
 18:'vérification de configuration des services; aucun service client n’est suspendu/réactivé.',
 19:'état et configuration des services; les journaux applicatifs ne sont pas altérés.',
 20:'sshd -t et configuration SSH; aucune tentative d’authentification distante n’est faite.'
}

def _env():
    env=os.environ.copy()
    # Respect explicit overrides; otherwise use the known server layout.
    env.setdefault('SAE_SERVER_ROOT','/var/www/sae')
    env.setdefault('SAE_BACK_DIR','/var/www/sae/back')
    env.setdefault('SAE_FRONT_DIR','/var/www/sae/front')
    env.setdefault('SAE_TEST_BACK_DIR',str(ROOT/'projet/back'))
    return env

def _color_output(output:str)->None:
    ansi=re.compile(r'\x1b\[[0-9;]*m')
    for line in output.splitlines():
        plain=ansi.sub('',line)
        if '[ÉCHEC]' in plain or 'Résumé suite système:' in plain and re.search(r'\b[1-9][0-9]* échec',plain):
            print(red(line,sys.stdout))
        elif '[ATTENTION]' in plain or '[WARN]' in plain:
            print(orange(line,sys.stdout))
        else:print(line)

def run_selected(cases:list[str])->int:
    if not SERVER_SUITE.is_file() or not VERIFY.is_file():
        print(red('ERREUR — suite Bash serveur ou verif_server.sh introuvable.',sys.stderr),file=sys.stderr);return 2
    print('=== Contrôle serveur INFRA via la suite Bash existante (lecture seule) ===')
    print('Le diagnostic s’exécute une seule fois pour les cas sélectionnés; il ne crée/recrée aucune base, ne modifie aucune configuration et n’envoie aucun courriel.')
    env=_env()
    command=['bash',str(SERVER_SUITE),str(VERIFY)]
    # Use sudo only when needed, non-interactively to avoid hanging test runners.
    if os.geteuid()!=0 and shutil.which('sudo') and env.get('INFRA_SUDO','1')!='0':
        passthrough=('SAE_SERVER_ROOT','SAE_BACK_DIR','SAE_FRONT_DIR','SAE_TEST_BACK_DIR','SAE_API_URL','DB_NAME')
        command=['sudo','-n','env',*[f'{key}={env[key]}' for key in passthrough if key in env],*command]
    try:
        result=subprocess.run(command,cwd=ROOT,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=int(env.get('INFRA_SUITE_TIMEOUT','900')),check=False)
    except subprocess.TimeoutExpired as e:
        _color_output((e.stdout or '').decode() if isinstance(e.stdout,bytes) else (e.stdout or ''))
        print(red('ÉCHEC — la suite Bash serveur a dépassé le délai INFRA_SUITE_TIMEOUT.',sys.stderr),file=sys.stderr);return 1
    except OSError as e:
        print(red(f'ÉCHEC — impossible de lancer la suite Bash : {e}',sys.stderr),file=sys.stderr);return 1
    _color_output(result.stdout or '')
    for case in cases:
        n=int(case.split('-')[1]);print(f'{case} — diagnostic commun exécuté; périmètre couvert: {CASE_SCOPE[n]}')
    if result.returncode:
        print(red(f'ÉCHEC — suite Bash serveur terminée avec le code {result.returncode}.',sys.stdout));return 1
    print('OK — suite Bash serveur terminée sans échec bloquant. Les scénarios d’écriture/infrastructure explicitement exclus ci-dessus ne sont pas déclarés réussis.')
    return 0

def run(case:str)->int:
    return run_selected([case])
