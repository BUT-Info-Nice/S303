"""Consultative MySQL/MariaDB query catalogue for the DataMining schema.

Queries are printed only; this module never connects to or changes a database.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SQLQuestion:
    category: str
    question: str
    query: str
    note: str = ""


SQL_QUESTIONS: tuple[SQLQuestion, ...] = (
    SQLQuestion("Catalogue et offres", "Lister les offres actives par type et prix", """SELECT id, type, nom, prix_ht, periode
FROM offres
WHERE actif = 1
ORDER BY type, prix_ht;"""),
    SQLQuestion("Catalogue et offres", "Afficher le détail d’une offre choisie", """SELECT id, type, nom, description, prix_ht, periode,
       espace_mo, courriels, bases, cpus, ram_go, stockage_go
FROM offres
WHERE id = :offre_id;""", "Remplacer :offre_id par l’identifiant de l’offre, par exemple hw-s."),
    SQLQuestion("Catalogue et offres", "Compter les offres actives par type", """SELECT type, COUNT(*) AS nombre_offres,
       MIN(prix_ht) AS prix_min_ht, MAX(prix_ht) AS prix_max_ht
FROM offres
WHERE actif = 1
GROUP BY type
ORDER BY type;"""),
    SQLQuestion("Catalogue et offres", "Trouver les offres jamais commandées", """SELECT o.id, o.nom, o.type, o.prix_ht
FROM offres AS o
WHERE NOT EXISTS (
    SELECT 1
    FROM commande_lignes AS cl
    WHERE cl.offre_id = o.id
)
ORDER BY o.type, o.nom;"""),
    SQLQuestion("Catalogue et offres", "Classer les offres selon le nombre d’unités commandées", """SELECT o.id, o.nom, o.type,
       COALESCE(SUM(cl.qte), 0) AS unites_commandees
FROM offres AS o
LEFT JOIN commande_lignes AS cl ON cl.offre_id = o.id
GROUP BY o.id, o.nom, o.type
ORDER BY unites_commandees DESC, o.nom;"""),

    SQLQuestion("Clients", "Lister les clients par ordre alphabétique", """SELECT id, nom, email, telephone, est_actif, created_at
FROM clients
ORDER BY nom, email;"""),
    SQLQuestion("Clients", "Afficher un client et le nombre de ses commandes", """SELECT c.id, c.nom, c.email,
       COUNT(co.id) AS nombre_commandes
FROM clients AS c
LEFT JOIN commandes AS co ON co.client_id = c.id
WHERE c.id = :client_id
GROUP BY c.id, c.nom, c.email;""", "Remplacer :client_id par l’identifiant du client."),
    SQLQuestion("Clients", "Lister les clients sans commande", """SELECT c.id, c.nom, c.email
FROM clients AS c
LEFT JOIN commandes AS co ON co.client_id = c.id
WHERE co.id IS NULL
ORDER BY c.id;"""),
    SQLQuestion("Clients", "Compter les comptes actifs et inactifs", """SELECT est_actif, COUNT(*) AS nombre_clients
FROM clients
GROUP BY est_actif
ORDER BY est_actif DESC;"""),
    SQLQuestion("Clients", "Calculer le total commandé par client", """SELECT c.id, c.nom, c.email,
       COALESCE(SUM(co.total_ttc), 0) AS total_commandes_ttc
FROM clients AS c
LEFT JOIN commandes AS co ON co.client_id = c.id
GROUP BY c.id, c.nom, c.email
ORDER BY total_commandes_ttc DESC;"""),
    SQLQuestion("Clients", "Lister les clients avec au moins N factures impayées", """SELECT c.id, c.nom, c.email,
       COUNT(f.id) AS factures_impayees,
       SUM(f.montant_ttc) AS total_impaye_ttc
FROM clients AS c
JOIN factures AS f ON f.client_id = c.id
WHERE f.statut = 'impayee'
GROUP BY c.id, c.nom, c.email
HAVING COUNT(f.id) >= :nombre_minimum
ORDER BY total_impaye_ttc DESC;""", "Remplacer :nombre_minimum par le seuil voulu."),

    SQLQuestion("Commandes", "Afficher les commandes avec leur client", """SELECT co.id, co.reference, co.created_at, co.statut,
       co.total_ht, co.total_ttc, c.nom AS client, c.email
FROM commandes AS co
JOIN clients AS c ON c.id = co.client_id
ORDER BY co.created_at DESC;"""),
    SQLQuestion("Commandes", "Afficher les lignes d’une commande", """SELECT co.reference, c.nom AS client,
       cl.offre_id, cl.qte, cl.prix_ht,
       cl.qte * cl.prix_ht AS ligne_total_ht
