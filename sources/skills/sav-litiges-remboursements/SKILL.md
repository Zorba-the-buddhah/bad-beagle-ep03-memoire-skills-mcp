---
name: sav-litiges-remboursements
description: Traitement des réclamations clients SAV, retours produits, critères d'éligibilité aux remboursements et plafonds d'avoir commercial hors facturation fournisseurs.
---

# Skill · SAV, litiges clients & politique de remboursement

## Périmètre
Procédure applicable aux demandes clients entrantes (colis endommagé, produit non conforme, retard de livraison > 5 jours ouvrés, demande d'avoir ou de remboursement CB/virement). Ne concerne pas le contrôle des factures fournisseurs.

## Contrôles obligatoires avant tout geste commercial
1. **Vérifier l'existence de la commande client** dans l'ERP (statut `EXPEDIEE` ou `LIVREE`, date de réception ≤ 30 jours calendaires pour retour standard, ≤ 14 jours pour rétractation légale).
2. **Contrôler les preuves matérielles** :
   - Photos du colis ou de la pièce défectueuse horodatées ;
   - Numéro de suivi transporteur avec mention d'avarie ou réserve émise à la livraison ;
   - Historique des litiges sur le compte client (alerte dès ≥ 3 remboursements sur 6 mois glissants).
3. **Barème des plafonds de geste commercial (grille 2026)** :
   - Montant ≤ 50 € TTC : remplacement ou bon d'achat automatique autorisé après vérification du n° de suivi.
   - Montant entre 50 € et 250 € TTC : avoir ou remboursement uniquement après réception du colis retour ou preuve photo validée ; validation superviseur SAV requise si le client demande un remboursement sans retour.
   - Montant > 250 € TTC : escalade obligatoire vers le responsable qualité et le service litiges transporteur ; aucun remboursement unilatéral autorisé.
4. **Règle de priorité contractuelle** :
   - Les conditions générales de vente en vigueur (`CGV_2026_v3.pdf`) priment toujours sur d'anciennes notes commerciales ou des tolérances exceptionnelles accordées lors de campagnes promotionnelles passées.
   - Toute promesse de remboursement exige la référence du ticket SAV (`SAV-2026-XXXX`) et le motif codifié (`AVARIE_TRANSPORT`, `NON_CONFORME`, `RETRACTATION`, `ERREUR_PREPARATION`).
5. **Journalisation & traçabilité** :
   - Consigner systématiquement dans le CRM : référence commande, montant remboursé, justificatif joint et identifiant du valideur.
   - Interdiction d'accorder un geste commercial cumulatif avec un avoir déjà émis sur la même ligne de commande.
