<?php

declare(strict_types=1);

require_once __DIR__ . '/TestCase.php';

/** Fail-closed checks for the privileged bridge; these never launch a process. */
final class ProvisioningGatewayTest extends TestCase
{
    public function run(): void
    {
        $oldMode = getenv('SAE_PROVISIONING_MODE');
        $oldPaymentOptIn = getenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING');
        try {
            // Empty values are deterministic in PHP CLI even when variables were unset.
            putenv('SAE_PROVISIONING_MODE=');
            putenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=');
            $this->assertFalse(SystemProvisioningGateway::enabled(), 'system mode must be off by default');
            $this->assertRejectedBeforeSpawn([], 'Le provisionnement système est désactivé.');

            putenv('SAE_PROVISIONING_MODE=system');
            $this->assertTrue(SystemProvisioningGateway::enabled(), 'system mode requires exact explicit value');
            $this->assertRejectedBeforeSpawn([], 'paiement est simulé');

            putenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=1');
            $this->assertTrue(SystemProvisioningGateway::enabled(), 'both explicit opt-ins allow entry to system mode');

            // Suspension : même fail-closed, mais un message propre à l'action.
            // L'opt-in de labo doit être retiré : laissé à `1`, la passerelle
            // appellerait réellement le helper au lieu d'être refusée avant lui.
            putenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=');
            putenv('SAE_PROVISIONING_MODE=');
            $this->assertStateRejected($this->suspensionPayload('suspendu'),
                'Le provisionnement système est désactivé.');
            putenv('SAE_PROVISIONING_MODE=system');
            $this->assertStateRejected($this->suspensionPayload('suspendu'),
                'bloquée tant que le paiement est simulé');
            putenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=1');
            $this->assertStateRejected(['version' => 1, 'kind' => 'hosting',
                'client_id' => 1, 'service_id' => 1],
                'Seule la suspension de service est acceptée');
        } finally {
            $this->restoreEnv('SAE_PROVISIONING_MODE', $oldMode);
            $this->restoreEnv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING', $oldPaymentOptIn);
        }
    }

    private function suspensionPayload(string $state): array
    {
        return ['version' => 1, 'kind' => 'suspension', 'client_id' => 9000,
                'service_id' => 7000, 'state' => $state];
    }

    private function assertStateRejected(array $payload, string $expectedMessage): void
    {
        try {
            SystemProvisioningGateway::changeState($payload);
            $this->assertFalse(true, 'changeState must reject before starting the helper');
        } catch (RuntimeException $error) {
            $this->assertContains($expectedMessage, $error->getMessage(),
                'suspension rejection reason; received: ' . $error->getMessage());
        }
    }

    private function assertRejectedBeforeSpawn(array $payload, string $expectedMessage): void
    {
        try {
            SystemProvisioningGateway::provision($payload);
            $this->assertFalse(true, 'gateway must reject before starting the helper');
        } catch (RuntimeException $error) {
            $this->assertContains(
                $expectedMessage,
                $error->getMessage(),
                'gateway rejection reason; received: ' . $error->getMessage()
            );
        }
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
