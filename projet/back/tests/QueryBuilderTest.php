<?php
/**
 * QueryBuilderTest.php — pseudo-ORM : dialectes MySQL et PostgreSQL, sans base de données.
 *
 * Ces tests n'ouvrent aucune connexion : ils vérifient le SQL généré et les
 * paramètres liés pour chaque moteur, ainsi que les garde-fous (identifiants
 * invalides, UPDATE/DELETE sans condition).
 */
class QueryBuilderTest extends TestCase
{
    public function run(): void
    {
        $this->setUp();
        $this->testDialectes();
        $this->testIdentifiantsInvalides();
        $this->testSelect();
        $this->testInsertEtReturning();
        $this->testUpdateEtDelete();
        $this->testExpressionsPortables();
        $this->testConnexion();
        $this->testGardeFous();
        $this->tearDown();
    }

    private function mysql(): Dialect
    {
        return Dialect::fromDriver('mysql');
    }

    private function pgsql(): Dialect
    {
        return Dialect::fromDriver('pgsql');
    }

    private function testDialectes(): void
    {
        $this->assertSame('mysql', $this->mysql()->name(), 'dialecte par défaut mysql');
        $this->assertSame('pgsql', $this->pgsql()->name(), 'dialecte pgsql');
        $this->assertSame('mysql', Dialect::fromDriver('MariaDB')->name(), 'alias MariaDB → mysql');
        $this->assertSame('pgsql', Dialect::fromDriver('postgresql')->name(), 'alias postgresql → pgsql');
        $this->assertSame('3306', $this->mysql()->defaultPort(), 'port MySQL par défaut');
        $this->assertSame('5432', $this->pgsql()->defaultPort(), 'port PostgreSQL par défaut');
        $this->assertFalse($this->mysql()->supportsReturning(), 'MySQL sans RETURNING');
        $this->assertTrue($this->pgsql()->supportsReturning(), 'PostgreSQL avec RETURNING');
    }

    private function testIdentifiantsInvalides(): void
    {
        $this->assertSame('`offres`', $this->mysql()->quoteIdentifier('offres'), 'échappement MySQL');
        $this->assertSame('"offres"', $this->pgsql()->quoteIdentifier('offres'), 'échappement PostgreSQL');

        foreach (['offres; DROP TABLE clients', 'offres`', 'offres"', '1offres', '', 'a b'] as $invalid) {
            $raised = false;
            try {
                $this->mysql()->quoteIdentifier($invalid);
            } catch (InvalidArgumentException $error) {
                $raised = true;
            }
            $this->assertTrue($raised, 'identifiant refusé : « ' . $invalid . ' »');
        }

        $raised = false;
        try {
            Dialect::fromDriver('sqlite');
        } catch (InvalidArgumentException $error) {
            $raised = true;
        }
        $this->assertTrue($raised, 'moteur non pris en charge refusé');
    }

    private function testSelect(): void
    {
        [$sql, $params] = QueryBuilder::table('offres', $this->mysql())
            ->select(['id', 'prix_ht'])
            ->whereEquals(['type' => 'base'])
            ->where('prix_ht > ?', [5])
            ->orderBy('prix_ht', 'desc')
            ->limit(3, 6)
            ->toSelect();
        $this->assertSame(
            'SELECT `id`, `prix_ht` FROM `offres` WHERE `type` = ? AND (prix_ht > ?) ORDER BY `prix_ht` DESC LIMIT 3 OFFSET 6',
            $sql,
            'SELECT MySQL généré'
        );
        $this->assertSame(['base', 5], $params, 'paramètres liés dans l’ordre');

        [$pgsqlSql, $pgsqlParams] = QueryBuilder::table('offres', $this->pgsql())
            ->whereEquals(['type' => 'base'])
            ->toSelect();
        $this->assertSame('SELECT * FROM "offres" WHERE "type" = ?', $pgsqlSql, 'SELECT PostgreSQL généré');
        $this->assertSame(['base'], $pgsqlParams, 'paramètres PostgreSQL');

        [$noLimit] = QueryBuilder::table('clients', $this->pgsql())->toSelect();
        $this->assertSame('SELECT * FROM "clients"', $noLimit, 'pas de LIMIT sans demande explicite');
    }

