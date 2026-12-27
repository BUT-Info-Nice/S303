"""Interactive explainer for every table in the shipped MariaDB schema."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_FILE = ROOT / "projet/back/config/database.sql"


@dataclass(frozen=True)
class TableInfo:
    purpose: str
    relations: str
    columns: dict[str, str]
    design: str = ""


TABLES: dict[str, TableInfo] = {
    "clients": TableInfo(
        "Comptes clients et coordonnées utilisées par l’espace client.",
        "Parent des commandes, services, domaines et factures (suppression en cascade sur ces relations déclarées).",
        {
            "id": "Identifiant numérique unique, généré automatiquement; clé primaire.",
            "nom": "Nom affiché du client, obligatoire, jusqu’à 120 caractères.",
            "email": "Adresse de connexion; obligatoire et unique.",
            "mot_de_passe": "Hash du mot de passe (jamais le mot de passe en clair).",
            "telephone": "Téléphone facultatif.", "adresse": "Adresse facultative en texte.",
            "est_actif": "Compte actif (1) ou inactif (0); actif par défaut.",
            "created_at": "Date/heure de création, renseignée automatiquement.",
        },
        "Le SQL de démonstration insère un client avec un hash de démonstration.",
    ),
    "offres": TableInfo(
        "Catalogue des offres commercialisées; l’identifiant métier est une chaîne, par exemple hw-s.",
        "commande_lignes.offre_id et services.offre_id référencent logiquement cette table, mais ne sont pas des clés étrangères SQL.",
        {
            "id": "Identifiant texte de l’offre; clé primaire.",
            "type": "Famille contrôlée par ENUM: espace, serveur, base, domaine ou mail.",
            "nom": "Nom lisible de l’offre.", "description": "Description facultative.",
            "prix_ht": "Prix hors taxes en DECIMAL(10,2), préférable à FLOAT pour la monnaie.",
            "periode": "Période de facturation: mensuel ou annuel; mensuel par défaut.",
            "espace_mo": "Quota d’espace en Mo.", "courriels": "Quota de courriels.",
            "bases": "Quota de bases de données.", "cpus": "Nombre de processeurs, NULL si non renseigné.",
            "ram_go": "Mémoire vive en Go, NULL si non renseignée.",
            "stockage_go": "Stockage en Go, NULL si non renseigné.",
            "featured": "Indique la mise en avant dans le catalogue.",
            "actif": "Indique si l’offre est actuellement vendable; actif par défaut.",
        },
        "Les requêtes UPDATE du script initialisent les caractéristiques serveur avec COALESCE afin de préserver les valeurs déjà configurées.",
    ),
    "commandes": TableInfo(
        "En-tête d’une commande finalisée: client, totaux, statut et référence.",
        "client_id référence clients.id par clé étrangère; les lignes sont dans commande_lignes.",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.", "client_id": "Client propriétaire; obligatoire.",
            "total_ht": "Total hors taxes en DECIMAL(10,2).", "total_ttc": "Total toutes taxes comprises.",
            "statut": "État contrôlé: en_attente, payee, provisionnee ou annulee.",
            "reference": "Référence externe de commande, obligatoire et unique.",
            "created_at": "Date/heure de création automatique.",
        },
        "La clé étrangère fk_commande_client utilise ON DELETE CASCADE: supprimer le client supprime ses commandes.",
    ),
    "commande_lignes": TableInfo(
        "Détail des articles d’une commande, avec quantité et prix HT appliqué au moment de l’achat.",
        "commande_id référence commandes.id et supprime les lignes en cascade; offre_id reste un identifiant sans FK déclarée.",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.", "commande_id": "Commande parente; obligatoire.",
            "offre_id": "Identifiant de l’offre choisie, conservé comme valeur métier.",
            "qte": "Quantité commandée, égale à 1 par défaut.",
            "prix_ht": "Prix unitaire HT enregistré dans la commande.",
            "options": "Options de ligne facultatives stockées en texte (souvent JSON).",
        },
    ),
    "services": TableInfo(
        "Services activés/provisionnés pour les clients.",
        "client_id référence clients.id avec suppression en cascade; offre_id n’a pas de FK SQL.",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.", "client_id": "Propriétaire du service.",
            "offre_id": "Identifiant de l’offre souscrite, sans intégrité référentielle SQL.",
            "nom": "Nom d’affichage du service.", "ressource": "Détails de ressources au format JSON, facultatifs.",
            "statut": "État contrôlé: actif, suspendu ou en_attente.",
            "renouvellement": "Date de renouvellement éventuelle.",
            "created_at": "Date/heure de création automatique.",
        },
        "La ligne de service ne pointe pas directement vers commande_lignes dans le schéma livré.",
    ),
    "domaines": TableInfo(
        "Noms de domaine associés aux clients.",
        "client_id référence clients.id; unicité métier sur le couple (nom, extension).",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.", "client_id": "Propriétaire du domaine.",
            "nom": "Partie principale du nom de domaine.", "extension": "Extension, par exemple fr ou com.",
            "statut": "État contrôlé: disponible, enregistre ou expire.",
            "renouvellement": "Date de renouvellement facultative.",
            "created_at": "Date/heure de création automatique.",
        },
        "uq_domaine empêche l’enregistrement de doublons pour un même nom et une même extension.",
    ),
    "factures": TableInfo(
        "Factures émises aux clients, montants, état de paiement, dates et référence de PDF.",
        "client_id référence clients.id; commande_id est nullable et n’a pas de FK SQL déclarée.",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.", "commande_id": "Commande associée, facultative; lien logique seulement.",
            "client_id": "Client destinataire de la facture.", "numero": "Numéro de facture unique.",
            "montant_ht": "Montant hors taxes en DECIMAL(10,2).", "montant_ttc": "Montant TTC en DECIMAL(10,2).",
            "type": "Périodicité contrôlée: mensuelle, ponctuelle ou annuelle.",
            "statut": "État contrôlé: payee, impayee ou en_attente.",
            "date_emission": "Date d’émission obligatoire.", "echeance": "Date d’échéance obligatoire.",
            "rappel_count": "Nombre de relances enregistrées; zéro par défaut.",
            "pdf_path": "Chemin du PDF généré, facultatif.",
            "created_at": "Date/heure d’insertion automatique.",
        },
        "Le schéma actuel contient rappel_count; la migration 20261222_facturation_avoirs.sql ajoute cette colonne dans les installations antérieures.",
    ),
    "avoirs": TableInfo(
        "Notes de crédit/avoirs associés à une facture.",
        "facture_id référence factures.id; la suppression d’une facture supprime ses avoirs.",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.", "facture_id": "Facture concernée; obligatoire.",
            "numero": "Numéro d’avoir unique.", "montant_ht": "Montant HT crédité.",
            "montant_ttc": "Montant TTC crédité.", "motif": "Motif obligatoire, limité à 500 caractères.",
            "created_at": "Date/heure de création automatique.",
        },
        "Table ajoutée pour la gestion des avoirs; elle est également créée par la migration de facturation.",
    ),
    "facture_lignes": TableInfo(
        "Détail facturé : une ligne par service et par période (mois d’abonnement, année de domaine).",
        "facture_id référence factures.id en cascade; offre_id désigne l’offre vendue sans FK SQL déclarée.",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.",
            "facture_id": "Facture portée par la ligne; obligatoire.",
            "offre_id": "Offre facturée, référence logique vers offres.",
            "description": "Libellé de la ligne, 240 caractères au plus.",
            "qte": "Quantité facturée; 1 par défaut.",
            "prix_unitaire_ht": "Prix unitaire hors taxes en DECIMAL(10,2).",
            "total_ht": "Total hors taxes de la ligne en DECIMAL(10,2).",
            "periode": "Périodicité contrôlée: mensuel ou annuel.",
            "duree_mois": "Durée couverte par la ligne, exprimée en mois.",
            "options": "Options complémentaires au format texte, facultatif.",
            "created_at": "Date/heure d’insertion automatique.",
        },
        "La suppression d’une facture supprime ses lignes: le détail ne survit pas à l’en-tête.",
    ),
    "client_notifications": TableInfo(
        "Notifications affichées dans l’espace client; elles ne déclenchent aucun envoi de courriel.",
        "client_id référence clients.id en cascade; deux index servent la liste et le compteur de non-lues.",
        {
            "id": "Identifiant BIGINT auto-incrémenté et clé primaire.",
            "client_id": "Client destinataire de la notification.",
            "title": "Titre affiché, 160 caractères au plus.",
            "message": "Corps de la notification, 2000 caractères au plus.",
            "created_at": "Date/heure de création; indexée avec client_id pour la liste.",
            "read_at": "Date de lecture, NULL tant que la notification est non lue.",
        },
        "idx_client_notifications_unread (client_id, read_at) rend le comptage des non-lues direct.",
    ),
    "admin_audit_log": TableInfo(
        "Journal d’audit des opérations d’administration.",
        "Table autonome: entity/entity_id désignent l’objet audité sans FK vers une table métier.",
        {
            "id": "Identifiant BIGINT auto-incrémenté et clé primaire.", "actor": "Administrateur ou acteur ayant réalisé l’action.",
            "action": "Type d’action journalisée.", "entity": "Type d’objet concerné.",
            "entity_id": "Identifiant de l’objet, facultatif et stocké en texte.",
            "details": "Détails structurés en JSON, facultatifs.",
            "created_at": "Date/heure d’audit; indexée pour les recherches chronologiques.",
        },
        "Deux index facilitent les recherches par date et par objet (entity, entity_id).",
    ),
    "admin_campaign_controls": TableInfo(
        "Enregistre les blocages de campagnes d’administration; ne réalise pas elle-même d’envoi de masse.",
        "Table autonome; campaign_id est unique.",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.", "campaign_id": "Identifiant de campagne unique.",
            "reason": "Motif du blocage, obligatoire.", "status": "Statut ENUM limité à blocked.",
            "created_at": "Date/heure de création automatique.",
            "updated_at": "Date/heure actualisée automatiquement à la modification.",
        },
        "Le CREATE TABLE est aussi présent dans la migration 20261220_admin_console.sql.",
    ),
    "pages_recherche": TableInfo(
        "Index local de pages et mots-clés utilisé par la recherche du site.",
        "Table autonome; label est unique et href contient la cible de navigation.",
        {
            "id": "Identifiant auto-incrémenté et clé primaire.", "label": "Titre de résultat, unique.",
            "keywords": "Mots-clés de recherche, facultatifs.", "href": "Chemin de destination.",
            "actif": "Résultat publié (1) ou désactivé (0); actif par défaut.",
        },
        "Les données initiales sont insérées avec INSERT IGNORE afin d’éviter les doublons de label.",
    ),
}


def extract_create_table_statements(sql: str) -> dict[str, str]:
    pattern = re.compile(
        r"CREATE TABLE IF NOT EXISTS `(?P<name>[a-zA-Z0-9_]+)`\s*\(.*?\n\) ENGINE=[^;]+;",
        re.DOTALL,
    )
    return {match.group("name"): match.group(0) for match in pattern.finditer(sql)}


def schema_statements() -> dict[str, str]:
    if not SCHEMA_FILE.is_file():
        raise FileNotFoundError(f"Schéma introuvable : {SCHEMA_FILE}")
    return extract_create_table_statements(SCHEMA_FILE.read_text(encoding="utf-8"))


def print_schema_intro() -> None:
    print("\n=== Comment le schéma est construit ===")
    print("1. CREATE DATABASE IF NOT EXISTS datamining CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    print("2. USE datamining sélectionne la base cible.")
    print("3. Chaque table utilise InnoDB (transactions et clés étrangères) et utf8mb4.")
    print("4. Les tables parentes sont créées avant leurs tables dépendantes.")
    print("5. Les clés primaires identifient les lignes; AUTO_INCREMENT génère les identifiants entiers.")
    print("6. NOT NULL, DEFAULT, UNIQUE, ENUM, index et FOREIGN KEY imposent des règles au niveau SQL.")
    print("7. Les INSERT de démonstration et UPDATE de caractéristiques sont exécutés après les CREATE TABLE.")
    print("\nOrdre du fichier : clients → offres → commandes → commande_lignes → services → domaines → factures → facture_lignes → avoirs → client_notifications → tables admin → pages_recherche.")
    print("Attention : offres, commande_lignes, services et factures.commande_id ont des liens métier qui ne sont pas tous des clés étrangères SQL.")


def explain_table(name: str, statement: str) -> None:
    info = TABLES[name]
    print(f"\n{'=' * 78}\nTABLE : {name}\n{'=' * 78}")
    print(f"Rôle : {info.purpose}")
    print(f"Relations : {info.relations}")
    if info.design:
        print(f"Conception : {info.design}")
    print("\nColonnes :")
    for column, description in info.columns.items():
        print(f"  - {column}: {description}")
    print("\nDDL réellement présent dans projet/back/config/database.sql :\n")
    print(statement)


def schema_guide_menu() -> None:
    """Show the complete DDL explanation for one or all shipped tables."""
    statements = schema_statements()
    missing = sorted(set(statements) - set(TABLES))
    undocumented = sorted(set(TABLES) - set(statements))
    if missing or undocumented:
        raise ValueError(
            "Catalogue d’explication à resynchroniser avec database.sql; "
            f"sans description={missing}, table absente du DDL={undocumented}"
        )
    names = list(statements)
    while True:
        print_schema_intro()
        print("\n=== Tables du schéma DataMining ===")
        for index, name in enumerate(names, 1):
            print(f"  {index}) {name} — {TABLES[name].purpose}")
        print("  A) Explication complète de toutes les tables")
        print("  0) Retour")
        try:
            selected = input("\nTable : ").strip().lower()
        except EOFError:
            return
        if selected == "0":
            return
        if selected == "a":
            for name in names:
                explain_table(name, statements[name])
            try:
                input("\nEntrée pour revenir au menu des tables…")
            except EOFError:
                return
            continue
        if not selected.isdigit() or not 1 <= int(selected) <= len(names):
            print("Choix non reconnu.")
            continue
        explain_table(names[int(selected) - 1], statements[names[int(selected) - 1]])
        try:
            input("\nEntrée pour revenir au menu des tables…")
        except EOFError:
            return
