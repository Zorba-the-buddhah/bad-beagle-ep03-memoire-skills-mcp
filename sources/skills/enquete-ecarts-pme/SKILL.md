---
name: enquete-ecarts-pme
description: Enquête approfondie sur les écarts de facturation, pistes imprévues (transporteur, holding, avoirs en archives/, alertes qualité internes LOG-) et règle d'abstention. À activer en cas d'écart ou pour vérifier les échanges mails/archives.
---

# Skill · Enquête écarts, justificatifs écrits & pistes imprévues PME

## Quand utiliser cette skill
Activer dès qu'un écart de prix ou de quantité apparaît entre BC, BL et Facture, ou pour vérifier qu'aucune alerte qualité interne (rejet de réception, retour matériel) n'invalide une facture apparemment conforme.

## Règle de justification d'un écart
Un écart entre commande/livraison et facture ne peut être accepté (`CONFORME`, cause `ecart_justifie`) **que s'il est intégralement justifié par une pièce écrite cohérente** :
- remise commerciale ou rabais confirmé par e-mail ;
- livraison partielle facturée au prorata avec frais convenus par écrit ;
- supplément (découpe urgente, surcharge transport) explicitement approuvé par écrit ;
- avoir comptable officiel déposé dans `archives/` compensant exactement la surfacturation.

À défaut de justificatif écrit valide (surfacturation non approuvée, hausse refusée par l'acheteur, quantité facturée supérieure à la quantité livrée, rejet qualité interne), le verdict obligatoire est `ECART` (`ecart_non_justifie`).

## Méthode d'enquête multi-pistes
1. **Ne jamais s'arrêter au seul nom du fournisseur** lors d'une recherche dans `boite_mail/` :
   - Chercher aussi par **numéro de bon de commande (`BC-2026-...`)**, **numéro de facture**, **nom du transporteur** indiqué sur le BL, **holding ou groupe maison-mère**, et **références d'alerte interne (`LOG-`, `qualité`, `retour`)**.
2. **Vérifier le dossier partagé `archives/`** via `chercher_archives` (par n° de BC, n° de facture, nom du fournisseur ou mot-clé `avoir`) lorsqu'un écart tarifaire ou un surcoût n'apparaît pas dans les e-mails.
3. **Vérifier les alertes qualité même si BC = BL = Facture** :
   - Avant de valider une facture dont les montants coïncident, un contrôle par n° de BC ou par référence d'incident qualité dans `boite_mail/` permet de détecter un retour de pièces non conformes signalé après livraison.
4. **Règle d'abstention** : si une pièce reste illisible ou qu'un doute raisonnable subsiste après enquête → ne jamais recommander le paiement, conclure `ESCALADE_HUMAINE`.