    private function testInsertEtReturning(): void
    {
        $data = ['nom' => 'Base de test', 'prix_ht' => '10.00'];
        [$mysqlSql, $mysqlParams] = QueryBuilder::table('offres', $this->mysql())->toInsert($data);
        $this->assertSame('INSERT INTO `offres` (`nom`, `prix_ht`) VALUES (?, ?)', $mysqlSql, 'INSERT MySQL');
        $this->assertSame(['Base de test', '10.00'], $mysqlParams, 'valeurs liées (MySQL)');

        [$pgsqlSql, $pgsqlParams] = QueryBuilder::table('offres', $this->pgsql())->toInsert($data, 'id');
        $this->assertSame(
            'INSERT INTO "offres" ("nom", "prix_ht") VALUES (?, ?) RETURNING "id"',
            $pgsqlSql,
            'INSERT PostgreSQL avec RETURNING'
        );
        $this->assertSame(['Base de test', '10.00'], $pgsqlParams, 'valeurs liées (PostgreSQL)');

        [$mysqlNoReturning] = QueryBuilder::table('offres', $this->mysql())->toInsert($data, 'id');
        $this->assertSame('INSERT INTO `offres` (`nom`, `prix_ht`) VALUES (?, ?)', $mysqlNoReturning, 'MySQL ignore RETURNING');
    }

    private function testUpdateEtDelete(): void
    {
        [$updateSql, $updateParams] = QueryBuilder::table('services', $this->mysql())
            ->whereEquals(['id' => 4])
            ->toUpdate(['statut' => 'actif', 'nom' => 'Base de données sae_c2_s4']);
        $this->assertSame(
            'UPDATE `services` SET `statut` = ?, `nom` = ? WHERE `id` = ?',
            $updateSql,
            'UPDATE MySQL : valeurs puis conditions'
        );
        $this->assertSame(['actif', 'Base de données sae_c2_s4', 4], $updateParams, 'ordre des paramètres UPDATE');

        [$deleteSql, $deleteParams] = QueryBuilder::table('services', $this->pgsql())
            ->whereEquals(['id' => 4])
            ->toDelete();
        $this->assertSame('DELETE FROM "services" WHERE "id" = ?', $deleteSql, 'DELETE PostgreSQL');
        $this->assertSame([4], $deleteParams, 'paramètres DELETE');
    }

