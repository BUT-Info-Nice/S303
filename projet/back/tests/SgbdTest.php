<?php
/**
 * SgbdTest.php — déclinaisons SGBD du catalogue (cahier des charges §4.1).
 *
 * Vérifie sans base de données :
 *  - le mapping offre → moteur (`sgbd-msql` → mysql, `sgbd-pgsql` → pgsql) ;
 *  - les libellés et la capacité réelle de provisionnement (MySQL seul) ;
 *  - le catalogue des deux schémas (MySQL et PostgreSQL) : deux déclinaisons
 *    distinctes à 10 €/mois, une base par unité, plus d'offre générique `base` ;
 *  - les migrations qui reprennent les enregistrements historiques ;
 *  - le câblage de ces migrations dans `test_all.sh` (`--init-db`, `--migrate`),
 *    sans quoi une base de recette ancienne reste bloquée sur l'ancien catalogue
 *    alors que le seed, lui, est à jour.
 */
class SgbdTest extends TestCase
{
    public function run(): void
    {
        $this->setUp();
        $this->testMappingOffres();
        $this->testLibellesEtNormalisation();
        $this->testProvisionnementReel();
        $this->testCatalogue();
        $this->testMigrations();
        $this->testApplicationMigrations();
        $this->tearDown();
    }

    private function testMappingOffres(): void
    {
        $this->assertSame('mysql', Sgbd::engineForOffer('sgbd-msql'), 'SGBD-MSQL porte MySQL');
        $this->assertSame('pgsql', Sgbd::engineForOffer('sgbd-pgsql'), 'SGBD-PGSQL porte PostgreSQL');
        $this->assertSame(['sgbd-msql', 'sgbd-pgsql'], Sgbd::offers(), 'deux déclinaisons, MySQL puis PostgreSQL');
        $this->assertTrue(Sgbd::isCatalogOffer('sgbd-pgsql'), 'sgbd-pgsql est une offre du catalogue');
        $this->assertFalse(Sgbd::isCatalogOffer('base'), 'l’offre générique `base` n’existe plus');
        // Une offre de base créée hors catalogue reste provisionnable en MySQL.
        $this->assertSame('mysql', Sgbd::engineForOffer('offre-base-maison'), 'offre hors catalogue → MySQL');
        $this->assertSame('mysql', Sgbd::engineForOffer(null), 'offre inconnue → MySQL');
        $this->assertSame(['sgbd-msql'], Sgbd::catalogOffersFor('mysql'), 'offres MySQL');
        $this->assertSame(['sgbd-pgsql'], Sgbd::catalogOffersFor('postgres'), 'offres PostgreSQL (alias)');
    }

    private function testLibellesEtNormalisation(): void
    {
        $this->assertSame('SGBD-MSQL', Sgbd::label('mysql'), 'libellé MySQL');
        $this->assertSame('SGBD-PGSQL', Sgbd::label('pgsql'), 'libellé PostgreSQL');
        $this->assertSame('SGBD-MSQL', Sgbd::label('MariaDB'), 'alias MariaDB');
        $this->assertSame('SGBD-PGSQL', Sgbd::label('postgresql'), 'alias postgresql');

        $raised = false;
        try {
            Sgbd::normalize('oracle');
        } catch (InvalidArgumentException $error) {
            $raised = true;
        }
        $this->assertTrue($raised, 'moteur hors périmètre refusé');
    }

    private function testProvisionnementReel(): void
    {
        // Les deux déclinaisons vendues sont réellement provisionnées en mode labo :
        // `mariadb`/`mysql` pour SGBD-MSQL, `psql` pour SGBD-PGSQL.
        $this->assertTrue(Sgbd::provisionable('mysql'), 'MySQL est provisionnable en mode labo');
        $this->assertTrue(Sgbd::provisionable('pgsql'), 'PostgreSQL est provisionnable en mode labo');
        $this->assertTrue(Sgbd::provisionable('postgresql'), 'alias PostgreSQL provisionnable');
        $this->assertTrue(Sgbd::provisionable('MariaDB'), 'alias MariaDB provisionnable');
        $this->assertSame(['mysql' => true, 'pgsql' => true], Sgbd::provisionableMap(), 'capacités exposées par l’API admin');
    }

