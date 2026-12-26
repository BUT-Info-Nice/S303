<?php
/**
 * Model.php — classe de base des modèles (pseudo-ORM maison).
 *
 * Les opérations courantes (trouver, lister, insérer, mettre à jour, supprimer,
 * filtrer) passent par `QueryBuilder`, donc par le dialecte actif (MySQL ou
 * PostgreSQL) : aucun nom de table ou de colonne n'est concaténé tel quel.
 *
 * Les requêtes métier plus complexes restent écrites en SQL dans les modèles via
 * `query()` ; elles doivent rester dans le sous-ensemble commun aux deux moteurs
 * (pas de `INSERT IGNORE`, pas de `ON DUPLICATE KEY`, etc.).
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

    protected function builder(): QueryBuilder
    {
        return Database::queryBuilder(static::$table);
    }

    public function find(int|string $id): ?array
    {
        [$sql, $params] = $this->builder()->whereEquals(['id' => $id])->limit(1)->toSelect();
        return $this->query($sql, $params)->fetch() ?: null;
    }

    public function all(): array
    {
        [$sql, $params] = $this->builder()->toSelect();
        return $this->query($sql, $params)->fetchAll();
    }

    /**
     * Filtre par égalité, avec tri et limite optionnels.
     *
     * @param array<string, mixed> $criteria
     */
    public function where(array $criteria, ?string $orderBy = null, ?int $limit = null): array
    {
        $builder = $this->builder()->whereEquals($criteria);
        if ($orderBy !== null && $orderBy !== '') {
            $column = $orderBy;
            $direction = 'ASC';
            if (preg_match('/^([A-Za-z_][A-Za-z0-9_]*)\s+(ASC|DESC)$/i', $orderBy, $matches)) {
                $column = $matches[1];
                $direction = strtoupper($matches[2]);
            }
            $builder->orderBy($column, $direction);
        }
        if ($limit !== null) {
            $builder->limit($limit);
        }
        [$sql, $params] = $builder->toSelect();
        return $this->query($sql, $params)->fetchAll();
    }

    public function create(array $data): int
    {
        return Database::insertGetId(static::$table, $data);
    }

    public function update(int|string $id, array $data): bool
    {
        [$sql, $params] = $this->builder()->whereEquals(['id' => $id])->toUpdate($data);
        return $this->query($sql, $params)->rowCount() > 0;
    }

    public function delete(int|string $id): bool
    {
        [$sql, $params] = $this->builder()->whereEquals(['id' => $id])->toDelete();
        return $this->query($sql, $params)->rowCount() > 0;
    }
}
