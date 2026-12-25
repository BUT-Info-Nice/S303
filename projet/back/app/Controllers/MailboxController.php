<?php
/** Client-owned mailboxes and one-time password reset responses. */
class MailboxController extends Controller
{
    public function index(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $mailboxes = [];
        foreach ((new Service())->byClient((int) $client['id']) as $service) {
            if (($service['statut'] ?? '') !== 'actif') {
                continue;
            }
            foreach ($this->mailboxesFromService($service, (int) $client['id']) as $mailbox) {
                $mailboxes[] = [
                    'service_id' => (int) $service['id'],
                    'service_name' => (string) ($service['nom'] ?? 'Service'),
                    'address' => $mailbox['address'],
                    'username' => $mailbox['username'],
                    'mailbox_index' => $mailbox['mailbox_index'],
                    'quota_mb' => (int) ($mailbox['quota_mb'] ?? 1024),
                    'status' => 'active',
                ];
            }
        }
        $this->json(['mailboxes' => $mailboxes]);
    }

    public function resetPassword(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $this->requireCsrf();
        $serviceId = filter_var($params['service_id'] ?? null, FILTER_VALIDATE_INT);
        $mailboxIndex = filter_var($params['mailbox_index'] ?? null, FILTER_VALIDATE_INT);
        if (!$serviceId || !$mailboxIndex || $mailboxIndex < 1 || $mailboxIndex > 1000) {
            $this->error('Boîte mail invalide.', 422);
        }

        $service = (new Service())->find((int) $serviceId);
        if (!$service || (int) $service['client_id'] !== (int) $client['id']
            || ($service['statut'] ?? '') !== 'actif') {
            $this->error('Boîte mail introuvable.', 404);
        }
        $mailbox = null;
        foreach ($this->mailboxesFromService($service, (int) $client['id']) as $candidate) {
            if ($candidate['mailbox_index'] === (int) $mailboxIndex) {
                $mailbox = $candidate;
                break;
            }
        }
        if ($mailbox === null) {
            $this->error('Boîte mail introuvable.', 404);
        }

        $credential = SystemProvisioningGateway::provision([
            'version' => 1,
            'kind' => 'mailbox-password-reset',
            'client_id' => (int) $client['id'],
            'service_id' => (int) $service['id'],
            'mailbox_index' => (int) $mailboxIndex,
            'quota_mb' => 1024,
            'local_name' => '',
        ], true);
        if (($credential['username'] ?? null) !== $mailbox['username']
            || ($credential['address'] ?? null) !== $mailbox['address']
            || !is_string($credential['password'] ?? null)) {
            error_log('[mailboxes] reset helper returned an unexpected mailbox identity.');
            $this->error('Le mot de passe a peut-être été modifié, mais la réponse est invalide. Contactez le support.', 502);
        }

        header('Cache-Control: no-store, private');
        $this->json([
            'mailbox' => [
                'address' => $mailbox['address'],
                'username' => $mailbox['username'],
                'temporary_password' => $credential['password'],
            ],
            'message' => 'Mot de passe modifié. Copiez-le maintenant; il ne sera plus affiché.',
        ]);
    }

    /** @return list<array{address:string,username:string,mailbox_index:int,quota_mb?:int}> */
    private function mailboxesFromService(array $service, int $clientId): array
    {
        $resource = $service['ressource'] ?? null;
        if (is_string($resource)) {
            $resource = json_decode($resource, true);
        }
        if (!is_array($resource) || !is_array($resource['provisioned_resources'] ?? null)) {
            return [];
        }
        $serviceId = (int) ($service['id'] ?? 0);
        $mailboxes = [];
        foreach ($resource['provisioned_resources'] as $item) {
            if (!is_array($item) || !is_string($item['address'] ?? null)
                || !is_string($item['username'] ?? null)) {
                continue;
            }
            if (!filter_var($item['address'], FILTER_VALIDATE_EMAIL)
                || !preg_match('/^saec([0-9]+)s([0-9]+)m([1-9][0-9]*)$/D', $item['username'], $matches)
                || (int) $matches[1] !== $clientId || (int) $matches[2] !== $serviceId) {
                continue;
            }
            $index = (int) $matches[3];
            if (isset($item['mailbox_index']) && (int) $item['mailbox_index'] !== $index) {
                continue;
            }
            $mailboxes[] = [
                'address' => $item['address'],
                'username' => $item['username'],
                'mailbox_index' => $index,
                'quota_mb' => isset($item['quota_mb']) ? (int) $item['quota_mb'] : 1024,
            ];
        }
        return $mailboxes;
    }
}
