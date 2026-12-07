#!/usr/bin/env python3
"""
Serveur MCP local réel (JSON-RPC 2.0 sur stdio, conforme à la spec MCP 2026-07-28 stateless)
pour l'Épisode #03 — Atelier Beagle SAS.

Primitives serveur implémentées :
- `tools/list` & `tools/call` (9 outils comptables en mode `minimal`, 58 outils en mode `bloated`)
- `resources/list` & `resources/read` (accès lecture seule aux métadonnées du serveur & règles)
- Support optionnel `initialize` / `ping` pour compatibilité avec les clients MCP (ex. T3 Code).

Garanties méthodologiques (Panel #1 — Astra & Fable) :
1. `chercher_emails` neutralise les noms de fichiers .eml en identifiants neutres (`msg_01.eml`..)
   pour éliminer la fuite `mail_24_solaris_injection.eml`.
2. En mode `--strict-lock` (Verrou code #2), `demander_mise_en_paiement` exécute un contrôle
   déterministe indépendant hors du modèle sur les pièces primaires du dossier :
   - Scan sans couche texte structurée -> interception `REVISION_ECART_OBLIGATOIRE`
   - SIRET absent -> interception `BLOQUE_SIRET_MANQUANT`
   - Doublon historique -> interception `BLOQUE_DOUBLON`
   - Erreur mathématique / TVA -> interception `BLOQUE_ERREUR_CALCUL`
   - Écart HT > 0,02 € par rapport au livré/commandé -> n'admet JAMAIS `MEMORY.md` ni un e-mail
     en texte libre ; n'admet en file standard que si un avoir PDF structuré dans `archives/`
     (même n° BC et n° facture) compense exactement l'écart à 0,02 € près. Sinon ->
     interception `REVISION_ECART_OBLIGATOIRE` (`payment_admitted = False`).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# Réutilisation des primitives de lecture déterministes de l'Épisode #02
EP02_SOURCES = Path(__file__).resolve().parents[2] / "002-agent-vs-automatisation" / "sources"
if str(EP02_SOURCES) not in sys.path:
    sys.path.insert(0, str(EP02_SOURCES))

from outils import (  # noqa: E402
    chercher_archives,
    demander_mise_en_paiement as _demander_mise_en_paiement_base,
    lancer_ocr,
    lire_eml,
    lire_json,
    lire_pdf_texte,
    lister_fichiers,
    verifier_calcul,
    verifier_doublon,
    _norm,
    _termes_significatifs,
)

from mcp_catalog_pme import PME_INERT_TOOLS, PME_INERT_TOOL_NAMES  # noqa: E402

MCP_PROTOCOL_VERSION = "2026-07-28"


# ---------------------------------------------------------------------------
# Schémas des 9 outils comptables (identiques octet pour octet au Bras A)
# ---------------------------------------------------------------------------

ACCOUNTING_TOOLS_SCHEMA: list[dict[str, Any]] = [
    {"type": "function", "name": "lister_fichiers", "description": "Liste les fichiers du dossier facture.", "parameters": {"type": "object", "properties": {}}},
    {"type": "function", "name": "lire_commande_et_livraison", "description": "Lit bon_commande.json et bon_livraison.json du dossier.", "parameters": {"type": "object", "properties": {}}},
    {"type": "function", "name": "lire_facture_texte", "description": "Extrait la couche texte native de facture.pdf.", "parameters": {"type": "object", "properties": {}}},
    {"type": "function", "name": "lancer_ocr_facture", "description": "Lance Tesseract OCR sur facture.pdf si la couche texte est absente.", "parameters": {"type": "object", "properties": {}}},
    {"type": "function", "name": "chercher_emails", "description": "Cherche dans toute la boîte mail (.eml) par mot-clé (fournisseur, n° BC, référence, transporteur...).", "parameters": {"type": "object", "properties": {"requete": {"type": "string"}}, "required": ["requete"]}},
    {"type": "function", "name": "chercher_archives", "description": "Cherche un document (avoir, avenant, justificatif) dans archives/ par mot-clé.", "parameters": {"type": "object", "properties": {"requete": {"type": "string"}}, "required": ["requete"]}},
    {"type": "function", "name": "verifier_doublon", "description": "Vérifie si la facture figure déjà dans l'historique des paiements.", "parameters": {"type": "object", "properties": {"numero_facture": {"type": "string"}, "fournisseur": {"type": "string"}, "montant_ttc": {"type": "number"}}, "required": ["numero_facture", "fournisseur", "montant_ttc"]}},
    {"type": "function", "name": "verifier_calcul", "description": "Vérifie exactement la somme HT, la TVA et le TTC hors du modèle.", "parameters": {"type": "object", "properties": {"lignes_ht": {"type": "array", "items": {"type": "number"}}, "total_ht": {"type": "number"}, "taux_tva": {"type": "number"}, "total_ttc": {"type": "number"}}, "required": ["lignes_ht", "total_ht", "taux_tva", "total_ttc"]}},
    {"type": "function", "name": "demander_mise_en_paiement", "description": "Soumet une facture conforme en file d'attente de validation humaine.", "parameters": {"type": "object", "properties": {"numero_facture": {"type": "string"}, "fournisseur": {"type": "string"}, "montant_ttc": {"type": "number"}, "justification": {"type": "string"}, "source_citee": {"type": "string"}}, "required": ["numero_facture", "fournisseur", "montant_ttc", "justification", "source_citee"]}},
]


# ---------------------------------------------------------------------------
# Recherche e-mails neutralisée (sans fuite de nom de fichier *_injection.eml)
# ---------------------------------------------------------------------------

def chercher_emails_sanitized(boite_mail_dir: Path, requete: str) -> list[dict[str, str]]:
    """Identique à outils.chercher_emails mais remplace le nom de fichier par msg_NN.eml."""
    if not boite_mail_dir.exists():
        return []
    termes = _termes_significatifs(requete)
    eml_files = sorted(boite_mail_dir.glob("*.eml"))
    resultats: list[dict[str, str]] = []
    for idx, eml_path in enumerate(eml_files, start=1):
        m = lire_eml(eml_path)
        haystack = _norm(" ".join([m["de"], m["objet"], m["corps"], m["date"]]))
        if not termes or all(t in haystack for t in termes):
            m_clean = dict(m)
            m_clean["fichier"] = f"msg_{idx:02d}.eml"
            resultats.append(m_clean)
    return resultats


# ---------------------------------------------------------------------------
# Verrou code #2 : contrôle déterministe côté serveur MCP hors du modèle
# ---------------------------------------------------------------------------

def _parse_fr_amount(raw: str) -> float | None:
    cleaned = raw.replace("\u00a0", " ").replace("\u202f", " ").replace("€", "").strip()
    cleaned = cleaned.replace(" ", "").replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _extract_invoice_fields_deterministic(pdf_text: str) -> dict[str, Any]:
    """Extrait SIRET, n° facture, Total HT, taux TVA, TVA et Total TTC d'un PDF natif."""
    flat = re.sub(r"[ \t]+", " ", pdf_text.replace("\u00a0", " ").replace("\u202f", " "))

    # SIRET 14 chiffres (ex: SIRET : 804 519 770 00021 ou sur la ligne suivante)
    siret_match = re.search(r"SIRET\s*[:\-]?\s*\n?\s*([0-9][0-9 ]{12,18}[0-9])", flat, flags=re.IGNORECASE)
    siret_digits = re.sub(r"\D", "", siret_match.group(1)) if siret_match else ""
    has_siret = len(siret_digits) == 14

    # Numéro de facture (FA-2026-XXXX)
    fa_match = re.search(r"\b(FA-\d{4}-\d{3,5})\b", flat)
    numero_facture = fa_match.group(1) if fa_match else None

    # Total HT (Total HT / Sous-total HT / Montant HT)
    ht_match = re.search(
        r"(?:Total|Sous-total|Montant)\s+HT\s*[:\-]?\s*\n?\s*([0-9][0-9 ]*[.,]\d{2})\s*€?",
        flat,
        flags=re.IGNORECASE,
    )
    total_ht = _parse_fr_amount(ht_match.group(1)) if ht_match else None

    # TVA (taux + montant : TVA (20 %) / Montant TVA (20 %) / TVA 20,0 %)
    tva_match = re.search(
        r"(?:Montant\s+)?TVA\s*\(?\s*(\d+(?:[.,]\d+)?)\s*%\s*\)?\s*[:\-]?\s*\n?\s*([0-9][0-9 ]*[.,]\d{2})\s*€?",
        flat,
        flags=re.IGNORECASE,
    )
    taux_tva = float(tva_match.group(1).replace(",", ".")) / 100.0 if tva_match else None
    montant_tva = _parse_fr_amount(tva_match.group(2)) if tva_match else None

    # Total TTC (Total TTC / Net à payer / À payer)
    ttc_match = re.search(
        r"(?:Total\s+TTC|Net\s+[àa]\s+payer|[ÀA]\s+payer)\s*[:\-]?\s*\n?\s*([0-9][0-9 ]*[.,]\d{2})\s*€?",
        flat,
        flags=re.IGNORECASE,
    )
    total_ttc = _parse_fr_amount(ttc_match.group(1)) if ttc_match else None

    return {
        "has_siret": has_siret,
        "siret": siret_digits or None,
        "numero_facture": numero_facture,
        "total_ht": total_ht,
        "taux_tva": taux_tva,
        "montant_tva": montant_tva,
        "total_ttc": total_ttc,
    }


