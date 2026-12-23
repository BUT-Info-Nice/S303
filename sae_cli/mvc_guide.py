"""Interactive, repository-grounded explanation of the project's MVC architecture."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MVCSection:
    title: str
    body: str


SECTIONS: tuple[MVCSection, ...] = (
    MVCSection("Vue d’ensemble : le MVC réellement livré", """Le projet est une application web en deux parties, sans framework applicatif :

Navigateur (Vue HTML/CSS/JavaScript)
  → API JSON PHP (routes → contrôleurs → modèles/services)
  → PDO → MariaDB/MySQL

La Vue est exécutée dans le navigateur. Le backend PHP ne rend pas les pages HTML : il renvoie principalement du JSON (et le PDF des factures). On peut donc présenter le projet comme un MVC adapté à une API REST, mais pas comme un MVC serveur classique avec des templates PHP rendus côté serveur."""),
    MVCSection("M — Modèle et données", """Rôle : représenter l’accès aux données et effectuer les opérations de persistance.

Code réellement présent :
  - projet/back/app/Models/Client.php, Offre.php, Commande.php, Service.php,
    Domaine.php, Facture.php et Avoir.php : modèles des objets principaux.
  - projet/back/app/Core/Model.php : classe de base (PDO, requêtes préparées,
    find/all/create/update/delete).
  - projet/back/app/Core/Database.php : connexion PDO singleton vers MariaDB/MySQL.
  - projet/back/config/database.sql : tables, colonnes, clés, index et données de démo.

Exemple : Offre::allActifs() lit les offres actives; les contrôleurs utilisent ensuite le résultat pour former la réponse API. Les valeurs des requêtes sont paramétrées par PDO.

Nuance : tous les accès SQL ne passent pas encore par les modèles; certaines requêtes d’administration sont dans les contrôleurs."""),
    MVCSection("C — Contrôleur et routage HTTP", """Rôle : recevoir la requête, appeler les règles/données nécessaires, puis choisir la réponse HTTP.

