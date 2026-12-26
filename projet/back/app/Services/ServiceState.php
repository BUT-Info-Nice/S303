<?php
/**
 * ServiceState — applique un statut de service au système, jamais seulement en base.
 *
 * L'écart constaté jusqu'au 26/12/2026 : `services.statut` passait à `suspendu`
 * (à la main ou à la troisième relance d'impayé) et le site continuait d'être
 * servi. Ce point unique décide donc ce qui doit être fait côté serveur :
 *
 * - simulation (`SAE_PROVISIONING_MODE` absent) : rien n'est appliqué, la base
 *   reste la seule trace, comme avant ;
 * - service jamais provisionné (pas de `provisioned_resources`) : rien non plus ;
 * - service provisionné en mode système : le helper root réécrit le vhost (site
 *   refusé en 403 avec une page d'explication) et retire ou rétablit l'accès SFTP.
 *
 * Les appelants décident du sort de l'erreur : l'API d'administration répond 502
 * et laisse le statut inchangé ; la relance de facture n'enregistre rien si le
 * système refuse, pour ne pas tracer une suspension qui n'a pas eu lieu.
 */
final class ServiceState
{
    public static function apply(array $service, string $status): void
    {
        if (!SystemProvisioningGateway::enabled()) {
            return;
        }
        $resource = json_decode((string) ($service['ressource'] ?? ''), true);
        if (!is_array($resource) || empty($resource['provisioned_resources'])) {
            return;
        }
        SystemProvisioningGateway::changeState([
            'version' => 1,
            'kind' => 'suspension',
            'client_id' => (int) $service['client_id'],
            'service_id' => (int) $service['id'],
            'state' => $status,
        ]);
    }
}
