<?php
/**
 * Provisionner — crée les enregistrements de service et, en mode labo explicite,
 * applique les ressources locales après le commit de la commande.
 *
 * Le mode par défaut reste une simulation sans effet système. Le mode système
 * exige en plus SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=1 et le helper root.
 */
class Provisionner
{
    private Service $serviceModel;

    public function __construct()
    {
        $this->serviceModel = new Service();
    }

    public function isSystemMode(): bool
    {
        return SystemProvisioningGateway::enabled();
    }

    public function provisionnerCommande(array $commande, array $lignes): array
    {
        $clientId = (int) $commande['client_id'];
        $crees = [];
        foreach ($lignes as $ligne) {
            $quantite = max(1, min(100, (int) ($ligne['qte'] ?? 1)));
            for ($unite = 0; $unite < $quantite; $unite++) {
                $service = $this->provisionnerLigne($clientId, $ligne);
                if ($service) {
                    $crees[] = $service;
                }
            }
        }
        if (!$this->isSystemMode()) {
            (new Commande())->update($commande['id'], ['statut' => 'provisionnee']);
        }
        return $crees;
    }

    /** Run only after the order transaction has committed. */
    public function activerCommande(array $commande, array $services): array
    {
        if (!$this->isSystemMode()) {
            return $services;
        }
        if (getenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING') !== '1') {
            throw new RuntimeException('Provisionnement réel refusé : paiement simulé sans opt-in labo.');
        }

        $activated = [];
        foreach ($services as $service) {
            $resource = $this->decodeResource($service['ressource'] ?? null);
            $plans = $resource['_provisioning_plan'] ?? [];
            if (!is_array($plans) || !$plans) {
                throw new RuntimeException('Plan de provisionnement absent pour le service.');
            }
            $credentials = [];
            $results = [];
            foreach ($plans as $plan) {
                if (!is_array($plan)) {
                    throw new RuntimeException('Plan de provisionnement invalide.');
                }
                $result = SystemProvisioningGateway::provision($plan);
                $results[] = $result;
                if (isset($result['password'])) {
                    $credentials[] = $result;
                }
            }

            $safeResults = array_map(static function (array $item): array {
                unset($item['password']);
                return $item;
            }, $results);
            $resource['provisioned_resources'] = $safeResults;
            $this->serviceModel->update((int) $service['id'], [
                'ressource' => json_encode($resource, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES),
                'statut' => 'actif',
            ]);
            $updated = $this->serviceModel->find((int) $service['id']);
            if ($credentials) {
                // Credentials are returned only in this immediate authenticated order response;
                // they are never written to the service record or logs.
                $updated['provisioning_credentials'] = $credentials;
            }
            $activated[] = $updated;
        }
        (new Commande())->update((int) $commande['id'], ['statut' => 'provisionnee']);
        return $activated;
    }

