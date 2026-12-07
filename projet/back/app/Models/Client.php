<?php
/**
 * Client.php — Modèle Client
 */
class Client extends Model
{
    protected static string $table = 'clients';

    public function findByEmail(string $email): ?array
    {
        $stmt = $this->query('SELECT * FROM clients WHERE email = ?', [$email]);
        return $stmt->fetch() ?: null;
    }

    public function verifyPassword(?array $client, string $password): bool
    {
        return $client && password_verify($password, $client['mot_de_passe']);
    }
}
