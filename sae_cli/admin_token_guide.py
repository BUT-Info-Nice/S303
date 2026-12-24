"""Short, presentation-ready explanation of the administrator bearer token."""


def admin_token_guide() -> None:
    print("""
=== Jeton d’administration — fonctionnement et explication ===

Réponse courte à présenter :
« L’application ne fabrique pas le jeton et ne le stocke pas dans Git. L’administrateur
crée un secret aléatoire côté serveur (par exemple avec `openssl rand -hex 32`), le
configure dans l’environnement Apache sous FACTURE_ADMIN_TOKEN, puis le communique
par un canal sûr à l’opérateur. Pour chaque appel API d’administration, le navigateur
l’envoie dans l’en-tête Authorization: Bearer. AdminAccess compare la valeur reçue à
celle du serveur avec hash_equals; sans configuration ou jeton valide, l’API refuse
l’accès. »

À distinguer :
- FACTURE_ADMIN_TOKEN est le secret d’accès à l’API; il ne doit pas être écrit dans
  le dépôt, le JavaScript, un document public ou une capture d’écran.
- ADMIN_DEMO_SHOW_TOKEN ne crée pas et ne remplace pas le jeton. C’est un opt-in
  temporaire d’affichage. La vue ne le révèle que si HTTPS est actif, si REMOTE_ADDR
  est exactement l’IP Tailscale configurée dans ADMIN_DEMO_ALLOWED_IP, si cette IP
  appartient à la plage Tailscale IPv4 et si FACTURE_ADMIN_TOKEN existe.
- Pour une démo, désactiver ensuite ADMIN_DEMO_SHOW_TOKEN. Garder le secret dans la
  configuration protégée du serveur; le renouveler en générant un nouveau secret et
  en mettant à jour cette configuration de manière contrôlée.
- Les identifiants de démonstration des pages Connexion/Inscription ont un opt-in
  séparé : ADMIN_DEMO_SHOW_CREDENTIALS=1, ADMIN_DEMO_CLIENT_EMAIL et
  ADMIN_DEMO_CLIENT_PASSWORD. Ils ne sont rendus que sur HTTPS depuis l’IP Tailscale
  exacte autorisée; ils ne sont jamais inscrits dans les fichiers front-end.

Commande de génération (affiche une valeur secrète dans le terminal; ne pas la coller
à l’écran, dans un rapport ou dans le dépôt) :
  openssl rand -hex 32

Le résultat est un secret aléatoire de 256 bits encodé en hexadécimal. La génération
se fait une fois côté administrateur; l’application le lit depuis l’environnement.
""")
