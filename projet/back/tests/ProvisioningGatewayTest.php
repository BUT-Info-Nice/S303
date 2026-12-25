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
        } finally {
            $this->restoreEnv('SAE_PROVISIONING_MODE', $oldMode);
            $this->restoreEnv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING', $oldPaymentOptIn);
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