    private function provisionnerLigne(int $clientId, array $ligne): ?array
    {
        $offre = (new Offre())->find($ligne['offre_id']);
        if (!$offre) {
            return null;
        }
        $options = is_array($ligne['options'] ?? null) ? $ligne['options'] : [];
        $systemMode = $this->isSystemMode();
        if ($systemMode && in_array($offre['type'], ['serveur', 'domaine', 'mail'], true)) {
            throw new RuntimeException('Cette offre nécessite un fournisseur externe/non disponible en provisionnement local.');
        }

        $ressource = $this->ressourcePour($offre, $options);
        if ($offre['type'] === 'base' && $systemMode && !Sgbd::provisionable((string) ($ressource['type'] ?? Sgbd::MYSQL))) {
            // Le catalogue vend PostgreSQL, mais le provisionneur local ne crée que
            // MySQL : on refuse explicitement plutôt que de créer une base MySQL
            // sous un service annoncé PostgreSQL.
            throw new RuntimeException(
                'Provisionnement PostgreSQL non implémenté : l’offre « ' . Sgbd::label((string) $ressource['type'])
                . ' » ne peut pas être activée en mode système (simulation ou MySQL requis).'
            );
        }
        $renouvellement = date(
            'Y-m-d',
            strtotime($offre['type'] === 'domaine' ? '+1 year' : '+1 month')
        );

        if ($offre['type'] === 'domaine') {
            $extension = (string) ($ressource['extension'] ?? 'fr');
            $label = (string) (($options['nom'] ?? '') ?: 'client-' . $clientId . '-' . bin2hex(random_bytes(4)));
            $domainModel = new Domaine();
            $check = $domainModel->check($label, $extension);
            if (!$check['available']) {
                throw new RuntimeException('Le nom de domaine demandé est invalide ou déjà enregistré.');
            }
            $domainModel->create([
                'client_id' => $clientId,
                'nom' => $label,
                'extension' => $extension,
                'statut' => 'enregistre',
                'renouvellement' => $renouvellement,
            ]);
            $ressource['nom'] = $label;
        }

        $nom = $this->nomService($offre, $ressource);
        $id = $this->serviceModel->create([
            'client_id' => $clientId,
            'offre_id' => $offre['id'],
            'nom' => $nom,
            'ressource' => json_encode($ressource, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES),
            'statut' => $systemMode ? 'en_attente' : 'actif',
            'renouvellement' => $renouvellement,
        ]);
        $service = $this->serviceModel->find($id);

        if ($offre['type'] === 'base') {
            // Une base cliente reçoit un identifiant unique, aligné sur le nom que crée
            // réellement le provisionneur local (`sae_c<client>_s<service>`) : le service
            // créé en simulation porte donc déjà le nom de la base qu'il représente.
            $ressource['nom_base'] = 'sae_c' . $clientId . '_s' . $id;
            $this->serviceModel->update((int) $id, [
                'nom' => $this->nomService($offre, $ressource),
                'ressource' => json_encode($ressource, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES),
            ]);
            $service = $this->serviceModel->find($id);
        }

        if ($systemMode) {
            $zone = strtolower(trim((string) getenv('SAE_PROVISIONING_LOCAL_ZONE'), '.'));
            if (!$zone || !preg_match('/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)*[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/', $zone)) {
                throw new RuntimeException('SAE_PROVISIONING_LOCAL_ZONE doit désigner la zone DNS locale du labo.');
            }
            $plans = [];
            if ($offre['type'] === 'espace') {
                $hostname = 'c' . $clientId . '-s' . $id . '.' . $zone;
                $plans[] = [
                    'version' => 1, 'kind' => 'hosting', 'client_id' => $clientId,
                    'service_id' => (int) $id, 'quota_mb' => max(0, (int) ($offre['espace_mo'] ?? 0)),
                    'local_name' => $hostname,
                ];
                $mailboxes = max(0, min(1000, (int) ($offre['courriels'] ?? 0)));
                for ($index = 1; $index <= $mailboxes; $index++) {
                    $plans[] = [
                        'version' => 1, 'kind' => 'mailbox', 'client_id' => $clientId,
                        'service_id' => (int) $id, 'mailbox_index' => $index,
                        'quota_mb' => 1024, 'local_name' => '',
                    ];
                }
                $ressource['local_hostname'] = $hostname;
            } elseif ($offre['type'] === 'base') {
                $plans[] = [
                    'version' => 1, 'kind' => 'database', 'client_id' => $clientId,
                    'service_id' => (int) $id, 'quota_mb' => 0, 'local_name' => '',
                    'engine' => Sgbd::engineForOffer($offre['id'] ?? null),
                ];
            } else {
                throw new RuntimeException('Type d’offre non pris en charge en mode système.');
            }
            $ressource['_provisioning_plan'] = $plans;
            $this->serviceModel->update((int) $id, [
                'ressource' => json_encode($ressource, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES),
            ]);
            $service = $this->serviceModel->find($id);
        }
        return $service;
    }

    private function decodeResource($value): array
    {
        if (is_array($value)) {
            return $value;
        }
        if (!is_string($value) || $value === '') {
            return [];
        }
        $decoded = json_decode($value, true);
        return is_array($decoded) ? $decoded : [];
    }

    private function ressourcePour(array $offre, $options): array
    {
        switch ($offre['type']) {
            case 'espace':
                return [
                    'espace_mo' => (int) ($offre['espace_mo'] ?? 0),
                    'espace_utilise_mo' => 0,
                    'courriels' => (int) ($offre['courriels'] ?? 0),
                    'courriels_utilises' => 0,
                    'bases' => (int) ($offre['bases'] ?? 0),
                ];
            case 'serveur':
                return [
                    'cpus' => $offre['cpus'], 'ram_go' => $offre['ram_go'],
                    'stockage_go' => $offre['stockage_go'], 'root' => true,
                ];
            case 'base':
                $engine = Sgbd::engineForOffer($offre['id'] ?? null);
                return ['type' => $engine, 'sgbd' => $engine];
            case 'domaine':
                return ['extension' => $options['extension'] ?? 'fr'];
            case 'mail':
                return ['lot' => $options['lot'] ?? 1000];
            default:
                return [];
        }
    }

    private function nomService(array $offre, array $ressource): string
    {
        switch ($offre['type']) {
            case 'espace': return 'Espace web ' . $offre['nom'];
            case 'serveur': return 'Serveur dédié ' . $offre['nom'];
            case 'base': return 'Base de données ' . ($ressource['nom_base'] ?? '');
            case 'domaine': return 'Domaine ' . ($ressource['nom'] ?? '') . '.' . ($ressource['extension'] ?? 'fr');
            case 'mail': return 'Envoi mails par lots';
            default: return $offre['nom'];
        }
    }
}
