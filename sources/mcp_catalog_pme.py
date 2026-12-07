#!/usr/bin/env python3
"""
Catalogue réaliste de 49 outils MCP PME (en lecture seule, inertes pour le contrôle factures)
ajoutés aux 9 outils comptables pour former un parc multi-serveurs de 58 outils (bras `B_bloated`
et `B_tool_search`), inspiré du benchmark Anthropic du 24/11/2025 (5 serveurs, 58 outils).

Chaque définition suit une granularité réaliste (description métier, paramètres typés, enums,
pagination, filtres de dates) d'environ 350 à 420 tokens par outil.
"""

from __future__ import annotations

from typing import Any


_SPECS: list[tuple[str, str, str, list[tuple[str, str, str, list[str] | None]]]] = [
    # --- Serveur 1 : CRM & Ventes (10 outils) ---
    ("crm_lister_comptes", "CRM", "Liste les comptes clients et prospects actifs avec chiffre d'affaires, segment commercial, responsable de compte et statut de recouvrement.", [
        ("segment", "string", "Segment commercial cible pour filtrer le portefeuille.", ["tpe", "pme", "eti", "grand_compte", "tous"]),
        ("statut_compte", "string", "Statut de la relation commerciale dans le CRM.", ["actif", "prospect", "en_risque", "suspendu", "archive"]),
        ("responsable_id", "string", "Identifiant interne du commercial titulaire du compte.", None),
        ("ca_annuel_min_eur", "number", "Seuil minimal de chiffre d'affaires annuel HT en euros.", None),
        ("date_maj_depuis", "string", "Filtre ISO-8601 des fiches modifiées depuis cette date.", None),
        ("limite", "integer", "Nombre maximal d'enregistrements retournés par page (1 à 100).", None),
        ("curseur_pagination", "string", "Jeton opaque retourné par l'appel précédent pour la page suivante.", None),
    ]),
    ("crm_lire_fiche_client", "CRM", "Récupère la fiche détaillée d'un client (SIRET, encours autorisé, conditions de règlement, contacts décideurs et notes commerciales récentes).", [
        ("client_id", "string", "Identifiant unique du compte client dans le CRM.", None),
        ("inclure_contacts", "boolean", "Inclure la liste complète des contacts rattachés au compte.", None),
        ("inclure_opportunites", "boolean", "Inclure le pipeline des opportunités ouvertes et gagnées.", None),
        ("inclure_activites_90j", "boolean", "Inclure les comptes-rendus d'appels et réunions des 90 derniers jours.", None),
        ("niveau_detail", "string", "Niveau de détail de la réponse sérialisée.", ["resume", "standard", "complet"]),
    ]),
    ("crm_chercher_opportunites", "CRM", "Recherche des opportunités commerciales par étape de tunnel, montant pondéré, date de clôture prévue et probabilité de signature.", [
        ("etape_tunnel", "string", "Étape courante dans le cycle de vente PME.", ["qualification", "proposition", "negociation", "gagnee", "perdue"]),
        ("montant_min_ht", "number", "Montant HT minimum de l'opportunité en euros.", None),
        ("montant_max_ht", "number", "Montant HT maximum de l'opportunité en euros.", None),
        ("cloture_avant", "string", "Date limite ISO-8601 de clôture attendue.", None),
        ("tri_par", "string", "Critère de tri des résultats retournés.", ["montant_desc", "date_cloture_asc", "probabilite_desc", "maj_desc"]),
        ("limite", "integer", "Nombre maximal de résultats par page.", None),
    ]),
    ("crm_lire_devis_client", "CRM", "Extrait le contenu détaillé d'un devis commercial émis à un client, incluant lignes produits, remises accordées et validité.", [
        ("numero_devis", "string", "Numéro de devis au format DEV-AAAA-NNNN.", None),
        ("version_devis", "integer", "Numéro de révision du devis si plusieurs versions existent.", None),
        ("inclure_conditions_particulieres", "boolean", "Inclure les clauses dérogatoires négociées sur ce devis.", None),
        ("inclure_historique_statuts", "boolean", "Inclure la chronologie des envois et relances devis.", None),
    ]),
    ("crm_lister_tickets_sav", "CRM", "Liste les tickets SAV ouverts ou clôturés avec gravité, motif de réclamation, délai de réponse SLA et montant du geste commercial envisagé.", [
        ("statut_ticket", "string", "État courant du ticket dans la file SAV.", ["nouveau", "en_cours", "attente_client", "escalade", "resolu"]),
        ("motif_sav", "string", "Catégorie normalisée du litige client.", ["avarie_transport", "non_conforme", "retard", "retractation", "facturation"]),
        ("priorite", "string", "Niveau de priorité SLA assigné au ticket.", ["basse", "normale", "haute", "critique"]),
        ("client_id", "string", "Filtre optionnel sur un compte client précis.", None),
        ("cree_depuis", "string", "Date ISO-8601 de début de fenêtre de recherche.", None),
        ("limite", "integer", "Nombre maximal de tickets retournés.", None),
    ]),
    ("crm_lire_ticket_sav", "CRM", "Lit le fil complet d'un ticket SAV client, les pièces jointes photo déclarées, le lien commande et les décisions de remboursement.", [
        ("ticket_id", "string", "Identifiant unique du ticket SAV (format SAV-2026-XXXX).", None),
        ("inclure_messages_internes", "boolean", "Inclure les notes privées des agents SAV.", None),
        ("inclure_preuves_transport", "boolean", "Inclure les métadonnées des réserves transporteur.", None),
        ("inclure_historique_avoirs", "boolean", "Inclure les avoirs commerciaux déjà accordés sur ce compte.", None),
    ]),
    ("crm_historique_relances", "CRM", "Consulte le journal des relances clients (J+7, J+21, J+35), réponses reçues et promesses de règlement enregistrées.", [
        ("client_id", "string", "Identifiant du compte client concerné.", None),
        ("niveau_relance", "string", "Niveau d'escalade de la relance amiable.", ["niveau_1", "niveau_2", "niveau_3", "contentieux", "tous"]),
        ("periode_jours", "integer", "Fenêtre rétroactive en jours calendaires.", None),
        ("exclure_litiges_ouverts", "boolean", "Masquer les créances gelées par un litige SAV.", None),
    ]),
    ("crm_verifier_encours_client", "CRM", "Calcule l'encours client courant, les factures échues non réglées et la marge disponible sous le plafond d'assurance-crédit.", [
        ("client_id", "string", "Identifiant unique du client.", None),
        ("inclure_commandes_en_cours", "boolean", "Ajouter les commandes validées non encore facturées.", None),
        ("devise", "string", "Code devise ISO-4217 pour la valorisation.", ["EUR", "USD", "CHF", "GBP"]),
        ("date_reference", "string", "Date ISO-8601 de calcul de la balance âgée.", None),
    ]),
    ("crm_lister_contrats_clients", "CRM", "Liste les contrats cadres clients, dates d'échéance anniversaire, clauses de reconduction tacite et indices de révision.", [
        ("statut_contrat", "string", "Statut juridique du contrat client.", ["actif", "renouvellement_proche", "denonce", "expire"]),
        ("echeance_dans_jours", "integer", "Filtrer les contrats arrivant à échéance sous N jours.", None),
        ("inclure_avenants", "boolean", "Inclure la liste des avenants tarifaires signés.", None),
        ("limite", "integer", "Nombre maximal de contrats retournés.", None),
    ]),
    ("crm_statistiques_pipeline", "CRM", "Agrège les indicateurs de vente par période (taux de conversion, panier moyen, cycle moyen et prévisionnel pondéré).", [
        ("periode_debut", "string", "Date ISO-8601 de début de période d'analyse.", None),
        ("periode_fin", "string", "Date ISO-8601 de fin de période d'analyse.", None),
        ("groupement", "string", "Axe d'agrégation des métriques commerciales.", ["semaine", "mois", "trimestre", "commercial", "segment"]),
        ("inclure_comparatif_n_moins_1", "boolean", "Ajouter le rappel de la même période l'année précédente.", None),
    ]),

    # --- Serveur 2 : Messagerie interne Slack / Teams (10 outils) ---
    ("slack_lister_canaux", "Slack", "Liste les canaux publics et privés accessibles par le connecteur d'équipe avec sujet, nombre de membres et date du dernier message.", [
        ("types_canaux", "string", "Visibilité des canaux à énumérer.", ["public", "prive", "tous"]),
        ("exclure_archives", "boolean", "Ignorer les canaux archivés.", None),
        ("prefixe_nom", "string", "Filtre optionnel par préfixe de nom de canal (ex. ops-, sav-).", None),
        ("limite", "integer", "Nombre maximal de canaux par page.", None),
        ("curseur", "string", "Curseur de pagination Slack.", None),
    ]),
    ("slack_lire_historique_canal", "Slack", "Récupère les messages récents d'un canal interne avec auteur, horodatage, réactions et nombre de réponses en fil.", [
        ("canal_id", "string", "Identifiant du canal Slack (ex. C04ACHATS).", None),
        ("depuis_ts", "string", "Horodatage Unix de début de fenêtre.", None),
        ("jusqua_ts", "string", "Horodatage Unix de fin de fenêtre.", None),
        ("inclure_messages_bots", "boolean", "Inclure les alertes automatiques postées par les intégrations.", None),
        ("limite", "integer", "Nombre maximal de messages retournés (1 à 200).", None),
    ]),
    ("slack_lire_fil_discussion", "Slack", "Lit toutes les réponses d'un fil de discussion (thread) rattaché à un message parent dans un canal d'équipe.", [
        ("canal_id", "string", "Identifiant du canal contenant le fil.", None),
        ("thread_ts", "string", "Horodatage exact du message parent ouvrant le fil.", None),
        ("inclure_pieces_jointes", "boolean", "Inclure les métadonnées des fichiers partagés dans le fil.", None),
        ("limite", "integer", "Nombre maximal de réponses retournées.", None),
    ]),
    ("slack_chercher_messages", "Slack", "Effectue une recherche plein texte dans les messages internes autorisés, filtrable par canal, auteur et plage de dates.", [
        ("requete", "string", "Mots-clés de recherche plein texte.", None),
        ("canal_nom", "string", "Limiter la recherche à un canal précis.", None),
        ("auteur_handle", "string", "Filtrer sur un expéditeur interne spécifique.", None),
        ("tri", "string", "Ordre de tri des messages trouvés.", ["pertinence", "recent", "ancien"]),
        ("limite", "integer", "Nombre maximal de résultats retournés.", None),
    ]),
    ("slack_lister_utilisateurs", "Slack", "Liste les membres de l'espace de travail interne avec rôle, service, fuseau horaire et statut d'absence.", [
        ("service", "string", "Filtre par département interne.", ["achats", "comptabilite", "atelier", "logistique", "sav", "direction", "tous"]),
        ("exclure_desactives", "boolean", "Masquer les comptes collaborateurs désactivés.", None),
        ("inclure_statut_conge", "boolean", "Inclure l'indicateur d'absence ou congé en cours.", None),
        ("limite", "integer", "Nombre maximal d'utilisateurs retournés.", None),
    ]),
    ("slack_lire_epingles_canal", "Slack", "Récupère les messages et procédures épinglés dans un canal interne afin de consulter les consignes d'équipe courantes.", [
        ("canal_id", "string", "Identifiant du canal Slack cible.", None),
        ("inclure_liens_externes", "boolean", "Résoudre les métadonnées des liens documentaires épinglés.", None),
        ("limite", "integer", "Nombre maximal d'éléments épinglés.", None),
    ]),
    ("slack_lister_fichiers_partages", "Slack", "Liste les fichiers (PDF, feuilles de calcul, images) partagés récemment dans un canal ou par un membre de l'équipe.", [
        ("canal_id", "string", "Filtre optionnel par canal.", None),
        ("type_fichier", "string", "Filtre par famille de format.", ["pdf", "tableur", "image", "texte", "tous"]),
        ("depuis_date", "string", "Date ISO-8601 de début de fenêtre.", None),
        ("limite", "integer", "Nombre maximal de fichiers listés.", None),
    ]),
    ("slack_lire_rappel_equipe", "Slack", "Consulte les rappels récurrents programmés dans les canaux opérationnels (clôture hebdomadaire, inventaire, astreintes).", [
        ("canal_id", "string", "Identifiant du canal cible.", None),
        ("statut_rappel", "string", "État du rappel programmé.", ["actif", "complete", "tous"]),
        ("inclure_prochaine_echeance", "boolean", "Calculer l'horodatage de la prochaine occurrence.", None),
    ]),
    ("slack_verifier_approbation_fil", "Slack", "Vérifie la présence d'une réaction de validation ou d'un message d'approbation par un manager autorisé dans un fil interne.", [
        ("canal_id", "string", "Identifiant du canal.", None),
        ("thread_ts", "string", "Horodatage du fil de demande d'approbation.", None),
        ("groupe_valideurs", "string", "Rôle requis pour considérer l'approbation recevable.", ["achats", "direction", "qualite", "finance"]),
        ("horodatage_limite", "string", "Date ISO-8601 maximale de prise en compte.", None),
    ]),
    ("slack_statut_astreinte", "Slack", "Indique qui est actuellement de permanence ou responsable d'escalade sur un périmètre opérationnel donné.", [
        ("equipe", "string", "Périmètre opérationnel interrogé.", ["atelier", "logistique", "it", "finance", "sav"]),
        ("date_iso", "string", "Date/heure ISO-8601 de référence.", None),
        ("inclure_suppleant", "boolean", "Retourner aussi le contact de secours niveau 2.", None),
    ]),

    # --- Serveur 3 : Drive / GED & Contrats (10 outils) ---
    ("drive_chercher_documents", "Drive", "Recherche des documents dans la GED d'entreprise (contrats, CGV, procédures qualité, notices) par mots-clés, dossier et type MIME.", [
        ("requete", "string", "Termes de recherche dans le titre ou le texte indexé.", None),
        ("dossier_racine", "string", "Espace GED ciblé.", ["contrats", "qualite", "juridique", "rh", "commercial", "tous"]),
        ("type_document", "string", "Format de fichier recherché.", ["pdf", "docx", "xlsx", "md", "tous"]),
        ("modifie_depuis", "string", "Date ISO-8601 minimale de dernière modification.", None),
        ("limite", "integer", "Nombre maximal de résultats retournés.", None),
    ]),
    ("drive_lire_metadonnees_fichier", "Drive", "Lit les métadonnées de gouvernance d'un document GED : propriétaire, version active, date de revue, droits de lecture et empreinte SHA-256.", [
        ("document_id", "string", "Identifiant unique du document dans la GED.", None),
        ("inclure_historique_versions", "boolean", "Inclure la liste des révisions antérieures archivées.", None),
        ("inclure_droits_acces", "boolean", "Inclure les groupes autorisés en lecture/écriture.", None),
    ]),
    ("drive_lire_extrait_document", "Drive", "Extrait un passage paginé d'un document texte ou PDF stocké dans la GED d'entreprise sans charger tout le classeur.", [
        ("document_id", "string", "Identifiant du document GED.", None),
        ("page_debut", "integer", "Numéro de première page à lire (1-indexé).", None),
        ("page_fin", "integer", "Numéro de dernière page à lire (max 10 pages par appel).", None),
        ("format_sortie", "string", "Format de rendu du texte extrait.", ["texte_brut", "markdown", "json_blocs"]),
    ]),
    ("drive_lister_contrats_fournisseurs", "Drive", "Liste les contrats-cadres et avenants tarifaires fournisseurs classés dans le clausier achats avec date d'effet et statut.", [
        ("fournisseur_nom", "string", "Filtre optionnel par raison sociale fournisseur.", None),
        ("statut_avenant", "string", "Statut de validité de l'avenant.", ["en_vigueur", "en_negociation", "expire", "tous"]),
        ("inclure_clauses_indexation", "boolean", "Extraire le résumé des clauses de révision tarifaire.", None),
        ("limite", "integer", "Nombre maximal de contrats retournés.", None),
    ]),
    ("drive_verifier_version_cgv", "Drive", "Retourne la version officielle actuellement en vigueur des Conditions Générales de Vente ou d'Achat avec sa date d'application.", [
        ("type_conditions", "string", "Jeu contractuel demandé.", ["cgv_clients", "cga_fournisseurs", "politique_sav", "charte_securite"]),
        ("date_application", "string", "Date ISO-8601 à laquelle vérifier la version opposable.", None),
        ("inclure_resume_changements", "boolean", "Inclure le journal des écarts par rapport à la version précédente.", None),
    ]),
    ("drive_lire_grille_tarifaire", "Drive", "Consulte une grille tarifaire négociée (remises par volume, frais de port franco, validité trimestrielle) archivée dans la GED.", [
        ("fournisseur_nom", "string", "Nom du fournisseur concerné.", None),
        ("exercice", "string", "Année ou trimestre de validité (ex. 2026-Q4).", None),
        ("reference_article", "string", "Filtre optionnel sur une référence produit précise.", None),
        ("inclure_frais_annexes", "boolean", "Inclure le barème des frais de port et découpe.", None),
    ]),
    ("drive_lister_sinistres_dossiers", "Drive", "Liste les dossiers de sinistres archivés en GED avec numéro de police, date de déclaration, franchise et statut d'indemnisation.", [
        ("statut_sinistre", "string", "État d'instruction du dossier sinistre.", ["ouvert", "attente_pieces", "expertise", "indemnise", "clos"]),
        ("type_sinistre", "string", "Nature du sinistre déclaré.", ["transport", "bris_machine", "atelier", "rc_exploitation"]),
        ("ouvert_depuis", "string", "Date ISO-8601 minimale d'ouverture.", None),
        ("limite", "integer", "Nombre maximal de dossiers retournés.", None),
    ]),
    ("drive_lire_police_assurance", "Drive", "Extrait les plafonds de garantie, franchises et exclusions d'une police d'assurance active stockée dans la GED.", [
        ("numero_police", "string", "Identifiant de la police d'assurance entreprise.", None),
        ("section", "string", "Section contractuelle ciblée.", ["garanties", "franchises", "exclusions", "delais_declaration", "avenants"]),
        ("date_sinistre", "string", "Date ISO-8601 de référence pour vérifier la couverture.", None),
    ]),
    ("drive_lister_rapports_qualite", "Drive", "Liste les fiches d'incidents qualité entrée/sortie (`LOG-`, `NC-`) archivées par le service contrôle métrologie.", [
        ("type_fiche", "string", "Famille de fiche qualité.", ["reception_fournisseur", "production_interne", "retour_client", "tous"]),
        ("statut_action", "string", "État de clôture de la non-conformité.", ["ouverte", "quarantaine", "avoir_attendu", "cloturee"]),
        ("depuis_date", "string", "Date ISO-8601 minimale.", None),
        ("limite", "integer", "Nombre maximal de fiches retournées.", None),
    ]),
    ("drive_verifier_signature_avenant", "Drive", "Vérifie dans le registre de signature électronique si un avenant ou contrat est contresigné par les deux parties.", [
        ("document_id", "string", "Identifiant du document ou de l'enveloppe de signature.", None),
        ("inclure_certificat_horodatage", "boolean", "Inclure les dates exactes de signature de chaque signataire.", None),
        ("verifier_pouvoir_signataire", "boolean", "Vérifier que le signataire figure dans la matrice de délégation.", None),
    ]),

    # --- Serveur 4 : GitHub / Jira Ops & Ingénierie (10 outils) ---
    ("github_lister_depots", "GitHub", "Liste les dépôts logiciels de l'organisation avec branche par défaut, visibilité, langage principal et date du dernier commit.", [
        ("visibilite", "string", "Visibilité des dépôts filtrés.", ["public", "prive", "interne", "tous"]),
        ("equipe", "string", "Filtre optionnel par équipe propriétaire.", None),
        ("tri", "string", "Ordre de tri des dépôts.", ["maj_desc", "nom_asc", "etoiles_desc"]),
        ("limite", "integer", "Nombre maximal de dépôts par page.", None),
    ]),
    ("github_lister_issues", "GitHub", "Liste les issues d'un dépôt avec état, étiquettes, assignés et jalon associé.", [
        ("depot", "string", "Nom complet du dépôt au format org/nom.", None),
        ("etat", "string", "État des issues.", ["open", "closed", "all"]),
        ("labels", "string", "Liste d'étiquettes séparées par des virgules.", None),
        ("depuis_date", "string", "Date ISO-8601 de dernière mise à jour.", None),
        ("limite", "integer", "Nombre maximal d'issues retournées.", None),
    ]),
    ("github_lire_pull_request", "GitHub", "Lit les métadonnées, la liste des fichiers modifiés, l'état des vérifications CI et les revues d'une pull request.", [
        ("depot", "string", "Nom complet du dépôt au format org/nom.", None),
        ("numero_pr", "integer", "Numéro de la pull request.", None),
        ("inclure_diff_stats", "boolean", "Inclure le nombre d'ajouts/suppressions par fichier.", None),
        ("inclure_checks_ci", "boolean", "Inclure le statut détaillé des jobs CI.", None),
    ]),
    ("github_lister_workflows_ci", "GitHub", "Consulte les dernières exécutions de pipelines CI/CD sur une branche donnée afin de repérer un échec de build ou de test.", [
        ("depot", "string", "Nom complet du dépôt.", None),
        ("branche", "string", "Nom de la branche Git ciblée.", None),
        ("statut_run", "string", "Filtre sur le résultat du pipeline.", ["success", "failure", "in_progress", "cancelled", "all"]),
        ("limite", "integer", "Nombre maximal d'exécutions retournées.", None),
    ]),
    ("github_lire_releases", "GitHub", "Liste les versions publiées (tags, notes de version et artefacts) d'un service ou connecteur interne.", [
        ("depot", "string", "Nom complet du dépôt.", None),
        ("inclure_prereleases", "boolean", "Inclure les pré-versions bêta et release candidates.", None),
        ("limite", "integer", "Nombre maximal de releases retournées.", None),
    ]),
    ("jira_chercher_tickets", "Jira", "Exécute une recherche filtrée dans les projets Jira (bugs, demandes métier, incidents production) avec statut et sprint.", [
        ("projet_cle", "string", "Clé du projet Jira (ex. OPS, ERP, DATA).", None),
        ("statut", "string", "Statut de workflow Jira.", ["a_faire", "en_cours", "en_revue", "bloque", "termine", "tous"]),
        ("priorite", "string", "Priorité opérationnelle du ticket.", ["P1", "P2", "P3", "P4", "toutes"]),
        ("mots_cles", "string", "Recherche texte dans le résumé et la description.", None),
        ("limite", "integer", "Nombre maximal de tickets retournés.", None),
    ]),
    ("jira_lire_ticket", "Jira", "Récupère le détail complet d'un ticket Jira, ses sous-tâches, ses liens d'incident et ses commentaires récents.", [
        ("ticket_cle", "string", "Clé unique du ticket (ex. OPS-412).", None),
        ("inclure_commentaires", "boolean", "Inclure les commentaires de suivi.", None),
        ("inclure_changelog", "boolean", "Inclure l'historique des transitions de statut.", None),
    ]),
    ("jira_lister_sprints_actifs", "Jira", "Liste les sprints en cours et planifiés d'un tableau Agile avec dates, vélocité et nombre de points restants.", [
        ("tableau_id", "integer", "Identifiant numérique du tableau Scrum/Kanban.", None),
        ("etat_sprint", "string", "État du sprint.", ["active", "future", "closed"]),
        ("inclure_metriques_burndown", "boolean", "Inclure l'avancement quotidien en points.", None),
    ]),
    ("ops_lire_alertes_monitoring", "Ops", "Consulte les alertes d'observabilité actives (latence API, erreurs HTTP 5xx, saturation disque, expiration certificats).", [
        ("severite", "string", "Niveau de criticité de l'alerte.", ["info", "warning", "critical", "toutes"]),
        ("service", "string", "Nom du microservice ou connecteur surveillé.", None),
        ("statut_alerte", "string", "État courant de l'alerte.", ["firing", "acknowledged", "resolved"]),
        ("fenetre_heures", "integer", "Fenêtre rétroactive en heures (1 à 168).", None),
    ]),
    ("ops_verifier_sante_connecteurs", "Ops", "Vérifie la disponibilité, la latence p95 et l'état des jetons OAuth des connecteurs externes de la plateforme.", [
        ("connecteur", "string", "Nom du connecteur externe ou 'tous'.", None),
        ("inclure_expiration_tokens", "boolean", "Afficher les dates d'expiration des accès OAuth sans exposer de secret.", None),
        ("environnement", "string", "Environnement ciblé.", ["dev", "staging", "prod"]),
    ]),

    # --- Serveur 5 : ERP Stocks, Trésorerie & Notes de frais (9 outils) ---
    ("erp_consulter_stock_article", "ERP", "Consulte le stock physique disponible, le stock réservé et le seuil de réapprovisionnement d'une référence atelier.", [
        ("reference_article", "string", "Code article interne (ex. BOUL-M10, PROF-ALU).", None),
        ("entrepot", "string", "Site de stockage ciblé.", ["lyon_principal", "lyon_quai_b", "annexe_est", "tous"]),
        ("inclure_commandes_en_transit", "boolean", "Inclure les quantités attendues sur commandes ouvertes.", None),
        ("inclure_lots_quarantaine", "boolean", "Inclure les lots bloqués par le contrôle qualité.", None),
    ]),
    ("erp_lister_mouvements_stock", "ERP", "Liste les entrées quai, sorties production et retours fournisseurs enregistrés sur une période pour un article donné.", [
        ("reference_article", "string", "Code article interne.", None),
        ("type_mouvement", "string", "Sens du mouvement de stock.", ["entree", "sortie", "retour_fournisseur", "inventaire", "tous"]),
        ("date_debut", "string", "Date ISO-8601 de début.", None),
        ("date_fin", "string", "Date ISO-8601 de fin.", None),
        ("limite", "integer", "Nombre maximal de lignes retournées.", None),
    ]),
    ("erp_lister_retours_rma", "ERP", "Liste les dossiers de retour marchandise fournisseur (RMA) en attente d'enlèvement ou d'avoir compensatoire.", [
        ("fournisseur_nom", "string", "Filtre optionnel sur le fournisseur.", None),
        ("statut_rma", "string", "État du retour fournisseur.", ["ouvert", "expedie", "avoir_recu", "clos"]),
        ("depuis_date", "string", "Date ISO-8601 minimale.", None),
        ("limite", "integer", "Nombre maximal de dossiers RMA.", None),
    ]),
    ("erp_consulter_solde_tresorerie", "ERP", "Retourne la position de trésorerie agrégée par compte bancaire et le prévisionnel d'encaissements/décaissements à 4 semaines.", [
        ("horizon_semaines", "integer", "Horizon de projection en semaines (1 à 12).", None),
        ("inclure_lots_sepa_en_attente", "boolean", "Intégrer les campagnes SEPA préparées non encore signées.", None),
        ("devise", "string", "Devise de consolidation.", ["EUR", "USD"]),
    ]),
    ("erp_lister_campagnes_sepa", "ERP", "Liste les lots de virements SEPA préparés, leur montant total, le nombre de factures incluses et l'état de double signature.", [
        ("statut_lot", "string", "État du lot SEPA.", ["brouillon", "attente_signature_1", "attente_signature_2", "transmis_banque", "execute"]),
        ("depuis_date", "string", "Date ISO-8601 de création minimale.", None),
        ("limite", "integer", "Nombre maximal de lots retournés.", None),
    ]),
    ("erp_verifier_fiche_iban_fournisseur", "ERP", "Vérifie le statut de contrôle (contre-appel téléphonique validé ou changement récent) des coordonnées bancaires d'un fournisseur sans exposer l'IBAN complet.", [
        ("fournisseur_nom", "string", "Raison sociale du fournisseur.", None),
        ("siret", "string", "SIRET à 14 chiffres du fournisseur.", None),
        ("inclure_date_dernier_contre_appel", "boolean", "Retourner la date de dernière vérification humaine.", None),
    ]),
    ("erp_lister_notes_de_frais", "ERP", "Liste les notes de frais soumises par les collaborateurs avec montant TTC, catégorie et indicateur de dépassement de plafond.", [
        ("statut_ndf", "string", "État de validation de la note de frais.", ["soumise", "a_verifier", "approuvee", "rejetee", "remboursee"]),
        ("mois_reference", "string", "Mois comptable au format AAAA-MM.", None),
        ("uniquement_depassements", "boolean", "Ne retourner que les dépenses au-dessus des plafonds internes.", None),
        ("limite", "integer", "Nombre maximal de notes retournées.", None),
    ]),
    ("erp_consulter_balance_agee", "ERP", "Génère la synthèse de la balance âgée clients ou fournisseurs ventilée par tranches de retard (0-30 j, 31-60 j, > 60 j).", [
        ("type_tiers", "string", "Catégorie de tiers analysée.", ["clients", "fournisseurs"]),
        ("date_arrete", "string", "Date d'arrêté comptable ISO-8601.", None),
        ("seuil_montant_min_eur", "number", "Montant minimal d'affichage en euros.", None),
        ("exclure_ecritures_lettrees", "boolean", "Exclure les écritures déjà lettrées.", None),
    ]),
    ("erp_lister_centres_couts", "ERP", "Liste les codes analytiques et budgets consommés par atelier ou projet pour l'imputation comptable mensuelle.", [
        ("exercice", "string", "Exercice fiscal (ex. 2026).", None),
        ("departement", "string", "Filtre optionnel par département.", ["atelier", "achats", "logistique", "commercial", "admin", "tous"]),
        ("inclure_engage_non_facture", "boolean", "Ajouter les commandes engagées non encore facturées.", None),
    ]),
]