    private function testExpressionsPortables(): void
    {
        // Rapport « chiffre d'affaires du mois » : mêmes bornes, deux syntaxes.
        $this->assertSame(
            ["DATE_FORMAT(CURRENT_DATE, '%Y-%m-01')", "DATE_ADD(DATE_FORMAT(CURRENT_DATE, '%Y-%m-01'), INTERVAL 1 MONTH)"],
            $this->mysql()->monthBounds('date_emission'),
            'bornes du mois (MySQL)'
        );
        $this->assertSame(
            ["DATE_TRUNC('month', CURRENT_DATE)", "(DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month')"],
            $this->pgsql()->monthBounds('date_emission'),
            'bornes du mois (PostgreSQL)'
        );

        $this->assertSame('YEAR(`date_emission`)', $this->mysql()->yearExpr('date_emission'), 'année (MySQL)');
        $this->assertSame(
            'EXTRACT(YEAR FROM "date_emission")',
            $this->pgsql()->yearExpr('date_emission'),
            'année (PostgreSQL)'
        );
        $this->assertSame('YEAR(CURRENT_DATE)', $this->mysql()->yearExpr('CURRENT_DATE'), 'année courante (MySQL)');
        $this->assertSame(
            'EXTRACT(YEAR FROM CURRENT_DATE)',
            $this->pgsql()->yearExpr('current_date'),
            'année courante (PostgreSQL)'
        );

        $this->assertSame(
            'DATEDIFF(CURRENT_DATE, `echeance`)',
            $this->mysql()->daysBetween('CURRENT_DATE', 'echeance'),
            'relance impayés (MySQL)'
        );
        $this->assertSame(
            '(CURRENT_DATE::date - "echeance"::date)',
            $this->pgsql()->daysBetween('CURRENT_DATE', 'echeance'),
            'relance impayés (PostgreSQL)'
        );

        $this->assertSame('SELECT DATABASE()', $this->mysql()->currentDatabaseSql(), 'base courante (MySQL)');
        $this->assertSame('SELECT current_database()', $this->pgsql()->currentDatabaseSql(), 'base courante (PostgreSQL)');

        [$mysqlCatalogSql, $mysqlCatalogParams] = $this->mysql()->tablesCatalog('datamining');
        $this->assertContains('information_schema.tables', $mysqlCatalogSql, 'catalogue MySQL');
        $this->assertSame(['datamining'], $mysqlCatalogParams, 'catalogue MySQL : filtre sur la base');

        [$pgsqlCatalogSql, $pgsqlCatalogParams] = $this->pgsql()->tablesCatalog('datamining');
        $this->assertContains('pg_class', $pgsqlCatalogSql, 'catalogue PostgreSQL');
        $this->assertContains('AS table_name', $pgsqlCatalogSql, 'catalogue PostgreSQL : alias identiques à MySQL');
        $this->assertSame(['public'], $pgsqlCatalogParams, 'catalogue PostgreSQL : schéma public');

        $raised = false;
        try {
            $this->pgsql()->yearExpr('date_emission) OR 1=1 --');
        } catch (InvalidArgumentException $error) {
            $raised = true;
        }
        $this->assertTrue($raised, 'expression injectée refusée');
    }

    private function testConnexion(): void
    {
        // Aucune connexion n'est ouverte : on vérifie seulement le DSN construit.
        $this->assertSame('mysql', Database::driver(), 'moteur par défaut de l’application');
        $this->assertSame(
            'mysql',
            Database::dialect()->name(),
            'Database::dialect() suit DB_DRIVER'
        );
        $this->assertTrue(str_starts_with(Database::dsn(), 'mysql:host='), 'DSN MySQL');
        $this->assertContains('charset=utf8mb4', Database::dsn(), 'DSN MySQL : encodage');
        $this->assertTrue(str_starts_with(Database::dsn('pgsql'), 'pgsql:host='), 'DSN PostgreSQL');
        $this->assertContains('dbname=' . DB_NAME, Database::dsn('pgsql'), 'DSN PostgreSQL : base');
    }

    private function testGardeFous(): void
    {
        foreach (['update', 'delete'] as $operation) {
            $raised = false;
            try {
                if ($operation === 'update') {
                    QueryBuilder::table('services', $this->mysql())->toUpdate(['statut' => 'actif']);
                } else {
                    QueryBuilder::table('services', $this->mysql())->toDelete();
                }
            } catch (InvalidArgumentException $error) {
                $raised = true;
            }
            $this->assertTrue($raised, strtoupper($operation) . ' sans condition refusé');
        }

        $raised = false;
        try {
            QueryBuilder::table('services; DROP TABLE clients', $this->mysql());
        } catch (InvalidArgumentException $error) {
            $raised = true;
        }
        $this->assertTrue($raised, 'nom de table injecté refusé');

        $raised = false;
        try {
            QueryBuilder::table('services', $this->mysql())->toInsert([]);
        } catch (InvalidArgumentException $error) {
            $raised = true;
        }
        $this->assertTrue($raised, 'INSERT sans valeur refusé');

        $raised = false;
        try {
            QueryBuilder::table('services', $this->mysql())->whereEquals(['id` = 1 OR 1=1 --' => 2]);
        } catch (InvalidArgumentException $error) {
            $raised = true;
        }
        $this->assertTrue($raised, 'colonne injectée refusée dans whereEquals');
    }
}
