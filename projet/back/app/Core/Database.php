<?php
/**
 * Database.php — Connexion PDO (singleton) et points d'entrée du pseudo-ORM.
 *
 * Le moteur dépend de `DB_DRIVER` (`mysql` par défaut, `pgsql` accepté) : le DSN,
 * le port par défaut et l'échappement des identifiants viennent de `Dialect`.
 */
class Database
{
    private static ?PDO $instance = null;
    private static ?Dialect $dialect = null;

    public static function dialect(): Dialect
    {
        if (self::$dialect === null) {
            self::$dialect = Dialect::fromDriver(defined('DB_DRIVER') ? DB_DRIVER : 'mysql');
        }
        return self::$dialect;
    }

    public static function driver(): string
    {
        return self::dialect()->name();
    }

    /**
     * DSN PDO du moteur courant. `DB_SOCKET` permet une connexion MySQL par socket
     * (utilisée par les environnements locaux) ; PostgreSQL utilise host/port.
     */
    public static function dsn(?string $driver = null): string
    {
        $driver = $driver ?? self::driver();
        $dialect = Dialect::fromDriver($driver);
        if ($dialect->isPostgres()) {
            return 'pgsql:host=' . DB_HOST . ';port=' . DB_PORT . ';dbname=' . DB_NAME;
        }
        $socket = (string) (getenv('DB_SOCKET') ?: '');
        if ($socket !== '') {
            return 'mysql:unix_socket=' . $socket . ';dbname=' . DB_NAME . ';charset=utf8mb4';
        }
        return 'mysql:host=' . DB_HOST . ';port=' . DB_PORT . ';dbname=' . DB_NAME . ';charset=utf8mb4';
    }

    public static function instance(): PDO
    {
        if (self::$instance === null) {
            self::$instance = new PDO(self::dsn(), DB_USER, DB_PASS, [
                PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                PDO::ATTR_EMULATE_PREPARES => false,
            ]);
        }
        return self::$instance;
    }

    /** Échappe un identifiant SQL dans le dialecte courant (injection impossible). */
    public static function quote(string $identifier): string
    {
        return self::dialect()->quoteIdentifier($identifier);
    }

    public static function queryBuilder(string $table): QueryBuilder
    {
        return QueryBuilder::table($table);
    }

    /**
     * Insère une ligne et retourne l'identifiant généré.
     * MySQL : `lastInsertId()` ; PostgreSQL : `INSERT … RETURNING`.
     *
     * @param array<string, mixed> $data
     */
    public static function insertGetId(string $table, array $data, string $idColumn = 'id'): int
    {
        $builder = self::queryBuilder($table);
        $returning = self::dialect()->supportsReturning() ? $idColumn : null;
        [$sql, $params] = $builder->toInsert($data, $returning);
        $statement = self::instance()->prepare($sql);
        $statement->execute($params);
        if ($returning !== null) {
            $row = $statement->fetch(PDO::FETCH_ASSOC);
            return (int) ($row[$idColumn] ?? 0);
        }
        return (int) self::instance()->lastInsertId();
    }

    /**
     * Insère ou met à jour une ligne sans `ON DUPLICATE KEY` (MySQL) ni
     * `ON CONFLICT` (PostgreSQL) : lecture puis écriture, donc portable.
     *
     * @param array<string, mixed> $match  colonnes d'unicité
     * @param array<string, mixed> $values colonnes à écrire
     */
    public static function upsert(string $table, array $match, array $values): void
    {
        $pdo = self::instance();
        $select = self::queryBuilder($table)->whereEquals($match)->limit(1)->toSelect();
        $statement = $pdo->prepare($select[0]);
        $statement->execute($select[1]);
        $existing = $statement->fetch(PDO::FETCH_ASSOC);

        if ($existing === false) {
            self::insertGetId($table, $match + $values);
            return;
        }
        $update = self::queryBuilder($table)->whereEquals(['id' => $existing['id']])->toUpdate($values);
        $statement = $pdo->prepare($update[0]);
        $statement->execute($update[1]);
    }
}
