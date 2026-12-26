<?php
/**
 * HostingCredentialsTest — identifiants du compte d'hébergement (CDC §4.3).
 *
 * Vérifie, sans base de données et sans appeler le helper privilégié, la
 * projection faite par `Provisionner` entre la réponse du helper et ce que voit
 * le client :
 *  - les mots de passe générés par le helper (compte d'hébergement, boîtes mail)
 *    sont renvoyés une seule fois dans `provisioning_credentials` ;
 *  - ils ne sont jamais persistés dans `services.ressource` ni journalisés ;
 *  - le compte d'hébergement conserve son login, son hôte SFTP, son chemin et sa
 *    racine web, pour que le client retrouve son accès après la commande.
 */
final class HostingCredentialsTest extends TestCase
{
    public function run(): void
    {
        $this->setUp();
        $this->testCompteHebergementFourniAvecMotDePasse();
        $this->testSecretsRetiresDesRessourcesPersistees();
        $this->testSecretsImbriquesEtOrdreConserves();
        $this->testEspaceDeSauvegardeFourniAvecSonAcces();
        $this->testResultatsSansMotDePasseIgnores();
        $this->tearDown();
    }

    private function resultatHebergement(): array
    {
        return [
            'account' => 'saec81s7',
            'document_root' => '/var/www/sae/tenants/saec81s7/public',
            'hostname' => 'c81-s7.dataminer.sae.fr',
            'sftp_host' => 'c81-s7.dataminer.sae.fr',
            'sftp_path' => '/public',
            'quota_mb' => 50,
            'password' => 'mot-de-passe-initial-aleatoire',
        ];
    }

    private function resultatHebergementAvecSauvegarde(): array
    {
        return $this->resultatHebergement() + [
            'backup_account' => 'saec81s7b',
            'backup_path' => '/var/backups/sae/clients/saec81s7',
            'backup_sftp_host' => 'c81-s7.dataminer.sae.fr',
            'backup_sftp_path' => '/',
            'backup_retention_days' => 180,
            'backup_password' => 'secret-sauvegarde-initial',
        ];
    }

    private function resultatBoite(string $suffixe = 'm1'): array
    {
        return [
            'address' => 'saec81s7' . $suffixe . '@dataminer.sae.fr',
            'username' => 'saec81s7' . $suffixe,
            'mailbox_index' => 1,
            'quota_mb' => 1024,
            'password' => 'secret-boite-' . $suffixe,
        ];
    }

    private function testCompteHebergementFourniAvecMotDePasse(): void
    {
        $credentials = Provisionner::credentialsInitiales([$this->resultatHebergement()]);
        $this->assertCount(1, $credentials, 'un compte d’hébergement créé fournit un identifiant');
        $this->assertSame('saec81s7', $credentials[0]['account'], 'login du compte d’hébergement');
        $this->assertSame(
            'c81-s7.dataminer.sae.fr',
            $credentials[0]['sftp_host'],
            'hôte SFTP communiqué au client'
        );
        $this->assertSame('/public', $credentials[0]['sftp_path'], 'chemin initial dans le chroot');
        $this->assertSame(
            'mot-de-passe-initial-aleatoire',
            $credentials[0]['password'],
            'mot de passe initial transmis une seule fois'
        );

        $boite = Provisionner::credentialsInitiales([$this->resultatBoite()]);
        $this->assertCount(1, $boite, 'une boîte mail créée fournit aussi son mot de passe');
        $this->assertSame('saec81s7m1', $boite[0]['username'], 'login de la boîte mail');
    }

    private function testSecretsRetiresDesRessourcesPersistees(): void
    {
        $resultats = [$this->resultatHebergement(), $this->resultatBoite()];
        $persistes = Provisionner::ressourcesSansSecrets($resultats);

        $this->assertCount(2, $persistes, 'les deux ressources sont conservées');
        foreach ($persistes as $index => $ressource) {
            $this->assertFalse(
                array_key_exists('password', $ressource),
                'aucun mot de passe persisté (ressource ' . $index . ')'
            );
        }
        $this->assertSame('saec81s7', $persistes[0]['account'], 'le login reste consultable');
        $this->assertSame(
            '/var/www/sae/tenants/saec81s7/public',
            $persistes[0]['document_root'],
            'la racine web reste consultable'
        );
        $this->assertSame(50, $persistes[0]['quota_mb'], 'le quota appliqué reste consultable');
        $this->assertSame(
            'saec81s7m1@dataminer.sae.fr',
            $persistes[1]['address'],
            'l’adresse de la boîte reste consultable'
        );
        // Les résultats d'origine ne sont pas modifiés par la projection.
        $this->assertSame(
            'mot-de-passe-initial-aleatoire',
            $resultats[0]['password'],
            'la projection ne doit pas détruire l’entrée'
        );
    }

