<?php
/** Shared server-rendered site header. Set $sitePage, $siteAudience and $siteSearch before including. */
$sitePage = isset($sitePage) ? (string) $sitePage : '';
$siteAudience = isset($siteAudience) ? (string) $siteAudience : 'public';
$siteSearch = isset($siteSearch) ? (bool) $siteSearch : true;
$isClientAudience = $siteAudience === 'client';
$headerTagline = $isClientAudience ? 'Espace client' : 'Société de Data Mining';
$headerLinks = [
    'home' => ['Accueil', '/'],
    'offers' => ['Offres', '/offres'],
    'servers' => ['Serveurs', '/serveurs'],
    'domains' => ['Domaines', '/domaines'],
    'docs' => ['Docs', '/docs'],
    'contact' => ['Contact', '/contact'],
];
$clientDestination = $sitePage === 'dashboard' ? '/espace-client/tableau-de-bord' : '/espace-client';
$clientIsCurrent = in_array($sitePage, ['login', 'dashboard'], true);
?>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="/" aria-label="DataMining — Accueil">
      <span class="mono">DM</span>
      <span class="brand-copy"><b>DataMining</b><span><?= htmlspecialchars($headerTagline, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></span></span>
    </a>
    <nav class="primary-nav" aria-label="Navigation principale">
      <?php foreach ($headerLinks as $key => [$label, $href]): ?>
        <a href="<?= htmlspecialchars($href, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?>"<?= $sitePage === $key ? ' aria-current="page"' : '' ?>><?= htmlspecialchars($label, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></a>
      <?php endforeach; ?>
      <a href="/admin" class="btn btn-secondary btn-sm nav-admin"<?= $sitePage === 'admin' ? ' aria-current="page"' : '' ?>>Administration</a>
      <a href="<?= htmlspecialchars($clientDestination, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?>" class="btn btn-primary btn-sm nav-client"<?= $clientIsCurrent ? ' aria-current="page"' : '' ?>>Espace client</a>
    </nav>
    <div class="top-actions">
      <a class="cart-shortcut" data-cart-shortcut href="/espace-client/commande" aria-label="Panier" title="Panier">
        <svg class="icon cart-icon-outline" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="9" cy="21" r="1"></circle><circle cx="20" cy="21" r="1"></circle>
          <path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"></path>
        </svg>
        <svg class="icon cart-icon-filled" viewBox="0 0 24 24" hidden aria-hidden="true">
          <path fill="currentColor" d="M2 2h3l.5 2H23l-2.3 9.6a2.2 2.2 0 0 1-2.1 1.7H9a2.2 2.2 0 0 1-2.1-1.8L5 4H2V2Zm6.8 15.5a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6Zm10 0a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6Z" />
        </svg>
        <span class="cart-count" data-cart-count hidden></span>
      </a>
      <a class="notification-shortcut" data-notification-shortcut href="/espace-client/tableau-de-bord#notifications" aria-label="Notifications" title="Notifications">
        <svg class="icon icon-bell" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9ZM10 21h4"></path>
        </svg>
        <span class="notification-count-bubble" id="notification-count" data-notification-count hidden></span>
      </a>
      <?php if ($siteSearch): ?>
        <label class="top-search">
          <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="11" cy="11" r="8"></circle><path d="m21 21-4.3-4.3"></path>
          </svg>
          <input type="search" id="global-search" placeholder="Rechercher" aria-label="Rechercher un service">
          <div class="search-results" id="search-results" hidden></div>
        </label>
      <?php endif; ?>
      <button class="btn btn-secondary btn-sm" data-theme-toggle title="Basculer le thème" aria-label="Basculer le thème">
        <svg class="icon icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="4"></circle><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41-1.41M19.07 4.93l-1.41 1.41"></path>
        </svg>
        <svg class="icon icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:none" aria-hidden="true">
          <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"></path>
        </svg>
      </button>
    </div>
  </div>
</header>
