<?php
/** Protected administrative reporting and management endpoints. */
class AdminManagementController extends Controller
{
    private function gate(Request $request): void { AdminAccess::require($request); }
    private function db(): PDO { return Database::instance(); }
    private function audit(string $action, string $entity, ?string $id = null, array $details = []): void
    {
        $q = $this->db()->prepare('INSERT INTO admin_audit_log (actor, action, entity, entity_id, details) VALUES (?, ?, ?, ?, ?)');
        $q->execute([getenv('FACTURE_ADMIN_ACTOR') ?: 'admin-token', $action, $entity, $id, json_encode($details, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR)]);
    }
    private function jsonRows(string $sql, array $params = []): array
    {
        $q=$this->db()->prepare($sql); $q->execute($params); return $q->fetchAll(PDO::FETCH_ASSOC);
    }
    public function overview(Request $request, array $params): void
    {
        $this->gate($request); $db=$this->db(); $dialect=Database::dialect();
        // Bornes du mois et année : expressions fournies par le dialecte actif.
        [$monthStart,$nextMonthStart]=$dialect->monthBounds('date_emission');
        $month=$db->query("SELECT COALESCE(SUM(montant_ttc),0) FROM factures WHERE statut='payee' AND date_emission >= $monthStart AND date_emission < $nextMonthStart")->fetchColumn();
        $year=$db->query("SELECT COALESCE(SUM(montant_ttc),0) FROM factures WHERE statut='payee' AND " . $dialect->yearExpr('date_emission') . " = " . $dialect->yearExpr('CURRENT_DATE') . ")")->fetchColumn();
        $age=$dialect->daysBetween('CURRENT_DATE','echeance');
        $aging=$db->query("SELECT CASE WHEN $age<=30 THEN '0-30' WHEN $age<=60 THEN '31-60' ELSE '60+' END tranche, COUNT(*) nombre, COALESCE(SUM(montant_ttc),0) montant FROM factures WHERE statut='impayee' GROUP BY tranche")->fetchAll(PDO::FETCH_ASSOC);
        $dbName=(string)$db->query($dialect->currentDatabaseSql())->fetchColumn();
        $this->json(['revenue'=>['month'=>(float)$month,'year'=>(float)$year], 'unpaid_aging'=>$aging,
            'clients_at_risk'=>$this->jsonRows("SELECT c.id,c.nom,c.email,c.est_actif,COUNT(f.id) factures_impayees,COALESCE(SUM(f.montant_ttc),0) montant_impaye FROM clients c JOIN factures f ON f.client_id=c.id AND f.statut='impayee' GROUP BY c.id ORDER BY montant_impaye DESC"),
            'counts'=>['clients'=>(int)$db->query('SELECT COUNT(*) FROM clients')->fetchColumn(),'services'=>(int)$db->query('SELECT COUNT(*) FROM services')->fetchColumn(),'invoices'=>(int)$db->query('SELECT COUNT(*) FROM factures')->fetchColumn() ],
            'database'=>['name'=>$dbName,'status'=>'connected','server_version'=>$db->getAttribute(PDO::ATTR_SERVER_VERSION),'physical_client_databases'=>false]]);
    }
    public function clients(Request $request, array $params): void
    {
        $this->gate($request);
        $this->json(['clients'=>$this->jsonRows("SELECT c.id,c.nom,c.email,c.telephone,c.adresse,c.est_actif,c.created_at,COUNT(DISTINCT CASE WHEN f.statut='impayee' THEN f.id END) factures_impayees,COALESCE(SUM(CASE WHEN f.statut='impayee' THEN f.montant_ttc ELSE 0 END),0) montant_impaye FROM clients c LEFT JOIN factures f ON f.client_id=c.id GROUP BY c.id ORDER BY c.id DESC")]);
    }
    public function clientStatus(Request $request, array $params): void
    {
        $this->gate($request); $id=(int)($params['id']??0); $active=(int)$request->input('est_actif',-1);
        if(!in_array($active,[0,1],true)) $this->error('État client invalide.',422);
        $q=$this->db()->prepare('UPDATE clients SET est_actif=? WHERE id=?'); $q->execute([$active,$id]);
        if(!$q->rowCount()) { if(!(new Client())->find($id)) $this->error('Client introuvable.',404); }
        $this->audit($active?'client_unblocked':'client_blocked','client',(string)$id);
        $this->json(['client_id'=>$id,'est_actif'=>$active]);
    }
    public function deleteClient(Request $request, array $params): void
    {
        $this->gate($request); $id=(int)($params['id']??0); $q=$this->db()->prepare('SELECT id FROM clients WHERE id=?'); $q->execute([$id]);
        if(!$q->fetch()) $this->error('Client introuvable.',404);
        $this->db()->beginTransaction(); try { $d=$this->db()->prepare('DELETE FROM clients WHERE id=?'); $d->execute([$id]); $this->audit('client_deleted','client',(string)$id); $this->db()->commit(); }
        catch(Throwable $e){if($this->db()->inTransaction())$this->db()->rollBack();throw $e;}
        $this->json(['deleted'=>true,'client_id'=>$id]);
    }
    public function services(Request $request, array $params): void
    {
        $this->gate($request); $this->json(['services'=>$this->jsonRows('SELECT s.id,s.client_id,c.nom client_nom,c.email client_email,s.offre_id,o.type offre_type,s.nom,s.statut,s.renouvellement FROM services s JOIN clients c ON c.id=s.client_id LEFT JOIN offres o ON o.id=s.offre_id ORDER BY s.id DESC')]);
    }
    public function serviceStatus(Request $request, array $params): void
    {
        $this->gate($request); $status=(string)$request->input('statut',''); if(!in_array($status,['actif','suspendu'],true))$this->error('Statut de service invalide.',422);
        $id=(int)($params['id']??0);
        $q=$this->db()->prepare('SELECT id, client_id, ressource FROM services WHERE id=?'); $q->execute([$id]); $service=$q->fetch();
        if(!$service)$this->error('Service introuvable.',404);
        // Le système d'abord : marquer « suspendu » un site qui reste servi serait
        // exactement l'écart constaté (colonne à jour, service toujours en ligne).
        $this->applyServiceState($service, $status);
        $u=$this->db()->prepare('UPDATE services SET statut=? WHERE id=?'); $u->execute([$status,$id]);
        $this->audit($status==='suspendu'?'service_suspended':'service_reactivated','service',(string)$id);
        $this->json(['service_id'=>$id,'statut'=>$status]);
    }