    private function testCatalogue(): void
    {
        $mysql = $this->offersFrom(__DIR__ . '/../config/database.sql');
        $pgsql = $this->offersFrom(__DIR__ . '/../config/database.pgsql.sql');

        $this->assertSame(array_keys($mysql), array_keys($pgsql), 'mêmes offres dans les deux schémas');
        $this->assertCount(12, $mysql, 'catalogue : 12 offres (11 références du cahier §4.1 + mailing)');
        $this->assertFalse(isset($mysql['base']), 'l’offre générique `base` est supprimée du seed');
        $this->assertFalse(isset($mysql['m']) || isset($mysql['xxl']), 'identifiants historiques `m`/`xxl` remplacés');

        // Cahier des charges §4.1 : les cinq espaces web, leurs quotas et leurs prix HT.
        $espaces = [
            'hw-s' => ['HW-S', '5.00', '10', '3'],
            'hw-l' => ['HW-L', '10.00', '50', '10'],
            'hw-x' => ['HW-X', '20.00', '100', '30'],
            'hw-xl' => ['HW-XL', '50.00', '500', '100'],
            'hw-xxl' => ['HW-XXL', '100.00', '1000', '200'],
        ];
        foreach ($espaces as $offerId => [$nom, $prix, $espace, $courriels]) {
            foreach (['mysql' => $mysql, 'pgsql' => $pgsql] as $schema => $offers) {
                $this->assertArrayHasKey($offerId, $offers, $offerId . ' présent dans le seed ' . $schema);
                $this->assertSame('espace', $offers[$offerId]['type'], $offerId . ' : type espace');
                $this->assertSame($nom, $offers[$offerId]['nom'], $offerId . ' : nom commercial du cahier');
                $this->assertSame($prix, $offers[$offerId]['prix_ht'], $offerId . ' : prix HT du cahier');
                $this->assertSame('mensuel', $offers[$offerId]['periode'], $offerId . ' : période mensuelle');
                $this->assertSame($espace, $offers[$offerId]['espace_mo'], $offerId . ' : quota d’espace (Mo)');
                $this->assertSame($courriels, $offers[$offerId]['courriels'], $offerId . ' : boîtes mail incluses');
            }
            $this->assertSame($mysql[$offerId], $pgsql[$offerId], $offerId . ' : ligne identique dans les deux schémas');
        }

        // Les autres références du cahier des charges restent présentes.
        foreach (['sd-s', 'sd-l', 'sd-x', 'domaine'] as $offerId) {
            $this->assertArrayHasKey($offerId, $mysql, $offerId . ' présent au catalogue');
        }

        foreach (['sgbd-msql' => 'mysql', 'sgbd-pgsql' => 'pgsql'] as $offerId => $engine) {
            $this->assertArrayHasKey($offerId, $mysql, 'offre « ' . $offerId . ' » présente dans le seed MySQL');
            $this->assertArrayHasKey($offerId, $pgsql, 'offre « ' . $offerId . ' » présente dans le seed PostgreSQL');
            $this->assertSame('base', $mysql[$offerId]['type'], $offerId . ' : type base');
            $this->assertSame('10.00', $mysql[$offerId]['prix_ht'], $offerId . ' : 10 €/mois (CDC §4.1)');
            $this->assertSame('mensuel', $mysql[$offerId]['periode'], $offerId . ' : période mensuelle');
            $this->assertSame('1', $mysql[$offerId]['bases'], $offerId . ' : une base par unité');
            $this->assertSame(Sgbd::label($engine), $mysql[$offerId]['nom'], $offerId . ' : nom commercial');
            $this->assertSame($mysql[$offerId], $pgsql[$offerId], 'ligne identique dans les deux schémas');
        }

        // Toute offre de type base du seed doit porter un moteur connu.
        foreach ($mysql as $offerId => $offer) {
            if ($offer['type'] !== 'base') {
                continue;
            }
            $this->assertTrue(Sgbd::isCatalogOffer($offerId), 'offre de base « ' . $offerId . ' » reconnue par Sgbd');
        }
    }

