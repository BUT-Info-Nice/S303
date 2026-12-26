"""Browser-level ADMIN checks: real UI gestures, isolated deterministic API fixture."""
from __future__ import annotations
import json, sys, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
BROWSER_DIR=Path(__file__).resolve().parents[1]
if str(BROWSER_DIR) not in sys.path: sys.path.insert(0,str(BROWSER_DIR))
from test_card_isolated_db.terminal import orange,red
ROOT=Path(__file__).resolve().parents[3]; FRONT=ROOT/'projet/front'; TOKEN='admin-fixture-token'
INVOICE={'id':9182,'numero':'F-2026-9182','client_nom':'Client Test','client_email':'client@example.invalid','date_emission':'2026-12-20','echeance':'2027-01-19','montant_ht':'10.00','montant_ttc':'12.00','statut':'impayee','rappel_count':0}
CLIENT={'id':71,'nom':'Client Test','email':'client@example.invalid','telephone':'0601020304','est_actif':1,'factures_impayees':1,'montant_impaye':'12.00'}
SERVICE={'id':81,'client_id':71,'client_nom':'Client Test','client_email':CLIENT['email'],'offre_id':'hw-s','offre_type':'espace','nom':'Site de test','statut':'actif'}
OFFER={'id':'hw-s','type':'espace','nom':'HW-S','description':'Espace test','prix_ht':'5.00','periode':'mensuel','espace_mo':10,'courriels':3,'bases':0,'cpus':None,'ram_go':None,'stockage_go':None,'actif':1,'featured':0}
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(FRONT),**kw)
 def log_message(self,*_):pass
class MissingFeature(Exception):pass
def check(ok,msg):
 if not ok:raise AssertionError(msg)
