<?php
/**
 * QueryBuilder.php — pseudo-ORM minimal et sûr, dialecte MySQL ou PostgreSQL.
 *
 * Objectif : écrire les requêtes courantes (SELECT/INSERT/UPDATE/DELETE) une seule
 * fois, en laissant `Dialect` gérer l'échappement des identifiants et la pagination.
 * Les valeurs passent **toujours** par des paramètres liés (`?`), jamais par
 * concaténation.
 *
 * Exemple :
 *     [$sql, $params] = QueryBuilder::table('offres')
 *         ->whereEquals(['type' => 'base'])
 *         ->orderBy('prix_ht', 'DESC')
 *         ->limit(5)
 *         ->toSelect();
 */
final class QueryBuilder
{
    private string $table;
    private Dialect $dialect;
    /** @var list<string> */
    private array $columns = ['*'];
    /** @var list<string> */
    private array $conditions = [];
    /** @var list<mixed> */
    private array $params = [];
    /** @var list<string> */
    private array $orders = [];
    private ?int $limitValue = null;
    private int $offsetValue = 0;

    private function __construct(string $table, Dialect $dialect)
    {
        $this->dialect = $dialect;
        $this->dialect->quoteIdentifier($table); // valide le nom de table
        $this->table = $table;
    }

    public static function table(string $table, ?Dialect $dialect = null): self
    {
        return new self($table, $dialect ?? Database::dialect());
    }

    public function dialect(): Dialect
    {
        return $this->dialect;
    }

    /** @param list<string> $columns */
    public function select(array $columns = ['*']): self
    {
        if (!$columns) {
            throw new InvalidArgumentException('Aucune colonne à sélectionner.');
        }
        $this->columns = array_values($columns);
        return $this;
    }

    /** Condition brute avec paramètres liés, ex. `where('prix_ht > ?', [10])`. */
    public function where(string $condition, array $params = []): self
    {
        if (trim($condition) === '') {
            throw new InvalidArgumentException('Condition vide.');
        }
        $this->conditions[] = '(' . $condition . ')';
        foreach (array_values($params) as $value) {
            $this->params[] = $value;
        }
        return $this;
    }

    /** Conditions d'égalité sûres : les colonnes sont échappées, les valeurs liées. */
    public function whereEquals(array $criteria): self
    {
        foreach ($criteria as $column => $value) {
            $this->conditions[] = $this->dialect->quoteIdentifier((string) $column) . ' = ?';
            $this->params[] = $value;
        }
        return $this;
    }

    public function orderBy(string $column, string $direction = 'ASC'): self
    {
        $direction = strtoupper(trim($direction)) === 'DESC' ? 'DESC' : 'ASC';
        $this->orders[] = $this->dialect->quoteIdentifier($column) . ' ' . $direction;
        return $this;
    }

    public function limit(?int $limit, int $offset = 0): self
    {
        $this->limitValue = $limit;
        $this->offsetValue = max(0, $offset);
        return $this;
    }

    /** @return array{0: string, 1: list<mixed>} */
    public function toSelect(): array
    {
        $columns = array_map(function (string $column): string {
            return $column === '*' ? '*' : $this->dialect->quoteIdentifier($column);
        }, $this->columns);
        $sql = 'SELECT ' . implode(', ', $columns) . ' FROM ' . $this->dialect->quoteIdentifier($this->table);
        $sql .= $this->whereClause();
        if ($this->orders) {
            $sql .= ' ORDER BY ' . implode(', ', $this->orders);
        }
        $sql .= $this->dialect->limitOffset($this->limitValue, $this->offsetValue);
        return [$sql, $this->params];
    }

    /**
     * @param array<string, mixed> $data
     * @param string|null $returning colonne renvoyée par `INSERT … RETURNING` (PostgreSQL)
     * @return array{0: string, 1: list<mixed>}
     */
    public function toInsert(array $data, ?string $returning = null): array
    {
        if (!$data) {
            throw new InvalidArgumentException('Aucune valeur à insérer.');
        }
        $columns = $this->dialect->quoteIdentifiers(array_map('strval', array_keys($data)));
        $placeholders = implode(', ', array_fill(0, count($columns), '?'));
        $sql = 'INSERT INTO ' . $this->dialect->quoteIdentifier($this->table)
            . ' (' . implode(', ', $columns) . ') VALUES (' . $placeholders . ')';
        if ($returning !== null && $this->dialect->supportsReturning()) {
            $sql .= ' RETURNING ' . $this->dialect->quoteIdentifier($returning);
        }
        return [$sql, array_values($data)];
    }

    /**
     * @param array<string, mixed> $data
     * @return array{0: string, 1: list<mixed>}
     */
    public function toUpdate(array $data): array
    {
        if (!$data) {
            throw new InvalidArgumentException('Aucune valeur à mettre à jour.');
        }
        if (!$this->conditions) {
            throw new InvalidArgumentException('UPDATE sans condition refusé (protection contre une écriture globale).');
        }
        $assignments = [];
        $params = [];
        foreach ($data as $column => $value) {
            $assignments[] = $this->dialect->quoteIdentifier((string) $column) . ' = ?';
            $params[] = $value;
        }
        $sql = 'UPDATE ' . $this->dialect->quoteIdentifier($this->table)
            . ' SET ' . implode(', ', $assignments) . $this->whereClause();
        return [$sql, array_merge($params, $this->params)];
    }

    /** @return array{0: string, 1: list<mixed>} */
    public function toDelete(): array
    {
        if (!$this->conditions) {
            throw new InvalidArgumentException('DELETE sans condition refusé (protection contre une suppression globale).');
        }
        return ['DELETE FROM ' . $this->dialect->quoteIdentifier($this->table) . $this->whereClause(), $this->params];
    }

    private function whereClause(): string
    {
        return $this->conditions ? ' WHERE ' . implode(' AND ', $this->conditions) : '';
    }
}
