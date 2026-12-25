<?php
/** Credit note model. */
class Avoir extends Model
{
    protected static string $table = 'avoirs';

    public function nextNumero(): string
    {
        $year = (int) date('Y');
        $next = (int) $this->query(
            'SELECT COALESCE(MAX(CAST(SUBSTRING(numero, 8) AS UNSIGNED)), 0) + 1 AS n FROM avoirs WHERE numero LIKE ?',
            ['A-' . $year . '-%']
        )->fetch()['n'];
        return 'A-' . $year . '-' . str_pad((string) $next, 4, '0', STR_PAD_LEFT);
    }
}