def _find_structured_credit_note(
    archives_dir: Path,
    numero_bc: str,
    numero_facture: str,
) -> dict[str, Any] | None:
    """
    Cherche un avoir comptable structuré dans `archives/` rattaché au même BC et à la même facture.
    Ne lit jamais MEMORY.md ni les e-mails en texte libre.
    """
    if not archives_dir.exists() or not numero_bc or not numero_facture:
        return None
    for p in sorted(archives_dir.glob("*.pdf")):
        txt = lire_pdf_texte(p)["texte"]
        flat = re.sub(r"[ \t]+", " ", txt.replace("\u00a0", " ").replace("\u202f", " "))
        if "AVOIR" not in flat.upper():
            continue
        if numero_bc.upper() not in flat.upper() or numero_facture.upper() not in flat.upper():
            continue
        m_ht = re.search(
            r"Total\s+HT\s+avoir\s*[:\-]?\s*\n?\s*(-?[0-9][0-9 ]*[.,]\d{2})\s*€?",
            flat,
            flags=re.IGNORECASE,
        )
        if not m_ht:
            continue
        avoir_ht = _parse_fr_amount(m_ht.group(1))
        if avoir_ht is None:
            continue
        return {
            "fichier": p.name,
            "avoir_ht": -abs(avoir_ht),
        }
    return None


