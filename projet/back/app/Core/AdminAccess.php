<?php
/** Token gate for internal billing operations. Configure FACTURE_ADMIN_TOKEN outside the repository. */
class AdminAccess
{
    public static function require(Request $request): void
    {
        $expected = (string) getenv('FACTURE_ADMIN_TOKEN');
        $headers = array_change_key_case($request->headers, CASE_LOWER);
        $authorization = (string) ($headers['authorization'] ?? '');
        $provided = str_starts_with($authorization, 'Bearer ') ? substr($authorization, 7) : '';
        if ($expected === '') {
            Response::error('Administration de facturation non configurée.', 503);
        }
        if ($provided === '' || !hash_equals($expected, $provided)) {
            Response::error('Accès administrateur refusé.', 403);
        }
    }
}
