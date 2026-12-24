"""Interactive, repository-grounded explanation of the project's MVC architecture."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MVCSection:
    title: str
    body: str


SECTIONS: tuple[MVCSection, ...] = (
    MVCSection("Vue d’ensemble : MVC avec rendu serveur", """Les pages HTML sont maintenant des vues PHP du backend :

Navigateur → route Apache → PageController → View::render() → HTML
                                      ↓
                                API JSON PHP → modèles/services → MariaDB

Les fichiers de présentation sont dans projet/back/app/Views/pages/. Le répertoire projet/front/ ne contient que les ressources publiques statiques (CSS, JavaScript, images) et les règles Apache; il n’héberge pas les templates des pages."""),
    MVCSection("M — Modèle et données", """Rôle : représenter l’accès aux données et effectuer les opérations de persistance.

Code présent :
  - projet/back/app/Models/* : modèles des objets principaux.
  - projet/back/app/Core/Model.php : accès PDO et requêtes préparées.
  - projet/back/app/Core/Database.php : connexion PDO à MariaDB/MySQL.

Certaines requêtes d’administration restent directement dans les contrôleurs."""),
    MVCSection("C — Contrôleur et routage HTTP", """projet/back/public/index.php déclare les routes; Router les associe aux contrôleurs. Pour les pages, les routes de réécriture Apache / et /offres, par exemple, pointent vers /api/pages/home et /api/pages/offres. PageController choisit une vue depuis sa liste blanche puis View::render() exécute le template PHP correspondant. Les routes JSON sont distinctes et continuent de servir les données et actions au JavaScript."""),
    MVCSection("V — Vue et ressources front", """Les templates de pages vivent sous projet/back/app/Views/pages/*.php et les composants partagés d’en-tête/pied de page sous projet/back/app/Views/partials/*.php; tous sont rendus par PHP côté serveur. projet/front/assets/css/ et projet/front/assets/js/ contiennent des ressources statiques, pas des gabarits HTML de pages.

Le JavaScript améliore les pages après rendu : interactions, appels fetch à l’API et mises à jour ciblées du DOM. Il ne choisit pas les pages ni ne charge de vues HTML/JS générées. Les anciennes URL .html sont conservées comme redirections Apache vers les routes MVC canoniques."""),
    MVCSection("Parcours concret : page Offres", """1. Le navigateur demande /offres.
2. projet/front/.htaccess réécrit la requête vers /api/pages/offres.
3. PageController valide le slug avec sa liste blanche et appelle View::render('pages/offres', ...).
4. PHP exécute projet/back/app/Views/pages/offres.php et renvoie le document HTML.
5. Les scripts statiques inclus par le template peuvent appeler GET /api/offers.
6. OfferController, le modèle Offre et PDO fournissent les données JSON utilisées pour les interactions dynamiques.

Le squelette et la structure de la page sont donc rendus côté serveur; l’API JSON ne remplace pas les templates."""),
    MVCSection("Parcours avec modification : panier / commande", """Les vues PHP rendent la page de commande. Les scripts de page utilisent le client API pour appeler les routes JSON. POST /api/cart et POST /api/orders passent par les contrôleurs, qui appliquent les contrôles de session/CSRF et orchestrent les modèles/services. Le paiement reste simulé; il ne faut pas confondre le rendu de page côté serveur avec les opérations dynamiques qui restent côté client."""),
    MVCSection("Limites et formulation juste", """Formulation exacte : « Les templates de pages sont des vues PHP du backend. Apache route les URL canoniques vers PageController, qui rend les fichiers de app/Views avec View::render(). Les ressources JavaScript/CSS restent côté front et appellent séparément l’API JSON. »

Le rendu serveur ne dispense pas des contrôles d’autorisation dans les contrôleurs/API. Certains accès SQL restent à mieux isoler dans les modèles/services. Les vérifications par tests de contrat PHP ne remplacent pas une recette HTTP Apache en environnement déployé."""),
)


def show_section(section: MVCSection) -> None:
    print(f"\n{'=' * 78}\n{section.title}\n{'=' * 78}\n")
    print(section.body)


def mvc_guide_menu() -> None:
    """Browse an explanation of the server-rendered MVC architecture."""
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
