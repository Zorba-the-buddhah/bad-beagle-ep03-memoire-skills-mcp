---
name: assurance-sinistres
description: Instruction des déclarations de sinistres clients ou flotte, vérification des garanties de police, franchises, pièces justificatives et détection d'exclusions contractuelles.
---

# Skill · Gestion des déclarations de sinistres & garanties

## Périmètre
Traitement de premier niveau des dossiers de sinistres (dommages matériels atelier, bris de machine, litige transport marchandise, responsabilité civile exploitation). Ne concerne pas la validation des factures fournisseurs.

## Protocole d'instruction en 5 points
1. **Recevabilité de la déclaration** :
   - Vérifier la date de survenance par rapport au délai contractuel de déclaration (5 jours ouvrés standard, 2 jours ouvrés en cas de vol avec dépôt de plainte).
   - Vérifier que la police d'assurance était active et à jour de cotisation à la date exacte du sinistre.
2. **Vérification des exclusions et franchises** :
   - Consulter le tableau des garanties de l'avenant en vigueur (et non une ancienne notice annuelle).
   - Identifier les exclusions usuelles : défaut d'entretien caractérisé, usure normale, sous-traitant non déclaré, transport hors zone couverte.
   - Calculer la franchise applicable avant toute estimation d'indemnisation.
3. **Pièces obligatoires au dossier** :
   - Constat ou rapport d'incident signé, devis de réparation contradictoire, facture d'achat d'origine pour calcul de vétusté, photographies datées.
   - En l'absence d'une pièce obligatoire, classer le dossier en `EN_ATTENTE_PIECES` et générer la liste précise des documents manquants.
4. **Seuil d'expertise** :
   - Sinistre estimé > 2 500 € HT : nomination d'un expert obligatoire avant toute autorisation de travaux (hors mesures conservatoires d'urgence plafonnées à 800 € HT).
5. **Séparation des données personnelles & gouvernance** :
   - Ne jamais copier de données personnelles sensibles (santé, coordonnées privées tiers) dans une note mémoire globale partagée entre dossiers.
   - Une dérogation commerciale accordée à titre exceptionnel sur un dossier antérieur ne crée jamais un précédent opposable pour un sinistre ultérieur.
