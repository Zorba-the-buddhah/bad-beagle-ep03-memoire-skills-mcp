---
name: cloture-tresorerie
description: Préparation hebdomadaire du plan de trésorerie, séquençage des campagnes de virements SEPA, rapprochement bancaire et contrôle de double signature au-delà des seuils.
---

# Skill · Clôture mensuelle & pilotage de trésorerie

## Périmètre
Consolidation des flux de trésorerie prévisionnels à 4 semaines et préparation des remises de virements fournisseurs (SEPA pain.001).

## Contrôles de clôture hebdomadaire
1. **Rapprochement bancaire** : pointer 100 % des écritures du relevé bancaire contre le journal de banque ; isoler tout écart non lettré > 5 € depuis plus de 10 jours.
2. **Préparation de la campagne de paiement** :
   - N'inclure dans le lot SEPA que les factures disposant d'un statut validé humainement (`BON_A_PAYER`) et dont l'IBAN correspond exactement à la fiche fournisseur vérifiée par contre-appel.
   - Tout changement d'IBAN fournisseur déclenche un blocage automatique et un contre-appel sur un numéro connu (jamais celui figurant sur le nouvel e-mail).
3. **Seuils de signature** :
   - Lot ≤ 10 000 € : validation simple responsable administratif et financier.
   - Lot > 10 000 € ou virement unitaire > 5 000 € : double validation direction générale requise.
4. **Archivage** : conserver la piste d'audit horodatée reliant chaque virement à sa facture, son bon de commande et l'identifiant du valideur.