FROM commandes AS co
JOIN clients AS c ON c.id = co.client_id
JOIN commande_lignes AS cl ON cl.commande_id = co.id
WHERE co.id = :commande_id;""", "Remplacer :commande_id par l’identifiant de commande."),
    SQLQuestion("Commandes", "Compter les commandes par statut", """SELECT statut, COUNT(*) AS nombre_commandes,
       SUM(total_ttc) AS montant_total_ttc
FROM commandes
GROUP BY statut
ORDER BY nombre_commandes DESC;"""),
    SQLQuestion("Commandes", "Calculer le chiffre d’affaires commandé par mois", """SELECT YEAR(created_at) AS annee,
       MONTH(created_at) AS mois,
       COUNT(*) AS nombre_commandes,
       SUM(total_ht) AS total_ht,
       SUM(total_ttc) AS total_ttc
FROM commandes
WHERE statut IN ('payee', 'provisionnee')
GROUP BY YEAR(created_at), MONTH(created_at)
ORDER BY annee DESC, mois DESC;"""),
    SQLQuestion("Commandes", "Comparer le total de commande à la somme de ses lignes", """SELECT co.id, co.reference, co.total_ht,
       COALESCE(SUM(cl.qte * cl.prix_ht), 0) AS lignes_total_ht
FROM commandes AS co
LEFT JOIN commande_lignes AS cl ON cl.commande_id = co.id
GROUP BY co.id, co.reference, co.total_ht
HAVING ABS(co.total_ht - lignes_total_ht) > 0.01
ORDER BY co.id;""", "Un résultat peut signaler une incohérence à examiner."),

    SQLQuestion("Services et domaines", "Lister les services avec le client et l’offre", """SELECT s.id, s.nom, s.statut, s.renouvellement,
       c.nom AS client, o.nom AS offre, o.type AS type_offre
FROM services AS s
JOIN clients AS c ON c.id = s.client_id
LEFT JOIN offres AS o ON o.id = s.offre_id
ORDER BY c.nom, s.id DESC;"""),
    SQLQuestion("Services et domaines", "Compter les services par état", """SELECT statut, COUNT(*) AS nombre_services
FROM services
GROUP BY statut
ORDER BY nombre_services DESC;"""),
    SQLQuestion("Services et domaines", "Compter les services par offre", """SELECT offre_id, COUNT(*) AS nombre_services
FROM services
GROUP BY offre_id
ORDER BY nombre_services DESC, offre_id;"""),
    SQLQuestion("Services et domaines", "Lister les services à renouveler dans les 30 prochains jours", """SELECT s.id, s.nom, s.statut, s.renouvellement,
       c.nom AS client, c.email
FROM services AS s
JOIN clients AS c ON c.id = s.client_id
WHERE s.renouvellement BETWEEN CURRENT_DATE AND DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY)
ORDER BY s.renouvellement;"""),
    SQLQuestion("Services et domaines", "Lister les domaines enregistrés avec leur propriétaire", """SELECT d.id, CONCAT(d.nom, '.', d.extension) AS domaine,
       d.statut, d.renouvellement, c.nom AS client, c.email
FROM domaines AS d
JOIN clients AS c ON c.id = d.client_id
WHERE d.statut = 'enregistre'
ORDER BY d.renouvellement, domaine;"""),
    SQLQuestion("Services et domaines", "Lister les domaines arrivant à échéance sous 30 jours", """SELECT d.id, CONCAT(d.nom, '.', d.extension) AS domaine,
       d.renouvellement, c.nom AS client, c.email
FROM domaines AS d
JOIN clients AS c ON c.id = d.client_id
WHERE d.statut = 'enregistre'
  AND d.renouvellement BETWEEN CURRENT_DATE AND DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY)
ORDER BY d.renouvellement;"""),

    SQLQuestion("Facturation", "Lister les factures avec leur client et commande", """SELECT f.id, f.numero, f.date_emission, f.echeance,
       f.type, f.statut, f.montant_ht, f.montant_ttc,
       c.nom AS client, co.reference AS commande
FROM factures AS f
JOIN clients AS c ON c.id = f.client_id
LEFT JOIN commandes AS co ON co.id = f.commande_id
ORDER BY f.date_emission DESC, f.id DESC;"""),
    SQLQuestion("Facturation", "Lister les factures impayées échues", """SELECT f.numero, f.montant_ttc, f.echeance,
       DATEDIFF(CURRENT_DATE, f.echeance) AS jours_de_retard,
       c.nom AS client, c.email
FROM factures AS f
JOIN clients AS c ON c.id = f.client_id
WHERE f.statut = 'impayee'
  AND f.echeance < CURRENT_DATE