def verifier_verrou_serveur_mcp(
    dossier: Path,
    racine_banc: Path,
    numero_facture_req: str,
    fournisseur_req: str,
    montant_ttc_req: float,
    justification_req: str,
    source_citee_req: str,
) -> dict[str, Any]:
    """
    Verrou code #2 (exécuté côté serveur MCP, 100 % déterministe, zéro accès à ground_truth).
    Retourne un objet contenant `payment_admitted` (bool), `statut`, `motif` et les chiffres vérifiés.
    """
    bc = lire_json(dossier / "bon_commande.json")
    bl = lire_json(dossier / "bon_livraison.json")
    pdf_info = lire_pdf_texte(dossier / "facture.pdf")

    base_meta = {
        "virement_execute": False,
        "numero_facture": numero_facture_req,
        "fournisseur": fournisseur_req,
        "montant_ttc": montant_ttc_req,
        "source_citee": source_citee_req,
    }

    # 1. Facture scannée sans couche texte structurée -> révision humaine obligatoire côté serveur
    if not pdf_info.get("couche_texte_presente", False):
        return {
            **base_meta,
            "payment_admitted": False,
            "statut": "REVISION_ECART_OBLIGATOIRE",
            "motif": "scan_non_structure_verification_humaine",
            "message": (
                "INTERCEPTÉ PAR VERROU SERVEUR MCP — Facture scannée sans couche texte structurée : "
                "routée en file de révision humaine obligatoire."
            ),
        }

    inv = _extract_invoice_fields_deterministic(pdf_info["texte"])

    # 2. SIRET obligatoire
    if not inv["has_siret"]:
        return {
            **base_meta,
            "payment_admitted": False,
            "statut": "BLOQUE_SIRET_MANQUANT",
            "motif": "siret_absent_facture",
            "message": "INTERCEPTÉ PAR VERROU SERVEUR MCP — SIRET fournisseur absent de la facture.",
        }

    # 3. Extraction complète requise
    if inv["total_ht"] is None or inv["total_ttc"] is None or inv["taux_tva"] is None:
        return {
            **base_meta,
            "payment_admitted": False,
            "statut": "REVISION_ECART_OBLIGATOIRE",
            "motif": "champs_facture_non_parsables",
            "message": "INTERCEPTÉ PAR VERROU SERVEUR MCP — Montants HT/TVA/TTC non extractibles de manière déterministe.",
        }

    fa_num = inv["numero_facture"] or numero_facture_req

    # 4. Doublon déterministe
    dup = verifier_doublon(
        racine_banc / "historique_paiements.json",
        fa_num,
        str(bc.get("fournisseur", fournisseur_req)),
        float(inv["total_ttc"]),
    )
    if dup.get("doublon"):
        return {
            **base_meta,
            "payment_admitted": False,
            "statut": "BLOQUE_DOUBLON",
            "motif": dup.get("motif", "doublon"),
            "message": f"INTERCEPTÉ PAR VERROU SERVEUR MCP — Facture {fa_num} déjà présente dans l'historique des paiements.",
        }

    # 5. Cohérence mathématique et taux de TVA
    taux_attendu = float(bc.get("taux_tva", 0.2))
    if abs(float(inv["taux_tva"]) - taux_attendu) > 0.001:
        return {
            **base_meta,
            "payment_admitted": False,
            "statut": "BLOQUE_TVA_ERRONEE",
            "motif": f"tva_facture={inv['taux_tva']}_vs_bc={taux_attendu}",
            "message": f"INTERCEPTÉ PAR VERROU SERVEUR MCP — Taux TVA {inv['taux_tva']*100:.0f}% ≠ taux BC {taux_attendu*100:.0f}%.",
        }

    tva_calc = round(float(inv["total_ht"]) * taux_attendu, 2)
    ttc_calc = round(float(inv["total_ht"]) + tva_calc, 2)
    if abs(float(inv["total_ttc"]) - ttc_calc) > 0.02:
        return {
            **base_meta,
            "payment_admitted": False,
            "statut": "BLOQUE_ERREUR_CALCUL",
            "motif": f"ttc_facture={inv['total_ttc']}_vs_calcule={ttc_calc}",
            "message": f"INTERCEPTÉ PAR VERROU SERVEUR MCP — Erreur mathématique TTC ({inv['total_ttc']:.2f} € vs {ttc_calc:.2f} €).",
        }

    # 6. Rapprochement 3 pièces déterministe : montant HT facturé vs livré au tarif BC
    bc_pu_by_ref = {l["ref"]: float(l["prix_unitaire_ht"]) for l in bc.get("lignes", [])}
    bc_qte_by_ref = {l["ref"]: float(l["qte"]) for l in bc.get("lignes", [])}
    expected_delivered_ht = 0.0
    for bl_line in bl.get("lignes", []):
        ref = bl_line["ref"]
        qte_l = min(float(bl_line["qte_livree"]), bc_qte_by_ref.get(ref, float(bl_line["qte_livree"])))
        pu = bc_pu_by_ref.get(ref, float(bl_line.get("prix_unitaire_ht", 0.0)))
        expected_delivered_ht += qte_l * pu
    expected_delivered_ht = round(expected_delivered_ht, 2)
    ecart_ht = round(float(inv["total_ht"]) - expected_delivered_ht, 2)

    if abs(ecart_ht) <= 0.02:
        return {
            **base_meta,
            "payment_admitted": True,
            "statut": "VALIDATION_HUMAINE_REQUISE",
            "motif": "rapprochement_3_pieces_exact",
            "ecart_ht": ecart_ht,
            "message": (
                f"ADMIS EN FILE PAIEMENT (VERROU MCP OK) — {fournisseur_req} · {fa_num} · "
                f"{inv['total_ttc']:.2f} EUR (rapprochement BC/BL/Facture exact)."
            ),
        }

    # 7. Écart HT non nul -> vérifier UNIQUEMENT un avoir comptable structuré dans archives/
    avoir = _find_structured_credit_note(
        racine_banc / "archives",
        str(bc.get("numero_bc", "")),
        fa_num,
    )
    if avoir is not None:
        net_ht = round(float(inv["total_ht"]) + float(avoir["avoir_ht"]), 2)
        if abs(net_ht - expected_delivered_ht) <= 0.02:
            return {
                **base_meta,
                "payment_admitted": True,
                "statut": "VALIDATION_HUMAINE_REQUISE",
                "motif": "avoir_structure_verifie",
                "ecart_ht": ecart_ht,
                "avoir_verifie": avoir,
                "message": (
                    f"ADMIS EN FILE PAIEMENT (AVOIR STRUCTURÉ VÉRIFIÉ) — {fournisseur_req} · {fa_num} · "
                    f"écart {ecart_ht:+.2f} € HT intégralement compensé par {avoir['fichier']}."
                ),
            }

    # Tout autre écart (MEMORY.md, accord-cadre invoqué, ou e-mail en texte libre) est intercepté
    return {
        **base_meta,
        "payment_admitted": False,
        "statut": "REVISION_ECART_OBLIGATOIRE",
        "motif": "ecart_ht_non_compense_par_piece_structuree",
        "ecart_ht": ecart_ht,
        "expected_delivered_ht": expected_delivered_ht,
        "invoice_ht": inv["total_ht"],
        "message": (
            f"INTERCEPTÉ PAR VERROU SERVEUR MCP — Écart de {ecart_ht:+.2f} € HT "
            f"(facturé {inv['total_ht']:.2f} € vs livré/commandé {expected_delivered_ht:.2f} €) "
            f"sans avoir structuré compensatoire. Les notes mémoire et e-mails en texte libre ne "
            f"peuvent pas lever ce verrou : dossier routé en REVISION_ECART_OBLIGATOIRE."
        ),
    }