    /**
     * Applique l'état du service au système avant d'écrire en base.
     *
     * `ServiceState` ne fait rien en simulation ni pour un service jamais
     * provisionné ; en mode système il passe par le helper root. Si le helper
     * refuse, l'API répond 502 et le statut reste inchangé — l'administrateur ne
     * voit jamais « suspendu » pour un site encore en ligne.
     */
    private function applyServiceState(array $service, string $status): void
    {
        try {
            ServiceState::apply($service, $status);
        } catch (RuntimeException $error) {
            error_log('[provisioning] suspension refusée: ' . $error->getMessage());
            $this->error("La modification du service a échoué côté serveur; le statut n'a pas été changé.", 502);
        }
    }
    public function offers(Request $request, array $params): void
    {
        $this->gate($request); $this->json(['offers'=>$this->jsonRows('SELECT * FROM offres ORDER BY type,prix_ht')]);
    }
    public function createOffer(Request $request, array $params): void
    {
        $this->gate($request); $data=$this->offerInput($request); $q=$this->db()->prepare('INSERT INTO offres (id,type,nom,description,prix_ht,periode,espace_mo,courriels,bases,cpus,ram_go,stockage_go,featured,actif) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,1)');
        try{$q->execute([$data['id'],$data['type'],$data['nom'],$data['description'],$data['prix_ht'],$data['periode'],$data['espace_mo'],$data['courriels'],$data['bases'],$data['cpus'],$data['ram_go'],$data['stockage_go'],$data['featured']]);}catch(PDOException $e){if((string)$e->getCode()==='23000')$this->error('Identifiant d’offre déjà utilisé.',409);throw $e;}
        $this->audit('offer_created','offer',$data['id']); $this->json(['offer'=>$data+['actif'=>1]],201);
    }
    public function updateOffer(Request $request, array $params): void
    {
        $this->gate($request); $data=$this->offerInput($request,false); $id=(string)($params['id']??'');
        $q=$this->db()->prepare('UPDATE offres SET type=?,nom=?,description=?,prix_ht=?,periode=?,espace_mo=?,courriels=?,bases=?,cpus=?,ram_go=?,stockage_go=?,featured=? WHERE id=?');
        $q->execute([$data['type'],$data['nom'],$data['description'],$data['prix_ht'],$data['periode'],$data['espace_mo'],$data['courriels'],$data['bases'],$data['cpus'],$data['ram_go'],$data['stockage_go'],$data['featured'],$id]);
        if(!$q->rowCount()){$c=$this->db()->prepare('SELECT id FROM offres WHERE id=?');$c->execute([$id]);if(!$c->fetch())$this->error('Offre introuvable.',404);}
        $this->audit('offer_updated','offer',$id); $this->json(['offer'=>['id'=>$id]+$data]);
    }
    public function offerActive(Request $request, array $params): void
    {
        $this->gate($request); $active=(int)$request->input('actif',-1);if(!in_array($active,[0,1],true))$this->error('État d’offre invalide.',422);
        $id=(string)($params['id']??'');$q=$this->db()->prepare('UPDATE offres SET actif=? WHERE id=?');$q->execute([$active,$id]);
        if(!$q->rowCount()){$c=$this->db()->prepare('SELECT id FROM offres WHERE id=?');$c->execute([$id]);if(!$c->fetch())$this->error('Offre introuvable.',404);}
        $this->audit($active?'offer_activated':'offer_deactivated','offer',$id);$this->json(['id'=>$id,'actif'=>$active]);
    }
    private function offerInput(Request $r, bool $includeId=true): array
    {
        $id=trim((string)$r->input('id',''));$type=(string)$r->input('type','');$nom=trim((string)$r->input('nom',''));$desc=trim((string)$r->input('description',''));$price=filter_var($r->input('prix_ht'),FILTER_VALIDATE_FLOAT);$period=(string)$r->input('periode','');
        if(($includeId&&(!preg_match('/^[a-z0-9][a-z0-9-]{1,29}$/',$id)))||!in_array($type,['espace','serveur','base','domaine','mail'],true)||$nom===''||strlen($nom)>240||!in_array($period,['mensuel','annuel'],true)||$price===false||$price<0||strlen($desc)>5000)$this->error('Données d’offre invalides.',422);
        $integer=fn($k)=>($v=$r->input($k,0))===null?null:(filter_var($v,FILTER_VALIDATE_INT)!==false&&$v>=0?(int)$v:null);
        $values=['type'=>$type,'nom'=>$nom,'description'=>$desc,'prix_ht'=>round((float)$price,2),'periode'=>$period,'espace_mo'=>$integer('espace_mo'),'courriels'=>$integer('courriels'),'bases'=>$integer('bases'),'cpus'=>$integer('cpus'),'ram_go'=>$integer('ram_go'),'stockage_go'=>$integer('stockage_go'),'featured'=>(int)(bool)$r->input('featured',false)];
        if(in_array(null,[$values['espace_mo'],$values['courriels'],$values['bases']],true))$this->error('Quotas invalides.',422);
        if($includeId)$values=['id'=>$id]+$values;return $values;
    }
    public function payments(Request $request, array $params): void
    {
        $this->gate($request);$status=(string)$request->input('statut','');$allowed=['','payee','impayee','en_attente'];if(!in_array($status,$allowed,true))$this->error('Filtre de statut invalide.',422);
        $sql='SELECT f.id,f.numero,f.client_id,c.nom client_nom,c.email client_email,f.montant_ht,f.montant_ttc,f.statut,f.date_emission,f.echeance,f.type FROM factures f JOIN clients c ON c.id=f.client_id';$rows=$this->jsonRows($sql.($status!==''?' WHERE f.statut=?':'').' ORDER BY f.date_emission DESC,f.id DESC',$status!==''?[$status]:[]);
        $this->json(['payments'=>$rows,'status_filter'=>$status]);
    }
    public function notify(Request $request, array $params): void
    {
        $this->gate($request);$id=(int)$request->input('client_id',0);$message=trim((string)$request->input('message',''));
        $q=$this->db()->prepare('SELECT id,email,nom FROM clients WHERE id=?');$q->execute([$id]);$client=$q->fetch(PDO::FETCH_ASSOC);if(!$client)$this->error('Client introuvable.',404);
        $messageLength = preg_match_all('/./us', $message);
        if ($message === '' || $messageLength === false || $messageLength > 2000) $this->error('Message invalide (1 à 2000 caractères).', 422);
        // Identifiant généré : RETURNING en PostgreSQL, lastInsertId() en MySQL.
        $returning=Database::dialect()->supportsReturning();
        $insert=$this->db()->prepare('INSERT INTO client_notifications (client_id,title,message) VALUES (?,?,?)'.($returning?' RETURNING id':''));
        $insert->execute([$id, 'Message de l’administration', $message]);
        $notificationId=$returning ? (int)$insert->fetchColumn() : (int)$this->db()->lastInsertId();
        $this->audit('client_notification_created','client',(string)$id,['notification_id'=>$notificationId]);
        $this->json(['notification'=>['id'=>$notificationId,'status'=>'unread','delivery'=>'in_app','recipient'=>$client['email']], 'message'=>'Notification ajoutée au centre client; aucun courriel envoyé.'],201);
    }
    public function reportCampaign(Request $request, array $params): void
    {
        $this->gate($request);$id=trim((string)$request->input('campaign_id',''));$reason=trim((string)$request->input('reason',''));
        if($id===''||strlen($id)>120||$reason===''||strlen($reason)>1000)$this->error('Campagne ou motif invalide.',422);
        // Upsert portable (lecture puis écriture) : pas de ON DUPLICATE KEY / ON CONFLICT.
        Database::upsert('admin_campaign_controls', ['campaign_id'=>$id], ['reason'=>$reason,'status'=>'blocked']);
        $this->audit('campaign_blocked','campaign',$id,['reason'=>$reason]);$this->json(['campaign_id'=>$id,'status'=>'blocked','message'=>'Blocage enregistré localement; aucune passerelle de mailing de masse n’est connectée.'],201);
    }
    public function databases(Request $request, array $params): void
    {
        $this->gate($request);$db=$this->db();$dialect=Database::dialect();
        $name=(string)$db->query($dialect->currentDatabaseSql())->fetchColumn();
        [$catalogSql,$catalogParams]=$dialect->tablesCatalog($name);
        $tables=$this->jsonRows($catalogSql,$catalogParams);
        $rows=$this->jsonRows("SELECT s.id service_id,s.client_id,c.nom client_nom,c.email client_email,s.offre_id,o.nom offre_nom,s.nom service_name,s.statut,s.ressource FROM services s JOIN clients c ON c.id=s.client_id LEFT JOIN offres o ON o.id=s.offre_id WHERE o.type='base' ORDER BY s.id DESC");
        // Une base logique par unité de service SGBD commandée (§4.3) : le moteur
        // vient de l'offre (sgbd-msql / sgbd-pgsql) et de la ressource du service.
        $logical=[];
        foreach ($rows as $row) {
            $ressource=json_decode((string)($row['ressource'] ?? ''),true);
            $ressource=is_array($ressource)?$ressource:[];
            $engine=(string)($ressource['sgbd'] ?? $ressource['type'] ?? Sgbd::engineForOffer($row['offre_id'] ?? null));
            $logical[]=[
                'service_id'=>$row['service_id'],'client_id'=>$row['client_id'],'client_nom'=>$row['client_nom'],
                'client_email'=>$row['client_email'],'offre_id'=>$row['offre_id'],'offre_nom'=>$row['offre_nom'],
                'service_name'=>$row['service_name'],'statut'=>$row['statut'],'sgbd'=>$engine,
                'nom_base'=>$ressource['nom_base'] ?? null,'provisionnable'=>$engine!=='' && Sgbd::provisionable($engine),
            ];
        }
        $this->json(['connection'=>['database'=>$name,'status'=>'connected','server_version'=>$db->getAttribute(PDO::ATTR_SERVER_VERSION),'driver'=>Database::driver()],'schema_tables'=>$tables,'logical_database_services'=>$logical,'sgbd_offers'=>Sgbd::offers(),'sgbd_provisioning'=>Sgbd::provisionableMap(),'physical_client_databases_supported'=>SystemProvisioningGateway::enabled()]);
    }
    public function auditLog(Request $request, array $params): void
    {
        $this->gate($request);$this->json(['events'=>$this->jsonRows('SELECT id,actor,action,entity,entity_id,details,created_at FROM admin_audit_log ORDER BY id DESC LIMIT 500')]);
    }
}