def run(case):
 try: from playwright.sync_api import Route,sync_playwright
 except ImportError: print('Playwright requis : pip install playwright && python -m playwright install chromium',file=sys.stderr);return 2
 calls=[]; server=ThreadingHTTPServer(('127.0.0.1',0),Handler); thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(headless=True);page=browser.new_page(viewport={'width':1365,'height':900});page.on('dialog',lambda d:d.accept())
   def mock(route):
    req=route.request;path=urlsplit(req.url).path
    if not path.startswith('/api/'):route.continue_();return
    try:payload=req.post_data_json or {}
    except Exception:payload={}
    auth=req.headers.get('authorization','');query=urlsplit(req.url).query;logged_path=path+('?' + query if query else '');calls.append((req.method,logged_path,payload,auth))
    if path.startswith('/api/admin/') and auth!='Bearer '+TOKEN:
     route.fulfill(status=403,content_type='application/json',body='{"error":"Accès administrateur refusé."}');return
    data=None;status=200
    if path=='/api/admin/overview':data={'revenue':{'month':120.0,'year':1440.0},'counts':{'clients':1,'services':1,'invoices':1},'clients_at_risk':[CLIENT],'unpaid_aging':[{'tranche':'0-30','nombre':1,'montant':'12.00'}],'database':{'name':'fixture','status':'connected'}}
    elif path=='/api/admin/clients':data={'clients':[CLIENT]}
    elif path.endswith('/status') and '/clients/' in path:data={'client_id':71,'est_actif':payload.get('est_actif')}
    elif path=='/api/admin/clients/71' and req.method=='DELETE':data={'deleted':True,'client_id':71}
    elif path=='/api/admin/services':data={'services':[SERVICE]}
    elif path.endswith('/status') and '/services/' in path:data={'service_id':81,'statut':payload.get('statut')}
    elif path=='/api/admin/offers':
     if req.method=='GET':data={'offers':[OFFER]}
     else:status=201;data={'offer':dict(payload,actif=1)}
    elif path.endswith('/status') and '/offers/' in path:data={'id':'hw-s','actif':payload.get('actif')}
    elif path.startswith('/api/admin/offers/') and req.method=='POST':data={'offer':dict(payload,id='hw-s')}
    elif path=='/api/admin/payments':
     status_filter=req.url.split('statut=',1)[1] if 'statut=' in req.url else ''
     rows=[INVOICE] if not status_filter or INVOICE['statut']==status_filter else []
     data={'payments':rows,'status_filter':status_filter}
    elif path=='/api/admin/notifications':status=201;data={'notification':{'id':91,'status':'unread','delivery':'in_app','recipient':CLIENT['email']},'message':'Notification ajoutée au centre client; aucun courriel envoyé.'}
    elif path=='/api/admin/campaigns/block':status=201;data={'campaign_id':payload.get('campaign_id'),'status':'blocked','message':'Blocage enregistré localement; aucune passerelle de mailing de masse n’est connectée.'}
    elif path=='/api/admin/databases':data={'connection':{'database':'fixture','status':'connected','server_version':'MariaDB test','driver':'mysql'},'schema_tables':[{'table_name':'clients','table_rows':1}],'logical_database_services':[{'service_id':81,'client_id':71,'client_nom':'Client Test','client_email':CLIENT['email'],'offre_id':'sgbd-msql','offre_nom':'SGBD-MSQL','service_name':'Base MySQL de test','statut':'actif','sgbd':'mysql','nom_base':'sae_c71_s81','provisionnable':True},{'service_id':82,'client_id':71,'client_nom':'Client Test','client_email':CLIENT['email'],'offre_id':'sgbd-pgsql','offre_nom':'SGBD-PGSQL','service_name':'Base PostgreSQL de test','statut':'en_attente','sgbd':'pgsql','nom_base':'sae_c71_s82','provisionnable':True}],'sgbd_offers':['sgbd-msql','sgbd-pgsql'],'sgbd_provisioning':{'mysql':True,'pgsql':True},'physical_client_databases_supported':False}
    elif path=='/api/admin/audit':data={'events':[{'id':1,'actor':'admin test','action':'client_blocked','entity':'client','entity_id':'71','details':'{}','created_at':'2026-12-20 12:00:00'}]}
    elif path=='/api/admin/invoices' and req.method=='GET':data={'invoices':[INVOICE]}
    elif path.endswith('/credits'):status=201;data={'credit':{'id':41,'facture_id':9182,'numero':'A-2026-0041','montant_ht':'5.00','montant_ttc':payload.get('montant_ttc'),'motif':payload.get('motif')}}
    else:status=404;data={'error':'Route fixture admin inconnue.'}
    route.fulfill(status=status,content_type='application/json',body=json.dumps(data))
   page.route('**/api/**',mock);page.goto(base+'/admin/index.html',wait_until='domcontentloaded')
   if case=='ADMIN-02':
    page.get_by_label('Jeton administrateur').fill('client-fixture-token');page.get_by_role('button',name='Ouvrir la console').click();page.get_by_text('Accès administrateur refusé.').wait_for(timeout=5000);check(page.locator('#admin-content').is_hidden(),'console visible après refus');check(any(c[1]=='/api/admin/overview' and c[3]=='Bearer client-fixture-token' for c in calls),'jeton non-admin absent de la requête')
   else:
    page.get_by_label('Jeton administrateur').fill(TOKEN);page.get_by_role('button',name='Ouvrir la console').click();page.get_by_role('heading',name='Console de gestion').wait_for(timeout=5000);page.get_by_text('CA du mois').wait_for(timeout=5000)
    if case=='ADMIN-01':check(any(c[1]=='/api/admin/overview' and c[3]=='Bearer '+TOKEN for c in calls),'auth bearer admin absente')
    elif case=='ADMIN-03':check('120,00' in page.locator('#overview-cards').inner_text(),'CA mensuel incorrect')
    elif case=='ADMIN-04':check('1\u202f440,00' in page.locator('#overview-cards').inner_text() or '1 440,00' in page.locator('#overview-cards').inner_text(),'CA annuel incorrect')
    elif case=='ADMIN-05':check('0-30 jours' in page.locator('#aging-summary').inner_text(),'tranche d’impayé absente')
    elif case=='ADMIN-06':check('Client Test' in page.locator('#risk-clients').inner_text(),'client en rouge absent')
    elif case=='ADMIN-07':
     row=page.locator('#clients-body tr').filter(has_text='Client Test');row.get_by_role('button',name='Bloquer').click();check(any(c[1]=='/api/admin/clients/71/status' and c[2].get('est_actif')==0 for c in calls),'action de blocage client absente')
    elif case=='ADMIN-08':
     row=page.locator('#services-body tr').filter(has_text='Site de test');row.get_by_role('button',name='Suspendre').click();check(any(c[1]=='/api/admin/services/81/status' and c[2].get('statut')=='suspendu' for c in calls),'suspension ciblée absente')
    elif case=='ADMIN-09':
     row=page.locator('#clients-body tr').filter(has_text='Client Test');row.get_by_role('button',name='Supprimer…').click();check(any(c[0]=='DELETE' and c[1]=='/api/admin/clients/71' for c in calls),'suppression confirmée non transmise')
    elif case=='ADMIN-10':
     page.locator('#offer-id').fill('new-plan');page.locator('#offer-name').fill('Offre nouvelle');page.locator('#offer-price').fill('19.99');page.locator('#offer-form button[type=submit]').click();check(any(c[0]=='POST' and c[1]=='/api/admin/offers' and c[2].get('id')=='new-plan' for c in calls),'création d’offre absente')
    elif case=='ADMIN-11':
     with page.expect_response(lambda r:'/api/admin/payments?statut=impayee' in r.url):page.locator('#payment-filter').select_option('impayee')
     check(any(c[1]=='/api/admin/payments?statut=impayee' for c in calls),'filtre des paiements absent');check('F-2026-9182' in page.locator('#payments-body').inner_text(),'facture filtrée absente')
    elif case=='ADMIN-12':
     page.get_by_role('link',name='Avoirs',exact=True).click();page.get_by_role('link',name='Ouvrir la gestion des factures et avoirs',exact=True).click();page.get_by_label('Jeton administrateur').fill(TOKEN);page.get_by_role('button',name='Charger les factures').click();page.get_by_text('F-2026-9182').wait_for(timeout=5000);page.get_by_label('Montant TTC de l’avoir').fill('6.00');page.get_by_label('Motif de l’avoir').fill('Ajustement de test');page.get_by_role('button',name='Émettre un avoir').click();check(any(c[0]=='POST' and c[1].endswith('/credits') for c in calls),'émission d’avoir absente')
    elif case=='ADMIN-13':
     page.locator('#notification-message').fill('Information sur votre service.');page.locator('#notification-form button[type=submit]').click();page.get_by_text('centre client').wait_for(timeout=5000);check(any(c[1]=='/api/admin/notifications' for c in calls),'notification non enregistrée')
    elif case=='ADMIN-14':
     page.locator('#campaign-id').fill('campaign-test-01');page.locator('#campaign-reason').fill('Activité suspecte');page.locator('#campaign-form button[type=submit]').click();page.get_by_text('Blocage enregistré localement').wait_for(timeout=5000);check(any(c[1]=='/api/admin/campaigns/block' for c in calls),'blocage campagne non transmis')
    elif case=='ADMIN-15':
     status_text=page.locator('#database-status').inner_text();logical_text=page.locator('#database-logical').inner_text()
     check('MariaDB test' in status_text and 'clients' in status_text,'supervision ne reflète pas la réponse')
     check('PostgreSQL provisionné' in status_text and 'MySQL provisionné' in status_text,'capacité de provisionnement par moteur absente de la supervision')
     check('SGBD-MSQL' in logical_text and 'SGBD-PGSQL' in logical_text,'moteur SGBD absent du tableau des bases logiques')
     check('sae_c71_s81' in logical_text and 'sae_c71_s82' in logical_text,'nom de base absent du tableau des bases logiques')
    elif case=='ADMIN-16':check('client_blocked' in page.locator('#audit-body').inner_text(),'entrée audit absente')
   browser.close()
  print(f'OK  {case} — interaction navigateur par saisie/clics, API simulée isolément, aucune base ou notification réelle modifiée');return 0
 except KeyboardInterrupt:print(f'INTERRUPTION {case} — arrêt demandé.',file=sys.stderr);return 130
 except Exception as e:print(red(f'ÉCHEC {case} — {type(e).__name__}: {e}',sys.stderr),file=sys.stderr);return 1
 finally:server.shutdown();server.server_close();thread.join(timeout=2)
