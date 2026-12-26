<?php

declare(strict_types=1);

require_once __DIR__ . '/TestCase.php';

/**
 * `ServiceState` : le seul endroit qui décide d'un effet système sur un statut.
 *
 * Ces contrôles n'exécutent jamais le helper : ils vérifient les cas où il ne doit
 * pas être appelé (simulation, service non provisionné) et le refus explicite
 * quand le mode système est actif sans opt-in de labo.
 */
final class ServiceStateTest extends TestCase
{
    public function run(): void
    {
        $oldMode = getenv('SAE_PROVISIONING_MODE');
        $oldPaymentOptIn = getenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING');
        $provisioned = ['id' => 12, 'client_id' => 34, 'ressource' => json_encode([
            'provisioned_resources' => [['account' => 'saec34s12']],
        ])];
        $unprovisioned = ['id' => 12, 'client_id' => 34, 'ressource' => '{}'];
        try {
            putenv('SAE_PROVISIONING_MODE=');
            putenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=');
            $this->assertTrue($this->applies($provisioned),
                'en simulation, aucun effet système n\'est attendu (et rien ne doit échouer)');

            putenv('SAE_PROVISIONING_MODE=system');
            $this->assertTrue($this->applies($unprovisioned),
                'un service jamais provisionné ne déclenche aucun appel système');
            $this->assertTrue($this->applies(['id' => 12, 'client_id' => 34, 'ressource' => null]),
                'une ressource absente est traitée comme non provisionnée');

            $refused = false;
            try {
                ServiceState::apply($provisioned, 'suspendu');
            } catch (RuntimeException $error) {
                $refused = str_contains($error->getMessage(), 'paiement est simulé');
            }
            $this->assertTrue($refused,
                'un service provisionné doit atteindre la passerelle et être refusé sans opt-in');

            putenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=1');
            $this->assertTrue(str_contains($this->gatewaySource(), "'kind' => 'suspension'"),
                'la passerelle reçoit bien une demande de suspension');
            // `$status` doit rester littéral : dans une chaîne à guillemets doubles,
            // PHP l'interpolerait et signalerait une variable indéfinie.
            $transmitted = "'state' => " . '$status';
            $this->assertTrue(str_contains($this->gatewaySource(), $transmitted),
                'le statut demandé est transmis à la passerelle');
        } finally {
            $this->restoreEnv('SAE_PROVISIONING_MODE', $oldMode);
            $this->restoreEnv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING', $oldPaymentOptIn);
        }
    }

    /** Vrai si l'application se termine sans lever d'exception. */
    private function applies(array $service): bool
    {
        try {
            ServiceState::apply($service, 'suspendu');
            return true;
        } catch (Throwable $error) {
            return false;
        }
    }

    private function gatewaySource(): string
    {
        return (string) file_get_contents(__DIR__ . '/../app/Services/ServiceState.php');
    }

    private function restoreEnv(string $name, string|false $value): void
    {
        if ($value === false) {
            putenv($name);
            return;
        }
        putenv($name . '=' . $value);
    }
}