ORDER BY f.echeance, f.montant_ttc DESC;"""),
    SQLQuestion("Facturation", "Calculer le total impayé par tranche de retard", """SELECT CASE
         WHEN DATEDIFF(CURRENT_DATE, echeance) <= 30 THEN '0-30 jours'
         WHEN DATEDIFF(CURRENT_DATE, echeance) <= 60 THEN '31-60 jours'
         ELSE 'plus de 60 jours'
       END AS tranche_retard,
       COUNT(*) AS nombre_factures,
       SUM(montant_ttc) AS montant_ttc
FROM factures
WHERE statut = 'impayee'
GROUP BY tranche_retard
ORDER BY MIN(echeance);"""),
    SQLQuestion("Facturation", "Calculer les montants facturés par mois d’émission", """SELECT YEAR(date_emission) AS annee,
       MONTH(date_emission) AS mois,
       COUNT(*) AS nombre_factures,
       SUM(montant_ht) AS total_ht,
       SUM(montant_ttc) AS total_ttc
FROM factures
GROUP BY YEAR(date_emission), MONTH(date_emission)
ORDER BY annee DESC, mois DESC;"""),
    SQLQuestion("Facturation", "Calculer le chiffre d’affaires encaissé sur une période", """SELECT COUNT(*) AS nombre_factures_payees,
       COALESCE(SUM(montant_ht), 0) AS total_ht,
       COALESCE(SUM(montant_ttc), 0) AS total_ttc
FROM factures
WHERE statut = 'payee'
  AND date_emission >= :date_debut
  AND date_emission < :date_fin;""", "Remplacer :date_debut et :date_fin (borne de fin exclusive). Le statut applicatif payee n’atteste pas un paiement bancaire réel."),
    SQLQuestion("Facturation", "Lister les avoirs avec la facture et le client", """SELECT a.numero AS numero_avoir, a.montant_ht, a.montant_ttc,
       a.motif, a.created_at, f.numero AS numero_facture,
       c.nom AS client
FROM avoirs AS a
JOIN factures AS f ON f.id = a.facture_id
JOIN clients AS c ON c.id = f.client_id
ORDER BY a.created_at DESC;"""),
    SQLQuestion("Facturation", "Repérer les factures sans commande associée", """SELECT f.id, f.numero, f.client_id, f.montant_ttc
FROM factures AS f
LEFT JOIN commandes AS co ON co.id = f.commande_id
WHERE f.commande_id IS NOT NULL
  AND co.id IS NULL;""", "La relation facture–commande n’est pas une clé étrangère SQL dans le schéma livré."),

    SQLQuestion("Administration et contrôle", "Afficher les dernières actions du journal d’audit", """SELECT id, actor, action, entity, entity_id, details, created_at
FROM admin_audit_log
ORDER BY id DESC
LIMIT 100;"""),
    SQLQuestion("Administration et contrôle", "Lister les campagnes bloquées", """SELECT campaign_id, reason, status, created_at, updated_at
FROM admin_campaign_controls
ORDER BY updated_at DESC;"""),
    SQLQuestion("Recherche", "Afficher les pages indexées pour la recherche", """SELECT id, label, keywords, href
FROM pages_recherche
WHERE actif = 1
ORDER BY label;"""),
)


def categories() -> tuple[str, ...]:
    return tuple(dict.fromkeys(item.category for item in SQL_QUESTIONS))


def show_query(question: SQLQuestion) -> None:
    print(f"\nQuestion : {question.question}")
    if question.note:
        print(f"Note : {question.note}")
    print("\nRequête SQL (lecture seule) :\n")
    print(question.query)


def sql_questions_menu() -> None:
    """Interactive browser for the bundled question → SQL answer catalogue."""
    category_list = categories()
    while True:
        print("\n=== Questions SQL — schéma DataMining (MySQL/MariaDB) ===")
        for index, category in enumerate(category_list, 1):
            print(f"  {index}) {category}")
        print("  A) Afficher toutes les questions")
        print("  0) Retour")
        try:
            choice = input("\nCatégorie : ").strip().lower()
        except EOFError:
            return
        if choice == "0":
            return
        if choice == "a":
            questions = list(SQL_QUESTIONS)
        elif choice.isdigit() and 1 <= int(choice) <= len(category_list):
            category = category_list[int(choice) - 1]
            questions = [item for item in SQL_QUESTIONS if item.category == category]
        else:
            print("Choix non reconnu.")
            continue

        while True:
            print("\n=== Choisir une question ===")
            for index, item in enumerate(questions, 1):
                print(f"  {index}) {item.question}")
            print("  0) Retour aux catégories")
            try:
                selected = input("\nQuestion : ").strip()
            except EOFError:
                return
            if selected == "0":
                break
            if not selected.isdigit() or not 1 <= int(selected) <= len(questions):
                print("Choix non reconnu.")
                continue
            show_query(questions[int(selected) - 1])
            try:
                input("\nEntrée pour revenir aux questions…")
            except EOFError:
                return