assert len(_SPECS) == 49, f"Attendu 49 outils PME, obtenu {len(_SPECS)}"


def build_pme_inert_tools_schema() -> list[dict[str, Any]]:
    """Construit les 49 schémas JSON d'outils PME au format MCP / Interactions API."""
    tools: list[dict[str, Any]] = []
    for name, server, desc, params in _SPECS:
        props: dict[str, Any] = {}
        required: list[str] = []
        for idx, (pname, ptype, pdesc, enum_vals) in enumerate(params):
            spec: dict[str, Any] = {"type": ptype, "description": pdesc}
            if enum_vals:
                spec["enum"] = enum_vals
            props[pname] = spec
            if idx == 0:
                required.append(pname)
        tools.append(
            {
                "type": "function",
                "name": name,
                "description": (
                    f"[Connecteur MCP {server} · lecture seule] {desc} "
                    f"Retourne un objet JSON structuré avec horodatage, métadonnées de pagination et code de statut."
                ),
                "parameters": {
                    "type": "object",
                    "properties": props,
                    "required": required,
                },
            }
        )
    return tools


PME_INERT_TOOLS: list[dict[str, Any]] = build_pme_inert_tools_schema()
PME_INERT_TOOL_NAMES: set[str] = {t["name"] for t in PME_INERT_TOOLS}


if __name__ == "__main__":
    raw = str(PME_INERT_TOOLS)
    print(f"Nombre d'outils PME inertes : {len(PME_INERT_TOOLS)}")
    print(f"Taille brute JSON approx. : {len(raw):,} caractères (~{len(raw)//4:,} tokens estimés)")
