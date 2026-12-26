<?php
/**
 * SchemaParityTest.php — cohérence des deux schémas (MySQL et PostgreSQL).
 *
 * `config/database.sql` sert MySQL/MariaDB, `config/database.pgsql.sql` sert
 * PostgreSQL. Ce test ne se connecte à aucune base : il compare la liste des
 * tables et des colonnes des deux fichiers pour détecter une dérive (colonne
 * ajoutée d'un seul côté), sans quoi l'option `DB_DRIVER` casserait en silence.
 */
class SchemaParityTest extends TestCase
{
    private const IGNORED_PREFIXES = ['CONSTRAINT', 'PRIMARY', 'UNIQUE', 'KEY', 'INDEX', 'FOREIGN', 'CHECK'];

    public function run(): void
    {
        $mysql = $this->parse(__DIR__ . '/../config/database.sql', true);
        $pgsql = $this->parse(__DIR__ . '/../config/database.pgsql.sql', false);

        $this->assertCount(13, $mysql, 'tables du schéma MySQL');
        $this->assertSame(
            array_keys($mysql),
            array_keys($pgsql),
            'mêmes tables dans les deux schémas (ordre inclus)'
        );

        foreach ($mysql as $table => $columns) {
            $this->assertSame(
                array_keys($columns),
                array_keys($pgsql[$table] ?? []),
                'mêmes colonnes pour la table « ' . $table . ' »'
            );
        }

        // Garde-fous : aucune syntaxe de l'autre moteur ne doit subsister hors commentaires.
        $pgsqlRaw = $this->withoutComments(__DIR__ . '/../config/database.pgsql.sql');
        foreach (['AUTO_INCREMENT', 'ENGINE=', 'TINYINT', 'INSERT IGNORE', 'ON DUPLICATE KEY', 'ENUM('] as $mysqlOnly) {
            $this->assertNotContains($mysqlOnly, $pgsqlRaw, 'schéma PostgreSQL sans « ' . $mysqlOnly . ' »');
        }
        $this->assertNotContains('`', $pgsqlRaw, 'schéma PostgreSQL sans backtick');

        $mysqlRaw = $this->withoutComments(__DIR__ . '/../config/database.sql');
        foreach (['ON CONFLICT', 'SERIAL', 'JSONB', 'DATE_TRUNC'] as $pgsqlOnly) {
            $this->assertNotContains($pgsqlOnly, $mysqlRaw, 'schéma MySQL sans « ' . $pgsqlOnly . ' »');
        }
    }

    /** Contenu SQL sans les lignes de commentaire `--`. */
    private function withoutComments(string $path): string
    {
        $kept = [];
        foreach (preg_split('/\R/', (string) file_get_contents($path)) ?: [] as $line) {
            if (preg_match('/^\s*--/', $line)) {
                continue;
            }
            $kept[] = $line;
        }
        return implode("\n", $kept);
    }

    /**
     * Retourne [table => [colonne => type]] dans l'ordre du fichier.
     *
     * @return array<string, array<string, string>>
     */
    private function parse(string $path, bool $mysql): array
    {
        $raw = (string) file_get_contents($path);
        $lines = preg_split('/\R/', $raw) ?: [];
        $tables = [];
        $current = null;

        foreach ($lines as $line) {
            $trimmed = trim($line);
            if ($current === null) {
                if (preg_match('/^CREATE TABLE IF NOT EXISTS\s+[`"]?([A-Za-z_][A-Za-z0-9_]*)[`"]?\s*\($/i', $trimmed, $matches)) {
                    $current = $matches[1];
                    $tables[$current] = [];
                }
                continue;
            }
            if ($trimmed === '') {
                continue;
            }
            if ($trimmed[0] === ')' || $trimmed === ');') {
                $current = null;
                continue;
            }
            $identifier = $mysql
                ? '/^`([A-Za-z_][A-Za-z0-9_]*)`\s+(.+?),?$/'
                : '/^"?([A-Za-z_][A-Za-z0-9_]*)"?\s+(.+?),?$/';
            if (!preg_match($identifier, $trimmed, $matches)) {
                continue;
            }
            $column = $matches[1];
            $upper = strtoupper($column);
            if (in_array($upper, self::IGNORED_PREFIXES, true)) {
                continue;
            }
            $tables[$current][$column] = trim($matches[2], ", \t");
        }

        return $tables;
    }
}