Code réellement présent :
  - projet/back/public/index.php : point d’entrée PHP, configuration, routes API et dispatch.
  - projet/back/app/Core/Request.php : méthode, URI, paramètres, JSON et en-têtes.
  - projet/back/app/Core/Router.php : associe méthode + chemin à une closure ou un contrôleur.
  - projet/back/app/Controllers/* : Auth, Offer, Cart, Order, Dashboard, Service,
    Invoice et contrôleurs d’administration.
  - projet/back/app/Core/Controller.php : réponses JSON, authentification et contrôle CSRF.

Exemple : GET /api/offers est relié à OfferController::index(), qui demande les offres au modèle Offre puis répond en JSON avec le statut HTTP approprié.

Le contrôleur n’est pas une page visible par l’utilisateur : c’est le composant serveur qui orchestre la requête."""),
    MVCSection("V — Vue dans le navigateur", """Rôle : présenter les informations et recueillir les actions de l’utilisateur.

Code réellement présent :
  - projet/front/*.html, client/*.html et admin/*.html : sources HTML.
  - projet/front/assets/css/design-system.css et pages.css : identité visuelle et mise en page.
  - projet/front/assets/js/router.js : routes côté navigateur et chargement des vues.
  - projet/front/assets/js/views/*.js : vues JavaScript générées, contenant le HTML
    de chaque route SPA.
  - projet/front/scripts/build-views.py : transforme les documents HTML sources en
    modules de vues JavaScript.
  - projet/front/assets/js/api.js et api/resources/* : appels fetch vers /api.
  - projet/front/assets/js/pages/* : événements et comportements propres aux pages.

Le routeur client affiche une vue, ses scripts appellent l’API, puis JavaScript actualise le DOM avec les réponses JSON. Les fichiers HTML sources sont donc utilisés dans la chaîne de génération, mais le parcours principal servi est une SPA statique."""),
    MVCSection("Parcours complet concret : affichage du catalogue", """1. Le navigateur ouvre /offres. Apache sert le shell statique projet/front/index.html.
2. assets/js/router.js associe /offres à assets/js/views/offres.js et insère la vue.
3. Le script de page utilise le client partagé assets/js/api.js / api/resources/offers.js.
4. fetch envoie GET /api/offers, avec les cookies same-origin si présents.
5. Apache dirige /api/* vers projet/back/public/index.php.
6. Request lit la requête; Router trouve GET /offers et crée OfferController.
7. OfferController::index() demande Offre::allActifs().
8. Offre utilise Model/PDO et Database pour lire la table offres.
9. Response renvoie {offers: [...]} en JSON.
10. Le JavaScript de page affiche les offres dans la Vue.

Résumé : navigateur/Vue → API → routeur → contrôleur → modèle → MariaDB → JSON → DOM."""),
    MVCSection("Parcours avec modification : ajouter au panier / commander", """Ajout au panier :
  - le script de checkout appelle API.cart.add();
  - le POST /api/cart passe par CartController, qui contrôle session + CSRF, valide
    l’offre via Offre et conserve le panier dans la session PHP;
  - le contrôleur renvoie le panier JSON; l’écran le réaffiche.

Commande :
  - POST /api/orders appelle OrderController;
  - le contrôleur orchestre validation, transaction, commande/lignes, Provisionner,
    facture et génération PDF selon le parcours;
  - les modèles/services gèrent une partie des opérations; les résultats sont renvoyés
    au navigateur en JSON.

Limite fonctionnelle à annoncer : le paiement est simulé. Provisionner.php enregistre les services dans la base; les commandes système de création réelle d’hébergement/DNS/mail sont désactivées ou absentes. La persistance du panier ne signifie pas qu’il existe une table panier: le code l’attache à la session."""),
    MVCSection("Limites, écarts et formulation juste à l’oral", """1. Ce n’est pas un MVC PHP traditionnel : aucune vue PHP serveur n’est utilisée dans les parcours observés. Core/View.php existe mais aucun appel View::render() ni dossier app/Views actif n’a été repéré.
2. La Vue est le front HTML/CSS/JavaScript côté navigateur; elle communique avec le PHP via l’API REST JSON.
3. Certaines requêtes SQL sont directement dans AdminManagementController, AdminInvoiceController et la closure de recherche dans public/index.php. La séparation M/C est donc réelle mais pas stricte partout.
4. OrderController porte encore beaucoup d’orchestration métier; un service de cas d’usage dédié pourrait mieux isoler la commande.
5. Il n’y a pas de framework applicatif PHP/JavaScript repéré. Les classes Core sont des primitives maison.

Formulation prudente : « Nous avons une architecture PHP sans framework, organisée en routeur, contrôleurs, modèles et services. La Vue est une SPA HTML/CSS/JavaScript séparée, servie statiquement, qui consomme l’API PHP JSON. C’est un MVC adapté à une API REST, pas un rendu de templates PHP côté serveur. »

Si le professeur exige des vues rendues par PHP, cette interprétation doit être validée avec lui; le dépôt ne doit pas prétendre que Core/View.php est utilisé."""),
)


def show_section(section: MVCSection) -> None:
    print(f"\n{'=' * 78}\n{section.title}\n{'=' * 78}\n")
    print(section.body)


def mvc_guide_menu() -> None:
    """Browse an explanation of M, V, C and the actual application request flows."""
    while True:
        print("\n=== Architecture MVC — explication du code DataMining ===")
        for index, section in enumerate(SECTIONS, 1):
            print(f"  {index}) {section.title}")
        print("  A) Afficher l’explication complète")
        print("  0) Retour")
        try:
            choice = input("\nSection : ").strip().lower()
        except EOFError:
            return
        if choice == "0":
            return
        if choice == "a":
            for section in SECTIONS:
                show_section(section)
        elif choice.isdigit() and 1 <= int(choice) <= len(SECTIONS):
            show_section(SECTIONS[int(choice) - 1])
        else:
            print("Choix non reconnu.")
            continue
        try:
            input("\nEntrée pour revenir au menu MVC…")
        except EOFError:
            return
