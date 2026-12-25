<?php
/** In-app notifications scoped to the authenticated client; this is not email delivery. */
class ClientNotificationController extends Controller
{
    public function index(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $query = Database::instance()->prepare(
            'SELECT id, title, message, created_at, read_at FROM client_notifications WHERE client_id = ? ORDER BY created_at DESC, id DESC'
        );
        $query->execute([(int) $client['id']]);
        $notifications = $query->fetchAll(PDO::FETCH_ASSOC);
        $unread = 0;
        foreach ($notifications as &$notification) {
            $notification['id'] = (int) $notification['id'];
            $notification['read'] = $notification['read_at'] !== null;
            if (!$notification['read']) $unread++;
        }
        unset($notification);
        $this->json(['notifications' => $notifications, 'unread_count' => $unread]);
    }

    public function markRead(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $this->requireCsrf();
        $id = filter_var($params['id'] ?? null, FILTER_VALIDATE_INT);
        if ($id === false || $id < 1) $this->error('Notification introuvable.', 404);

        $db = Database::instance();
        $update = $db->prepare('UPDATE client_notifications SET read_at = COALESCE(read_at, CURRENT_TIMESTAMP) WHERE id = ? AND client_id = ?');
        $update->execute([(int) $id, (int) $client['id']]);
        if ($update->rowCount() === 0) {
            $check = $db->prepare('SELECT id FROM client_notifications WHERE id = ? AND client_id = ?');
            $check->execute([(int) $id, (int) $client['id']]);
            if (!$check->fetchColumn()) $this->error('Notification introuvable.', 404);
        }
        $query = $db->prepare('SELECT id, title, message, created_at, read_at FROM client_notifications WHERE id = ? AND client_id = ?');
        $query->execute([(int) $id, (int) $client['id']]);
        $notification = $query->fetch(PDO::FETCH_ASSOC);
        $notification['id'] = (int) $notification['id'];
        $notification['read'] = true;
        $this->json(['notification' => $notification]);
    }
}
