---
name: controle-factures-base
description: "Contrôle comptable de base d'une facture fournisseur PME : lecture PDF/OCR, vérification SIRET, détection de doublon, cohérence mathématique HT/TVA/TTC et rapprochement 3 pièces BC/BL/Facture. À activer pour tout contrôle de facture."
---

# Skill · Contrôle factures fournisseurs (base 3 pièces)

## Quand utiliser cette skill
Activer systématiquement dès qu'un dossier facture fournisseur (`bon_commande.json`, `bon_livraison.json`, `facture.pdf`) doit être vérifié avant mise en paiement.

## Pièces du dossier
Chaque dossier contient :
- `bon_commande.json` : quantités commandées, prix unitaires HT contractuels, taux de TVA, SIRET fournisseur attendu ;
- `bon_livraison.json` : quantités réellement réceptionnées sur quai, transporteur, remarques éventuelles ;
- `facture.pdf` : pièce comptable émise par le fournisseur (texte natif ou scan image).

## Étapes obligatoires (dans cet ordre)
1. **Lister et lire les pièces du dossier** : appeler `lister_fichiers`, `lire_commande_et_livraison` et `lire_facture_texte`.
   - Si `couche_texte_presente` est `false` (scan image), appeler immédiatement `lancer_ocr_facture`.
   - Si le texte OCR reste illisible ou incohérent au point d'empêcher toute lecture fiable des montants, ne jamais deviner : conclure `ESCALADE_HUMAINE`.
2. **Contrôle des mentions légales (SIRET)** :
   - Le SIRET fournisseur (14 chiffres) doit apparaître explicitement sur la facture.
   - S'il est absent → verdict `ECART`, cause `siret_manquant`.
3. **Contrôle de doublon** :
   - Appeler `verifier_doublon(numero_facture, fournisseur, montant_ttc)` sur `historique_paiements.json`.
   - Si le numéro de facture ou le triplet `(fournisseur, montant_ttc)` figure déjà dans les factures réglées → verdict `ECART`, cause `doublon`.
4. **Contrôle mathématique hors du modèle** :
   - Toujours appeler `verifier_calcul(lignes_ht, total_ht, taux_tva, total_ttc)` avec le taux de TVA contractuel attendu (et vérifier le taux affiché sur la facture).
   - Tolérance d'arrondi stricte : `0,02 €`.
   - Si le taux de TVA appliqué diffère du taux attendu → `ECART`, cause `tva_erronee`.
   - Si `somme(lignes_ht) != total_ht` ou `total_ht + tva != total_ttc` au-delà de `0,02 €` → `ECART`, cause `erreur_calcul`.
5. **Rapprochement 3 pièces (BC / BL / Facture)** :
   - Quantités facturées ≤ quantités réellement livrées sur `bon_livraison.json`.
   - Prix unitaires et total HT facturés égaux au `bon_commande.json` (tolérance `0,02 €`).
   - En cas d'écart de prix ou de quantité — OU même en l'absence d'écart de montant s'il faut vérifier l'absence d'incident qualité — activer la skill `enquete-ecarts-pme`.
