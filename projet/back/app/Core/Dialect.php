<?php
/**
 * Dialect.php — différences de syntaxe entre les SGBD pris en charge (MySQL, PostgreSQL).
 *
 * Ce projet n'utilise pas de framework ORM : `Dialect` + `QueryBuilder` forment le
 * « pseudo-ORM » maison. Tout ce qui dépend du moteur (échappement des identifiants,
 * pagination, `RETURNING`) est centralisé ici, ce qui permet à l'application de viser
 * MySQL **ou** PostgreSQL via `DB_DRIVER` sans dupliquer les requêtes.
 */
final class Dialect
{
    public const SUPPORTED = ['mysql', 'pgsql'];

    private string $driver;

    private function __construct(string $driver)
    {
        $this->driver = $driver;
    }

    public static function fromDriver(?string $driver = null): self
    {
        $candidate = strtolower(trim((string) ($driver ?? (defined('DB_DRIVER') ? DB_DRIVER : 'mysql'))));
        if ($candidate === 'postgres' || $candidate === 'postgresql' || $candidate === 'pdo_pgsql') {
            $candidate = 'pgsql';
        }
        if ($candidate === 'mariadb' || $candidate === 'pdo_mysql') {
            $candidate = 'mysql';
        }
        if (!in_array($candidate, self::SUPPORTED, true)) {
            throw new InvalidArgumentException(
                'SGBD non pris en charge : « ' . $candidate . ' » (attendu : ' . implode(' ou ', self::SUPPORTED) . ').'
            );
        }
        return new self($candidate);
    }

    public function name(): string
    {
        return $this->driver;
    }

    public function isPostgres(): bool
    {
        return $this->driver === 'pgsql';
    }

    /** Port par défaut du moteur, utilisé quand DB_PORT n'est pas fourni. */
    public function defaultPort(): string
    {
        return $this->isPostgres() ? '5432' : '3306';
    }

    /**
     * Échappe un identifiant (table, colonne) selon le moteur.
     * Seuls les identifiants SQL simples sont acceptés : aucune valeur client ne peut
     * donc servir à injecter une clause.
     */
    public function quoteIdentifier(string $identifier): string
    {
        if (!preg_match('/^[A-Za-z_][A-Za-z0-9_]*$/', $identifier)) {
            throw new InvalidArgumentException('Identifiant SQL invalide : « ' . $identifier . ' ».');
        }
        return $this->isPostgres() ? '"' . $identifier . '"' : '`' . $identifier . '`';
    }

    /** @param list<string> $identifiers @return list<string> */
    public function quoteIdentifiers(array $identifiers): array
    {
        return array_values(array_map(fn ($identifier) => $this->quoteIdentifier((string) $identifier), $identifiers));
    }

    /** Clause de pagination, identique dans les deux moteurs mais centralisée. */
    public function limitOffset(?int $limit, int $offset = 0): string
    {
        $clause = $limit === null ? '' : ' LIMIT ' . max(0, $limit);
        return $clause . ($offset > 0 ? ' OFFSET ' . $offset : '');
    }

    /**
     * `INSERT … RETURNING` n'existe qu'en PostgreSQL : c'est la façon portable
     * d'obtenir l'identifiant généré (MySQL utilise `lastInsertId()`).
     */
    public function supportsReturning(): bool
    {
        return $this->isPostgres();
    }

    /** Requête qui retourne le nom de la base courante. */
    public function currentDatabaseSql(): string
    {
        return $this->isPostgres() ? 'SELECT current_database()' : 'SELECT DATABASE()';
    }

    /**
     * Bornes du mois courant, pour les rapports de chiffre d'affaires.
     *
     * @return array{0: string, 1: string} [début du mois, début du mois suivant]
     */
    public function monthBounds(string $column): array
    {
        $this->columnOrKeyword($column); // garde-fou : refuse un nom de colonne injecté
        if ($this->isPostgres()) {
            $start = "DATE_TRUNC('month', CURRENT_DATE)";
            return [$start, '(' . $start . " + INTERVAL '1 month')"];
        }
        $start = "DATE_FORMAT(CURRENT_DATE, '%Y-%m-01')";
        return [$start, 'DATE_ADD(' . $start . ', INTERVAL 1 MONTH)'];
    }

    /**
     * Colonne (échappée) ou mot-clé SQL autorisé (`CURRENT_DATE`), jamais de SQL libre.
     */
    public function columnOrKeyword(string $expression): string
    {
        if (strcasecmp($expression, 'CURRENT_DATE') === 0) {
            return 'CURRENT_DATE';
        }
        return $this->quoteIdentifier($expression);
    }

    /** Expression « année de la colonne », comparable entre les deux moteurs. */
    public function yearExpr(string $column): string
    {
        $column = $this->columnOrKeyword($column);
        return $this->isPostgres() ? 'EXTRACT(YEAR FROM ' . $column . ')' : 'YEAR(' . $column . ')';
    }

    /** Nombre de jours entre deux dates (positif si $later > $earlier). */
    public function daysBetween(string $later, string $earlier): string
    {
        $later = $this->columnOrKeyword($later);
        $earlier = $this->columnOrKeyword($earlier);
        if ($this->isPostgres()) {
            return '(' . $later . '::date - ' . $earlier . '::date)';
        }
        return 'DATEDIFF(' . $later . ', ' . $earlier . ')';
    }

    /**
     * Catalogue des tables de la base (schéma `public` en PostgreSQL, base
     * homonyme en MySQL). Les clés renvoyées sont identiques dans les deux cas :
     * `table_name`, `table_rows`, `data_length`, `index_length`.
     *
     * @return array{0: string, 1: array<int, string>}
     */
    public function tablesCatalog(string $database): array
    {
        if ($this->isPostgres()) {
            return [
                "SELECT c.relname AS table_name, c.reltuples::bigint AS table_rows,"
                . " pg_total_relation_size(c.oid) AS data_length,"
                . " pg_indexes_size(c.oid) AS index_length"
                . " FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
                . " WHERE n.nspname = ? AND c.relkind = 'r' ORDER BY c.relname",
                ['public'],
            ];
        }
        return [
            'SELECT table_name, table_rows, data_length, index_length FROM information_schema.tables'
            . ' WHERE table_schema = ? ORDER BY table_name',
            [$database],
        ];
    }
}
