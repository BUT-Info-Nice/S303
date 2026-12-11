<?php
/**
 * TestCase.php — Framework de test PHP maison (sans PHPUnit)
 * Petites classes de base pour écrire les tests de cybersécurité.
 */
abstract class TestCase
{
    public int $passed = 0;
    public int $failed = 0;
    public array $failures = [];

    abstract public function run(): void;

    protected function setUp(): void {}
    protected function tearDown(): void {}

    protected function assertTrue(bool $condition, string $message = ''): void
    {
        if ($condition) {
            $this->passed++;
        } else {
            $this->failed++;
            $this->failures[] = 'FAIL: ' . $message;
        }
    }

    protected function assertFalse(bool $condition, string $message = ''): void
    {
        $this->assertTrue(!$condition, $message);
    }

    protected function assertSame($expected, $actual, string $message = ''): void
    {
        $this->assertTrue($expected === $actual, $message . ' (attendu: ' . var_export($expected, true) . ', obtenu: ' . var_export($actual, true) . ')');
    }

    protected function assertNotSame($expected, $actual, string $message = ''): void
    {
        $this->assertTrue($expected !== $actual, $message . ' (différence attendue avec: ' . var_export($expected, true) . ')');
    }

    protected function assertCount(int $expected, array $actual, string $message = ''): void
    {
        $this->assertSame($expected, count($actual), $message);
    }

    protected function assertArrayHasKey($key, array $actual, string $message = ''): void
    {
        $this->assertTrue(array_key_exists($key, $actual), $message . ' (clé attendue: ' . var_export($key, true) . ')');
    }

    protected function assertContains(string $needle, string $haystack, string $message = ''): void
    {
        $this->assertTrue(str_contains($haystack, $needle), $message . ' (cherché: ' . $needle . ')');
    }

    protected function assertNotContains(string $needle, string $haystack, string $message = ''): void
    {
        $this->assertFalse(str_contains($haystack, $needle), $message . ' (interdit: ' . $needle . ')');
    }

    protected function assertThrows(callable $fn, string $message = ''): void
    {
        try {
            $fn();
            $this->assertFalse(true, $message . ' (aucune exception levée)');
        } catch (Throwable $e) {
            $this->assertTrue(true, $message);
        }
    }

    public function summary(): string
    {
        $total = $this->passed + $this->failed;
        $status = $this->failed === 0 ? '✅ SUCCESS' : '❌ FAILURES';
        return "[{$status}] {$this->passed}/{$total} tests passés\n";
    }
}