    private function testSecretsImbriquesEtOrdreConserves(): void
    {
        $resultats = [
            ['account' => 'saec81s7', 'password' => 'secret-1', 'détails' => ['password' => 'secret-imbriqué', 'ok' => true]],
            ['address' => 'a@b.fr', 'password' => 'secret-2'],
            ['compte' => 'sans-secret', 'détails' => ['password' => 'secret-3']],
        ];
        $persistes = Provisionner::ressourcesSansSecrets($resultats);

        $this->assertSame('saec81s7', $persistes[0]['account'], 'première ressource conservée');
        $this->assertSame('a@b.fr', $persistes[1]['address'], 'seconde ressource conservée');
        $this->assertSame('sans-secret', $persistes[2]['compte'], 'troisième ressource conservée');
        $this->assertFalse(isset($persistes[0]['password']), 'secret de premier niveau retiré');
        $this->assertFalse(isset($persistes[0]['détails']['password']), 'secret imbriqué retiré');
        $this->assertTrue($persistes[0]['détails']['ok'], 'les autres champs imbriqués sont conservés');
        $this->assertFalse(isset($persistes[1]['password']), 'secret de boîte retiré');
        $this->assertFalse(isset($persistes[2]['détails']['password']), 'secret imbriqué retiré (sans login)');
        $this->assertSame(
            'secret-3',
            $resultats[2]['détails']['password'],
            'les données d’origine restent intactes'
        );
        $encodé = json_encode($persistes, JSON_UNESCAPED_UNICODE);
        $this->assertNotContains('secret-1', (string) $encodé, 'aucun mot de passe ne doit rester dans le JSON persisté');
        $this->assertNotContains('secret-imbriqué', (string) $encodé, 'aucun secret imbriqué dans le JSON persisté');
        $this->assertNotContains('secret-3', (string) $encodé, 'aucun secret imbriqué dans le JSON persisté');
    }

    /**
     * CDC §3.1/§4.2 : l'espace de sauvegarde est livré avec son compte, son
     * chemin, sa rétention et son mot de passe — jamais persisté.
     */
    private function testEspaceDeSauvegardeFourniAvecSonAcces(): void
    {
        $resultat = $this->resultatHebergementAvecSauvegarde();
        $credentials = Provisionner::credentialsInitiales([$resultat]);
        $this->assertCount(1, $credentials, 'l’espace de sauvegarde accompagne les identifiants');
        $this->assertSame('saec81s7b', $credentials[0]['backup_account'], 'compte de sauvegarde');
        $this->assertSame('/', $credentials[0]['backup_sftp_path'], 'racine SFTP des sauvegardes');
        $this->assertSame(180, $credentials[0]['backup_retention_days'], 'six mois de rétention');
        $this->assertSame(
            'secret-sauvegarde-initial',
            $credentials[0]['backup_password'],
            'mot de passe de l’accès sauvegarde transmis une seule fois'
        );

        $persistes = Provisionner::ressourcesSansSecrets([$resultat]);
        $this->assertFalse(
            array_key_exists('backup_password', $persistes[0]),
            'le mot de passe des sauvegardes ne doit jamais être persisté'
        );
        $this->assertFalse(
            array_key_exists('password', $persistes[0]),
            'le mot de passe d’hébergement ne doit jamais être persisté'
        );
        $this->assertSame('saec81s7b', $persistes[0]['backup_account'], 'le compte reste consultable');
        $this->assertSame(
            '/var/backups/sae/clients/saec81s7',
            $persistes[0]['backup_path'],
            'l’espace réservé reste consultable'
        );
        $encodé = (string) json_encode($persistes, JSON_UNESCAPED_UNICODE);
        $this->assertNotContains('secret-sauvegarde-initial', $encodé, 'aucun secret de sauvegarde persisté');
    }

    private function testResultatsSansMotDePasseIgnores(): void
    {
        $nouveauSauvegardeSeule = ['account' => 'saec81s7',
                                   'backup_account' => 'saec81s7b',
                                   'backup_password' => 'secret-sauvegarde'];
        $this->assertCount(
            1,
            Provisionner::credentialsInitiales([$nouveauSauvegardeSeule]),
            'un compte existant dont l’espace de sauvegarde vient d’être créé reçoit cet accès'
        );
        $sansSecret = ['account' => 'saec81s7', 'quota_mb' => 50];
        $vide = ['account' => 'saec81s7', 'password' => ''];
        $this->assertCount(
            0,
            Provisionner::credentialsInitiales([$sansSecret, $vide]),
            'un compte existant sans nouveau mot de passe ne produit aucun identifiant'
        );
        $this->assertCount(
            2,
            Provisionner::ressourcesSansSecrets([$sansSecret, $vide]),
            'les ressources restent persistées même sans secret'
        );
    }
}
