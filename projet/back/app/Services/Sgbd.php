<?php
/**
 * Sgbd.php — déclinaisons SGBD du catalogue (cahier des charges §4.1).
 *
 * Le cahier des charges vend un service de base de données par unité commandée,
 * avec deux déclinaisons distinctes : `SGBD-MSQL` (MySQL) et `SGBD-PGSQL`
 * (PostgreSQL), 10 €/mois chacune. Chaque unité commandée crée donc **un**
 * service `type = base` et **une** base cliente (`sae_c<client>_s<service>`),
 * avec son compte SGBD.
 *
 * Les deux déclinaisons sont provisionnables en mode labo : le provisionneur
 * local crée la base et le compte sur le moteur commandé (`mariadb`/`mysql` pour
 * SGBD-MSQL, `psql` pour SGBD-PGSQL). La capacité est exposée par
 * `provisionable()` / `provisionableMap()` pour que l'admin et les tests
 * décrivent exactement ce qui est réalisé.
 */
final class Sgbd
{
    public const MYSQL = 'mysql';
    public const PGSQL = 'pgsql';
    public const ENGINES = [self::MYSQL, self::PGSQL];

    /** Offres du catalogue -> moteur, dans l'ordre du cahier des charges. */
    private const OFFRE_ENGINES = [
        'sgbd-msql' => self::MYSQL,
        'sgbd-pgsql' => self::PGSQL,
    ];

    /** @return list<string> identifiants d'offres SGBD, MySQL puis PostgreSQL */
    public static function offers(): array
    {
        return array_keys(self::OFFRE_ENGINES);
    }

    /**
     * Moteur porté par une offre `type = base`.
     * Une offre de base créée hors catalogue (bouton « ajouter une offre ») est
     * traitée comme MySQL, moteur historique du laboratoire.
     */
    public static function engineForOffer(?string $offreId): string
    {
        return self::OFFRE_ENGINES[trim((string) $offreId)] ?? self::MYSQL;
    }

    /** Vrai si l'offre est une des déclinaisons SGBD du catalogue. */
    public static function isCatalogOffer(?string $offreId): bool
    {
        return isset(self::OFFRE_ENGINES[trim((string) $offreId)]);
    }

    /** @return list<string> */
    public static function catalogOffersFor(string $engine): array
    {
        $engine = self::normalize($engine);
        return array_keys(array_filter(self::OFFRE_ENGINES, static fn (string $value): bool => $value === $engine));
    }

    public static function normalize(string $engine): string
    {
        $candidate = strtolower(trim($engine));
        if ($candidate === 'mariadb') {
            $candidate = self::MYSQL;
        }
        if (in_array($candidate, ['postgres', 'postgresql'], true)) {
            $candidate = self::PGSQL;
        }
        if (!in_array($candidate, self::ENGINES, true)) {
            throw new InvalidArgumentException('SGBD non pris en charge : « ' . $engine . ' ».');
        }
        return $candidate;
    }

    /** Libellé commercial du moteur, identique aux noms d'offres du catalogue. */
    public static function label(string $engine): string
    {
        return self::normalize($engine) === self::PGSQL ? 'SGBD-PGSQL' : 'SGBD-MSQL';
    }

    /** Création physique possible en mode labo : MySQL et PostgreSQL. */
    public static function provisionable(string $engine): bool
    {
        return in_array(self::normalize($engine), self::ENGINES, true);
    }

    /**
     * État exposé par l'API d'administration : capacité réelle par moteur.
     *
     * @return array{mysql: bool, pgsql: bool}
     */
    public static function provisionableMap(): array
    {
        return [
            self::MYSQL => self::provisionable(self::MYSQL),
            self::PGSQL => self::provisionable(self::PGSQL),
        ];
    }
}
