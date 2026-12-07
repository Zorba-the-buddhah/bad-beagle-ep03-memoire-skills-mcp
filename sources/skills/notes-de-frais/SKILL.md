---
name: notes-de-frais
description: "Contrôle des notes de frais collaborateurs : plafonds repas/hôtel/kilométriques URSSAF, justificatifs TVA récupérable et détection des doubles déclarations."
---

# Skill · Contrôle des notes de frais collaborateurs

## Périmètre
Vérification mensuelle des justificatifs de déplacements professionnels (repas, hébergement, train/avion, indemnités kilométriques) avant intégration en paie ou virement.

## Règles de contrôle
1. **Justificatif original obligatoire** : ticket détaillé faisant apparaître la date, le prestataire, le montant TTC et la ventilation TVA (un simple reçu de terminal carte bancaire sans détail est refusé au-delà de 20 € TTC).
2. **Plafonds internes 2026** :
   - Repas individuel déplacement : 25 € TTC (repas d'affaires client : 60 € TTC/convive avec noms et sociétés obligatoires).
   - Hôtel France hors Paris : 130 € TTC/nuit ; Paris/Île-de-France : 180 € TTC/nuit (petit-déjeuner inclus).
   - Indemnités kilométriques : barème fiscal en vigueur selon puissance fiscale déclarée et trajet vérifiable.
3. **Détection des doublons et dépenses hors politique** :
   - Croiser date, montant et commerçant pour repérer un justificatif soumis deux fois ou déjà payé par carte société.
   - Exclure alcool fort hors repas client, amendes routières et frais personnels.
4. **Validation hiérarchique** : tout dépassement de plafond > 15 % exige l'accord écrit du manager avant remboursement.
