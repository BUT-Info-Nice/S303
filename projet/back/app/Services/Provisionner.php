<?php
/**
 * Provisionner.php — Provisionnement automatique des services sur le serveur
 * dès la validation d'une commande payée (sans intervention manuelle).
 *
 * Sur la VM sae-server réelle, ces méthodes exécuteraient les commandes shell
 * (création de compte, allocation d'espace, création de base, rsync, etc.).
 * En démo / dev, on simule et on enregistre l'état dans la base.
 */
class Provisionner
{
    private Service $serviceModel;

    public function __construct()
    {
        $this->serviceModel = new Service();
    }

    /**
     * Provisionne tous les services d'une commande payée.
     * Retourne le tableau des services créés.
     */
    public function provisionnerCommande(array $commande, array $lignes): array
    {
        $clientId = $commande['client_id'];
        $crees = [];

        foreach ($lignes as $ligne) {
            // Chaque unité commandée correspond à un service provisionné.
            $quantite = max(1, (int) ($ligne['qte'] ?? 1));
            for ($unite = 0; $unite < $quantite; $unite++) {
                $service = $this->provisionnerLigne($clientId, $ligne);
                if ($service) {
                    $crees[] = $service;
                }
            }
        }

        // Marque la commande comme provisionnée
        (new Commande())->update($commande['id'], ['statut' => 'provisionnee']);

        return $crees;
    }

    /** Provisionne une seule ligne de commande selon le type d'offre. */
    private function provisionnerLigne(int $clientId, array $ligne): ?array
    {
        $offre = (new Offre())->find($ligne['offre_id']);
        if (!$offre) {
            return null;
        }

        $ressource = $this->ressourcePour($offre, $ligne['options'] ?? null);
        $renouvellement = date(
            'Y-m-d',
            strtotime($offre['type'] === 'domaine' ? '+1 year' : '+1 month')
        );

        if ($offre['type'] === 'domaine') {
            $extension = (string) ($ressource['extension'] ?? 'fr');
            $label = (string) (($ligne['options']['nom'] ?? '') ?: 'client-' . $clientId . '-' . bin2hex(random_bytes(4)));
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

        // Sur le serveur réel : exécution des commandes shell ici
        // $this->execShell($this->commandeShell($offre, $ressource));

        $nom = $this->nomService($offre, $ressource);
        $id = $this->serviceModel->create([
            'client_id' => $clientId,
            'offre_id' => $offre['id'],
            'nom' => $nom,
            'ressource' => json_encode($ressource),
            'statut' => 'actif',
            'renouvellement' => $renouvellement,
        ]);

        return $this->serviceModel->find($id);
    }

    /** Calcule les ressources allouées selon l'offre. */
    private function ressourcePour(array $offre, $options): array
    {
        switch ($offre['type']) {
            case 'espace':
                return [
                    'espace_mo' => $offre['espace_mo'],
                    'espace_utilise_mo' => 0,
                    'courriels' => $offre['courriels'],
                    'courriels_utilises' => 0,
                    'bases' => $offre['bases'],
                    'document_root' => '/var/www/client_' . $offre['id'],
                ];
            case 'serveur':
                return [
                    'cpus' => $offre['cpus'],
                    'ram_go' => $offre['ram_go'],
                    'stockage_go' => $offre['stockage_go'],
                    'root' => true,
                ];
            case 'base':
                return ['type' => 'mysql', 'nom_base' => 'db_' . substr(md5(uniqid()), 0, 8)];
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

    /** Exécute une commande shell sur le serveur (simulation en démo). */
    private function execShell(string $cmd): void
    {
        // Sur la VM réelle : shell_exec($cmd);
        // En démo : on ne fait rien, l'état est enregistré en base.
        error_log('[provisionner] (simulation) ' . $cmd);
    }
}