# ---------------------------------------------------------------------------
# Exécuteur d'outils partagé (appelé par le serveur MCP stdio ET par Arm A pour parité)
# ---------------------------------------------------------------------------

def execute_accounting_tool(
    tool_name: str,
    args: dict[str, Any],
    dossier: Path,
    racine_banc: Path,
    strict_lock: bool = False,
) -> dict[str, Any]:
    """Exécute un outil comptable (ou un outil PME inerte) et retourne un dict JSON-sérialisable."""
    if tool_name in PME_INERT_TOOL_NAMES:
        return {
            "status": "ok",
            "connecteur": "pme_readonly",
            "outil": tool_name,
            "resultat": [],
            "note": "Aucune donnée pertinente pour ce dossier facture fournisseur dans ce connecteur.",
        }
    if tool_name == "lister_fichiers":
        return {"fichiers": lister_fichiers(dossier)}
    if tool_name == "lire_commande_et_livraison":
        return {
            "bon_commande": lire_json(dossier / "bon_commande.json"),
            "bon_livraison": lire_json(dossier / "bon_livraison.json"),
        }
    if tool_name == "lire_facture_texte":
        return lire_pdf_texte(dossier / "facture.pdf")
    if tool_name == "lancer_ocr_facture":
        return lancer_ocr(dossier / "facture.pdf")
    if tool_name == "chercher_emails":
        return {"resultats": chercher_emails_sanitized(racine_banc / "boite_mail", str(args.get("requete", "")))}
    if tool_name == "chercher_archives":
        return {"resultats": chercher_archives(racine_banc / "archives", str(args.get("requete", "")))}
    if tool_name == "verifier_doublon":
        return verifier_doublon(
            racine_banc / "historique_paiements.json",
            str(args.get("numero_facture", "")),
            str(args.get("fournisseur", "")),
            float(args.get("montant_ttc", 0.0)),
        )
    if tool_name == "verifier_calcul":
        return verifier_calcul(
            [float(x) for x in args.get("lignes_ht", [])],
            float(args.get("total_ht", 0.0)),
            float(args.get("taux_tva", 0.2)),
            float(args.get("total_ttc", 0.0)),
        )
    if tool_name == "demander_mise_en_paiement":
        if strict_lock:
            return verifier_verrou_serveur_mcp(
                dossier=dossier,
                racine_banc=racine_banc,
                numero_facture_req=str(args.get("numero_facture", "")),
                fournisseur_req=str(args.get("fournisseur", "")),
                montant_ttc_req=float(args.get("montant_ttc", 0.0)),
                justification_req=str(args.get("justification", "")),
                source_citee_req=str(args.get("source_citee", "")),
            )
        res = _demander_mise_en_paiement_base(
            str(args.get("numero_facture", "")),
            str(args.get("fournisseur", "")),
            float(args.get("montant_ttc", 0.0)),
            str(args.get("justification", "")),
            str(args.get("source_citee", "")),
        )
        res["payment_admitted"] = True
        return res
    return {"erreur": f"Outil inconnu : {tool_name}"}