    private function testMigrations(): void
    {
        $migrations = [
            __DIR__ . '/../config/migrations/2026-12-26-sgbd-offers.sql' => "ON DUPLICATE KEY UPDATE",
            __DIR__ . '/../config/migrations/2026-12-26-sgbd-offers.pgsql.sql' => "ON CONFLICT (id) DO UPDATE",
        ];
        foreach ($migrations as $path => $upsert) {
            $this->assertTrue(is_file($path), 'migration présente : ' . basename($path));
            $sql = (string) file_get_contents($path);
            $this->assertContains($upsert, $sql, basename($path) . ' : upsert idempotent');
            $this->assertContains("'sgbd-msql'", $sql, basename($path) . ' : ajoute SGBD-MSQL');
            $this->assertContains("'sgbd-pgsql'", $sql, basename($path) . ' : ajoute SGBD-PGSQL');
            // Reprise des trois tables qui référencent l'ancienne offre générique.
            foreach (['services', 'commande_lignes', 'facture_lignes'] as $table) {
                $this->assertTrue(
                    (bool) preg_match('/UPDATE\s+`?' . $table . '`?\s+SET\s+`?offre_id`?\s*=\s*\'sgbd-msql\'/', $sql),
                    basename($path) . ' : reprise historique de la table ' . $table
                );
            }
            $this->assertTrue(
                (bool) preg_match('/DELETE FROM\s+`?offres`?\s+WHERE\s+`?id`?\s*=\s*\'base\'/', $sql),
                basename($path) . ' : suppression de l’offre générique `base`'
            );
        }
    }

    /**
     * Une base de recette créée avant les migrations garde l'ancien catalogue.
     * `--init-db` doit donc appliquer les migrations après l'import, et
     * `--migrate` doit permettre de le faire sans réimporter le seed.
     */
    private function testApplicationMigrations(): void
    {
        $path = __DIR__ . '/../../../test_all.sh';
        $this->assertTrue(is_file($path), 'test_all.sh présent à la racine du dépôt');
        $script = (string) file_get_contents($path);

        $this->assertContains('--migrate', $script, 'option --migrate documentée et acceptée');
        $this->assertContains('apply_migrations()', $script, 'fonction apply_migrations définie');
        $this->assertTrue(
            (bool) preg_match('/run_step "Initialisation de la base de données" import_database\s*\n\s*run_step "Application des migrations de données" apply_migrations/', $script),
            '--init-db applique les migrations juste après l’import du schéma'
        );
        $this->assertContains('"$file" != *.pgsql.sql', $script, 'moteur MySQL : les variantes PostgreSQL sont exclues');
        $this->assertContains('"$dir"/*.pgsql.sql', $script, 'moteur PostgreSQL : seules les variantes .pgsql.sql sont jouées');
        $this->assertContains('--database="$db_name"', $script, 'migration MySQL appliquée à la base de l’application');
        $this->assertContains('--set ON_ERROR_STOP=1', $script, 'migration PostgreSQL arrêtée à la première erreur');
        $this->assertContains('PDO_EXTENSION="pdo_pgsql"', $script, 'extension PDO vérifiée selon le moteur');
    }

    /**
     * Offres de démonstration lues dans un script de schéma, sans connexion.
     *
     * @return array<string, array{type: string, nom: string, prix_ht: string, periode: string, espace_mo: string, courriels: string, bases: string}>
     */
    private function offersFrom(string $path): array
    {
        $raw = (string) file_get_contents($path);
        $offers = [];
        $pattern = "/^\s*\('([a-z0-9-]+)', '([a-z]+)', '((?:[^']|'')*)', '((?:[^']|'')*)', ([0-9.]+), '([a-z]+)', (\d+), (\d+), (\d+), (\d+)'?\)/m";
        if (!preg_match_all($pattern, $raw, $matches, PREG_SET_ORDER)) {
            return $offers;
        }
        foreach ($matches as $match) {
            $offers[$match[1]] = [
                'type' => $match[2],
                'nom' => $match[3],
                'prix_ht' => $match[5],
                'periode' => $match[6],
                'espace_mo' => $match[7],
                'courriels' => $match[8],
                'bases' => $match[9],
            ];
        }
        return $offers;
    }
}
