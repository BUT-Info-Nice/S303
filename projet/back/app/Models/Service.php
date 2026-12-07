<?php
/**
 * Service.php — Modèle Service (provisionné)
 */
class Service extends Model
{
    protected static string $table = 'services';

    public function byClient(int $clientId): array
    {
        return $this->query('SELECT * FROM services WHERE client_id = ? ORDER BY created_at DESC', [$clientId])->fetchAll();
    }

    public function suspend(int $id): bool
    {
        return $this->update($id, ['statut' => 'suspendu']);
    }

    public function reactiver(int $id): bool
    {
        return $this->update($id, ['statut' => 'actif']);
    }
}
