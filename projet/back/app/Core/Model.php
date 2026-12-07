<?php
/**
 * Model.php — Classe de base des modèles (accès base de données)
 */
abstract class Model
{
    protected static string $table;
    protected PDO $db;

    public function __construct()
    {
        $this->db = Database::instance();
    }

    protected function query(string $sql, array $params = []): PDOStatement
    {
        $stmt = $this->db->prepare($sql);
        $stmt->execute($params);
        return $stmt;
    }

    public function find(int|string $id): ?array
    {
        $stmt = $this->query('SELECT * FROM ' . static::$table . ' WHERE id = ?', [$id]);
        return $stmt->fetch() ?: null;
    }

    public function all(): array
    {
        return $this->query('SELECT * FROM ' . static::$table)->fetchAll();
    }

    public function create(array $data): int
    {
        $cols = array_keys($data);
        $placeholders = implode(',', array_fill(0, count($cols), '?'));
        $sql = 'INSERT INTO ' . static::$table . ' (' . implode(',', $cols) . ') VALUES (' . $placeholders . ')';
        $this->query($sql, array_values($data));
        return (int) $this->db->lastInsertId();
    }

    public function update(int|string $id, array $data): bool
    {
        $set = implode(',', array_map(fn($c) => "$c = ?", array_keys($data)));
        $sql = 'UPDATE ' . static::$table . ' SET ' . $set . ' WHERE id = ?';
        $params = array_merge(array_values($data), [$id]);
        return $this->query($sql, $params)->rowCount() > 0;
    }

    public function delete(int|string $id): bool
    {
        return $this->query('DELETE FROM ' . static::$table . ' WHERE id = ?', [$id])->rowCount() > 0;
    }
}
