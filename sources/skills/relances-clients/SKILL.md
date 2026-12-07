---
name: relances-clients
description: "Gestion du recouvrement amiable et des relances clients sur factures échues : lettrage préalable, gradation J+7 / J+21 / J+35 et suspension des relances en cas de litige ouvert."
---

# Skill · Relances clients & suivi des impayés

## Périmètre
Suivi de la balance âgée clients et préparation des relances amiables sur créances échues non réglées.

## Séquence de contrôle avant envoi de relance
1. **Vérifier le lettrage bancaire** : contrôler les derniers relevés de virement (J-3 à J) afin d'éviter toute relance intempestive sur un paiement déjà reçu en cours d'affectation.
2. **Vérifier l'absence de litige SAV ou d'avoir en cours** : si un ticket `SAV-` ou une demande d'avoir est ouvert sur la facture, geler immédiatement la relance jusqu'à résolution.
3. **Gradation des relances** :
   - Niveau 1 (`J+7`) : rappel courtois avec duplicata PDF de la facture et RIB.
   - Niveau 2 (`J+21`) : relance ferme demandant une date précise de règlement sous 5 jours ouvrés.
   - Niveau 3 (`J+35`) : escalade direction financière pour validation de mise en demeure avant blocage des nouvelles expéditions.
4. **Interdiction d'envoi autonome** : les relances de niveau 2 et 3 sont préparées en brouillon et exigent une validation humaine avant expédition.