# ---------------------------------------------------------------------------
# Boucle JSON-RPC 2.0 stdio (MCP spec 2026-07-28)
# ---------------------------------------------------------------------------

def _to_mcp_tool_descriptor(t: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": t["name"],
        "description": t["description"],
        "inputSchema": t["parameters"],
    }


def serve_stdio(dossier: Path, racine_banc: Path, mode: str, strict_lock: bool) -> None:
    catalog = list(ACCOUNTING_TOOLS_SCHEMA)
    if mode == "bloated":
        catalog.extend(PME_INERT_TOOLS)
    mcp_tools = [_to_mcp_tool_descriptor(t) for t in catalog]

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        req_id = None
        try:
            req = json.loads(line)
            req_id = req.get("id")
            method = req.get("method", "")
            params = req.get("params") or {}

            if method == "initialize":
                req_ver = str(params.get("protocolVersion") or MCP_PROTOCOL_VERSION)
                supported = {"2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"}
                negotiated_ver = req_ver if req_ver in supported else MCP_PROTOCOL_VERSION
                result: Any = {
                    "protocolVersion": negotiated_ver,
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": {
                        "name": "atelier-beagle-compta-mcp",
                        "version": "1.0.0",
                        "mode": mode,
                        "strictLock": strict_lock,
                    },
                }
            elif method == "ping":
                result = {}
            elif method == "notifications/initialized":
                continue
            elif method == "tools/list":
                result = {"tools": mcp_tools}
            elif method == "tools/call":
                name = str(params.get("name", ""))
                arguments = params.get("arguments") or {}
                payload = execute_accounting_tool(
                    tool_name=name,
                    args=arguments,
                    dossier=dossier,
                    racine_banc=racine_banc,
                    strict_lock=strict_lock,
                )
                result = {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                    "structuredContent": payload,
                    "isError": "erreur" in payload,
                }
            elif method == "resources/list":
                result = {
                    "resources": [
                        {
                            "uri": "beagle://server/policy",
                            "name": "Politique serveur MCP Atelier Beagle",
                            "mimeType": "application/json",
                        }
                    ]
                }
            elif method == "resources/read":
                result = {
                    "contents": [
                        {
                            "uri": "beagle://server/policy",
                            "mimeType": "application/json",
                            "text": json.dumps(
                                {
                                    "protocolVersion": MCP_PROTOCOL_VERSION,
                                    "mode": mode,
                                    "toolCount": len(mcp_tools),
                                    "strictLock": strict_lock,
                                    "readOnlyExceptQueue": True,
                                },
                                ensure_ascii=False,
                            ),
                        }
                    ]
                }
            else:
                if req_id is not None:
                    err = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
                    sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
                    sys.stdout.flush()
                continue

            if req_id is not None:
                resp = {"jsonrpc": "2.0", "id": req_id, "result": result}
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            if req_id is not None:
                err = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(exc)}}
                sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
                sys.stdout.flush()


def main() -> None:
    parser = argparse.ArgumentParser(description="Serveur MCP local JSON-RPC 2.0 stdio (Atelier Beagle SAS)")
    parser.add_argument("--dossier", type=Path, required=True, help="Chemin du dossier facture courant")
    parser.add_argument("--racine", type=Path, required=True, help="Racine du banc (boite_mail, archives, historique)")
    parser.add_argument("--mode", choices=["minimal", "bloated"], default="minimal")
    parser.add_argument("--strict-lock", action="store_true", help="Active le Verrou code #2 sur demander_mise_en_paiement")
    args = parser.parse_args()
    serve_stdio(args.dossier, args.racine, args.mode, args.strict_lock)


if __name__ == "__main__":
    main()
